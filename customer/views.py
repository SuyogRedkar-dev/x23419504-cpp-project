from django.shortcuts import render, redirect
from django.conf import settings
from .forms import LoginForm, SignUpForm, customerProfileForm
from .utils import TableCreate, get_or_create_sns_topic, subscribe_email
import boto3
import uuid
import hashlib

import stripe
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.urls import reverse
from botocore.exceptions import ClientError

from .sendEmail import process_sqs_messages
from cpplogger.cpplogger import myCustomLogger

dynamodb = boto3.resource('dynamodb', region_name = settings.AWS_REGION)
s3 = boto3.client('s3')
BUCKET_NAME = "projcustomer"
stripe.api_key = settings.STRIPE_SECRET_KEY
sqs_client = boto3.client("sqs", region_name=settings.AWS_REGION)
QUEUE_URL = 'https://sqs.us-east-1.amazonaws.com/730367112763/OrderNotificationQueue'

logger = myCustomLogger('customer.views', 'DEBUG')

def customer_login(request):
    # customer login view
    logger.info("Customer login attempted.")
    form = LoginForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            hash_password = hashlib.sha256(password.encode()).hexdigest()
            
            customer_table = dynamodb.Table('customer')
            #  fetch customer based on email
            response = customer_table.query(
                IndexName="EmailIndex",
                KeyConditionExpression="email = :email",
                ExpressionAttributeValues={":email": email})
            
            if response['Items']:
                customer = response['Items'][0]
                stored_password = customer.get("password")
                
                # check password and login customer
                if stored_password and stored_password == hash_password:
                    request.session["customer_id"] = customer["id"]
                    request.session["customer_email"] = customer["email"]
                    request.session["customer_name"] = customer["name"]
                    logger.info("Customer logged in successfully.")
                    return redirect("customer_home")
                else:
                    logger.warning("Invalid login credentials.")
                    form.add_error(None, "Invalid Email or Password")
            else:
                logger.warning("Invalid login credentials.")
                form.add_error(None, "Invalid Email or Password")
        else:
            form = LoginForm()
    return render(request, "customer/login.html", {"form": form})
    
def customer_signup(request):
    # customer signup view 
    logger.info("Customer signup attempted.")
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            name = form.cleaned_data['name']
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            confirm_password = form.cleaned_data['confirm_password']
            if password == confirm_password:
                hash_password = hashlib.sha256(password.encode()).hexdigest()
                customer_id = str(uuid.uuid4())
                TableCreate.create_customer_table()
                # store customer data in table
                customer_table = dynamodb.Table('customer')
                customer_table.put_item(
                    Item={
                        "id": customer_id,
                        "name": name,
                        "email": email,
                        "password": hash_password,
                    }
                )
                topic_arn = get_or_create_sns_topic()
                subscribe_email(topic_arn, email)
                logger.info("Customer signed up successfully.")
                return redirect("customer_login")
            else: 
                logger.warning("Passwords do not match.")
                form.add_error('confirm_password', 'Passwords do not match')
    else:
        form = SignUpForm()

    return render(request, 'customer/signup.html', {'form': form})
    
def customer_logout(request):
    # customer logout view
    logger.info("Customer logged out.")
    request.session.flush()
    return redirect('customer_login')

def customer_home(request):
    # customer home view
    logger.info("Accessing customer home page.")
    customer_id = request.session.get("customer_id")
    
    if not customer_id:
        logger.warning("Unauthorized access to home page.")
        return redirect('customer_login')
    # show restaurents on home page
    table = dynamodb.Table('restaurant')
    response = table.scan()
    restaurant = response.get('Items', [])
    return render(request, "customer/home.html", {'restaurant': restaurant})

def view_menu(request, restaurant_id):
    # view restaurant menu 
    logger.info("Accessing restaurant menu.")
    customer_id = request.session.get("customer_id")
    
    if not customer_id:
        logger.warning("Unauthorized access to menu.")
        return redirect('customer_login')
    # fetch menu on restaurent_id 
    table = dynamodb.Table('menu')
    response = table.query(
        IndexName="RestaurantIdIndex",  
        KeyConditionExpression="restaurant_id = :r",
        ExpressionAttributeValues={":r": restaurant_id}
    )
    menu = response.get("Items", [])
    
    restaurant_table = dynamodb.Table('restaurant')
    restaurant_response = restaurant_table.get_item(Key={"id": restaurant_id})
    restaurant_res = restaurant_response.get("Item", [])
    return render(request, 'customer/view_menu.html', {'menu': menu, 'restaurant_id': restaurant_id, "restaurant_name": restaurant_res['name']})
    
def store_order(request, session_id):
    # store order after payment 
    try:
        logger.info(f"Retrieving Stripe session for session_id: {session_id}")
        session = stripe.checkout.Session.retrieve(session_id)
        line_items = stripe.checkout.Session.list_line_items(session_id)

        customer_email = session.get("customer_details", {}).get("email", "unknown@example.com")
        total_amount = session.get("amount_total", 0) / 100
        customer_id = request.session.get("customer_id")
        restaurant_id = session.metadata.get("restaurant_id")
        restaurant_name = session.metadata.get("restaurant_name")
        customer_name = request.session.get("customer_name")
        
        order_items = []
        for item in line_items["data"]:
            order_items.append({
                "name": item["description"],
                "quantity": item["quantity"],
                "price": int(item["amount_total"] / 100)
            })

        order_data = {
            'order_id': session_id,
            'customer_id': customer_id,
            'restaurant_id': restaurant_id,
            'restaurant_name': restaurant_name,
            'customer_email': customer_email,
            'customer_name': customer_name,
            'status': 'Paid',
            'items': order_items,
            'total_amount': int(total_amount)
        }
        
        orders_table = dynamodb.Table('orders')
        orders_table.put_item(Item=order_data)
        logger.info("order stored successfully in DynamoDB.")
        return order_data
    except stripe.error.StripeError as e:
        logger.error(f"Error retrieving Stripe session: {e}")
    except ClientError as e:
        logger.error(f"DynamoDB Error: {e}")

@csrf_exempt
def create_checkout_session(request):
    # stripe checkout session 
    if request.method == "POST":
        data = json.loads(request.body)
        cart = data.get("cart", {})
        restaurant_id = data.get("restaurant_id")
        restaurant_name = data.get("restaurant_name")
        
        line_items = []
        for item_id, item in cart.items():
            line_items.append({
                'price_data': {
                    'currency': 'eur',
                    'product_data': {'name': item['name']},
                    'unit_amount': int(float(item['price']) * 100),
                },
                'quantity': item['quantity'],
            })

        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=line_items,
            mode='payment',
            success_url=request.build_absolute_uri(reverse('payment_success')) + "?session_id={CHECKOUT_SESSION_ID}",
            cancel_url=request.build_absolute_uri(reverse('payment_cancel')),
            metadata={"restaurant_id": restaurant_id, "restaurant_name": restaurant_name}
        )
        
        logger.info(f"Checkout session created: {session.id}")
        return JsonResponse({'session_id': session.id, 'checkout_url': session.url})
    
    logger.warning("Invalid request to create_checkout_session")
    return JsonResponse({'error': 'Invalid request'}, status=400)
    
def payment_success(request):
    # payment successful view
    session_id = request.GET.get("session_id")
    if not session_id:
        logger.warning("Missing session_id in payment_success request")
        return JsonResponse({"error": "Session ID missing"}, status=400)

    order = store_order(request, session_id)
    print('orderrr',order)
    if order:
        order_data = {
            "session_id": session_id,
            "customer_email": order["customer_email"],
            "restaurant_name": order["restaurant_name"],
            "order_total": str(order["total_amount"]),
            "items": order["items"]
        }
        # send confirmation email using sqs
        response = sqs_client.send_message(
            QueueUrl=QUEUE_URL,
            MessageBody=json.dumps(order_data)
        )
        logger.info(f"Order sent to SQS: {response}")
        process_sqs_messages()
        return render(request, "customer/payment_success.html")
    
    logger.error("Failed to store order after successful payment.")
    return JsonResponse({"error": "Order storage failed"}, status=500)

def payment_cancel(request):
    # payment cancle view
    logger.info("Payment cancelled by user")
    return render(request, "customer/payment_cancel.html")

def customer_profile(request):
    # customer profile view 
    customer_id = request.session.get("customer_id")
    if not customer_id:
        logger.warning("Customer not logged in, redirecting to login page")
        return redirect('customer_login')
        
    table = dynamodb.Table('customer')
    # fetch customer from customer_id 
    response = table.get_item(Key={"id": customer_id})
    customer = response.get('Item', {})

    if request.method == 'POST':
        form = customerProfileForm(request.POST, request.FILES)
        if form.is_valid():
            password = form.cleaned_data['password']
            hash_password = hashlib.sha256(password.encode()).hexdigest()
            data = {
                "id": customer_id,
                "name": form.cleaned_data['name'],
                "email": form.cleaned_data['email'],
                "password": hash_password,
                "phone": form.cleaned_data['phone'],
                "address": form.cleaned_data['address'],    
            }
            # update customer data
            table.put_item(Item=data)
            logger.info("Customer profile updated successfully")
            return redirect("customer_profile")
    else:
        # show existing customer data prefilled
        form = customerProfileForm(initial={
            "name": customer.get("name", ""),
            "email": customer.get("email", ""),
            "phone": customer.get("phone", ""),
            "address": customer.get("address", ""),
        })
    return render(request, "customer/profile.html", {"form": form}) 

def all_orders(request):
    # show all customer orders
    customer_id = request.session.get("customer_id")
    if not customer_id:
        logger.warning("Customer not logged in, redirecting to login page")
        return redirect('customer_login')
        
    table = dynamodb.Table('orders')
    response = table.query(
        IndexName="CustomerIndex",  
        KeyConditionExpression="customer_id = :c",
        ExpressionAttributeValues={":c": customer_id}
    )
    orders = response.get("Items", [])
    logger.info(f"Retrieved {len(orders)} orders for customer_id: {customer_id}")
    return render(request, 'customer/all_orders.html', {'orders': orders})
