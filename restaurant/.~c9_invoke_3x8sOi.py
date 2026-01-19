from django.shortcuts import render, redirect
from .forms import RestaurantLoginForm, RestaurantSignUpForm, restaurantProfileForm, RestaurantMenuForm,EditMenuForm, OfferForm
from django.contrib.auth.hashers import check_password
from .utils import TableCreate, BucketCreate
from django.conf import settings
import uuid
import hashlib
import boto3
import datetime
import json

from cpplogger.cpplogger import myCustomLogger

dynamodb = boto3.resource('dynamodb', region_name = settings.AWS_REGION)
lambda_client = boto3.client('lambda', region_name=settings.AWS_REGION)
s3 = boto3.client('s3')
BUCKET_NAME = "projrestaurant"

logger = myCustomLogger('restaurant.views', 'DEBUG')

def restaurant_login(request):
    form = RestaurantLoginForm(request.POST or None)
    
    if request.method == "POST":
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            hash_password = hashlib.sha256(password.encode()).hexdigest()
            
            restaurant_table = dynamodb.Table('restaurant')
            
            response = restaurant_table.query(
                IndexName="EmailIndex",
                KeyConditionExpression="email = :email",
                ExpressionAttributeValues={":email":email})
            
            if response['Items']:
                restaurant = response['Items'][0]
                stored_password = restaurant.get("password")
                
                if stored_password and stored_password == hash_password:
                    request.session["restaurant_id"] = restaurant["id"]
                    request.session["restaurant_email"] = restaurant["email"]
                    logger.debug(f" Restaurant : {form.cleaned_data['email']} logged in at {datetime.datetime.now()} ")
                    return redirect("restaurant_home")
                else:
                    logger.error(f" Restaurant : {form.cleaned_data['email']} Invalid Email or Password ")
                    form.add_error(None,"Invalid Email or Password")
            else:
                logger.error(f" Restaurant : {form.cleaned_data['email']} Invalid Email or Password ")
                form.add_error(None,"Invalid Email or Password")
        else:
            form = RestaurantLoginForm()
    return render(request,"restaurant/login.html",{"form":form})
    
def restaurant_signup(request):
    if request.method == 'POST':
        form = RestaurantSignUpForm(request.POST)
        if form.is_valid():
            name = form.cleaned_data['name']
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            confirm_password = form.cleaned_data['confirm_password']
            if password == confirm_password:
                hash_password = hashlib.sha256(password.encode()).hexdigest()
                restaurant_id = str(uuid.uuid4())
                TableCreate.create_table()
                restaurant_table = dynamodb.Table('restaurant')
                restaurant_table.put_item(
                    Item={
                        "id": restaurant_id,
                        "name": name,
                        "email": email,
                        "password": hash_password, 
                    }
                )
                logger.debug(f" Restaurant : {form.cleaned_data['email']} account created at {datetime.datetime.now()} ")
                return redirect("restaurant_login")
            else: 
                logger.error(f" Restaurant : {form.cleaned_data['email']} password do not match ")
                form.add_error('confirm_password', 'Passwords do not match')

    else:
        form = RestaurantSignUpForm()

    return render(request, 'restaurant/signup.html', {'form': form})

def restaurant_logout(request):
    restaurant_email = request.session.get("restaurant_email")
    logger.info(f" Restaurant : {restaurant_email} logged out at {datetime.datetime.now()} ")
    request.session.flush()
    return redirect('restaurant_login')
    

def restaurant_profile(request):
    restaurant_id = request.session.get("restaurant_id")
    
    if not restaurant_id:
        logger.warning("/profile Restaurant not logged In")
        return redirect('restaurant_login')
        
    table = dynamodb.Table('restaurant')
    response = table.get_item(Key={"id": restaurant_id})
    restaurant = response.get('Item', {})

    if request.method == 'POST':
        form = restaurantProfileForm(request.POST, request.FILES)
        if form.is_valid():
            password = form.cleaned_data['password']
            hash_password = hashlib.sha256(password.encode()).hexdigest()
            data = {
                "id": restaurant_id,
                "name": form.cleaned_data['name'],
                "email": form.cleaned_data['email'],
                "password": hash_password,
                "phone": form.cleaned_data['phone'],
                "address": form.cleaned_data['address'],    
            }
            
            # Handle profile image upload
            if "profile" in request.FILES:
                if not BucketCreate.create_bucket():
                    logger.error("Failed to ensure the bucket exists.")
                    return redirect("restaurant_profile")
                profile_file = request.FILES['profile']
                file_name = f"profile/{restaurant_id}.jpg"  # Store inside "profile/" folder
                
                # Upload file to S3
                s3.upload_fileobj(
                profile_file, 
                BUCKET_NAME, 
                file_name,
            )

                data["profile"] = f"https://{BUCKET_NAME}.s3.amazonaws.com/{file_name}"
            table.put_item(Item=data)
            logger.debug(f" Restaurant : {form.cleaned_data['email']} profile updated successfully ")
            return redirect("restaurant_profile")
    
    else:
        form = restaurantProfileForm(initial={
            "name": restaurant.get("name", ""),
            "email": restaurant.get("email", ""),
            "phone": restaurant.get("phone", ""),
            "address": restaurant.get("address", ""),
            "profile_url":restaurant.get("profile")
        })
    return render(request, "restaurant/profile.html", {"form": form, "profile_url": restaurant.get("profile")}) 

def restaurant_home(request):
    restaurant_id = request.session.get("restaurant_id")
    
    if not restaurant_id:
        logger.warning("/home Restaurant not logged In")
        return redirect('restaurant_login') 
    
    table = dynamodb.Table('orders')
    response = table.query(
    IndexName="RestaurantIndex",  
    KeyConditionExpression="restaurant_id = :r",
    ExpressionAttributeValues={":r": restaurant_id}
)
    orders = response.get("Items", [])
    return render(request,"restaurant/home.html",{"orders":orders})
    
def restaurant_menu(request):
    restaurant_id = request.session.get("restaurant_id")
    
    if not restaurant_id:
        logger.warning("/menu Restaurant not logged In")
        return redirect('restaurant_login')
    
    TableCreate.create_menu_table()
    table = dynamodb.Table('menu')
    response = table.query(
    IndexName="RestaurantIdIndex",  
    KeyConditionExpression="restaurant_id = :r",
    ExpressionAttributeValues={":r": restaurant_id}
)
    menu = response.get("Items", [])
    return render(request,"restaurant/menu.html", {'menu':menu})

def restaurant_menuItem(request):
    restaurant_id = request.session.get("restaurant_id")
    if not restaurant_id:
        logger.warning("/menu/addItem Restaurant not logged In")
        return redirect('restaurant_login')
    form = RestaurantMenuForm(request.POST, request.FILES)
    
    if request.method == 'POST':
        if form.is_valid():
            data = {
                "id":str(uuid.uuid4()),
                "restaurant_id": restaurant_id,
                "name": form.cleaned_data['name'],
                "price": form.cleaned_data['price'],
                "description": form.cleaned_data['description'],   
            }
            if "itemimg" in request.FILES:
                if not BucketCreate.create_bucket():
                    logger.error("failed to create bucket")
                    return redirect("restaurant_profile")
                item_img = request.FILES['itemimg']
                file_name = f"item_img/{restaurant_id}.jpg" 
                
                s3.upload_fileobj(
                item_img, 
                BUCKET_NAME, 
                file_name,
            )

                data["item_img"] = f"https://{BUCKET_NAME}.s3.amazonaws.com/{file_name}"
                table = dynamodb.Table('menu')
                table.put_item(Item=data)
                logger.info(f" Restaurant : {form.cleaned_data['name']} Menu Item Added {datetime.datetime.now()} ")
        return redirect('restaurant_menu')
    return render(request,"restaurant/addMenuItem.html", {'form': form})
    
def edit_menu_item(request,item_id):
    restaurant_id = request.session.get('restaurant_id')
    form = EditMenuForm(request.POST,request.FILES)
    table = dynamodb.Table('menu')
    
    response = table.get_item(Key={"id": item_id})
    menu_item = response.get('Item')

    if not restaurant_id:
        logger.info(f" /Edit_menu_item : {form.cleaned_data['name']} Restaurant not logged in {datetime.datetime.now()} ")
        return redirect('restaurant_login')
    
    if request.method == 'POST':
        if form.is_valid():
            data = {
                "id":item_id,
                "restaurant_id": restaurant_id,
                "name": form.cleaned_data['name'],
                "description": form.cleaned_data['description'],
                "price": form.cleaned_data['price'],
                "item_img": menu_item["item_img"],
            }
            
            if "item_img" in request.FILES:
                image_file = request.FILES["item_img"]
                image_key = f"item_img/{restaurant_id}/{item_id}.jpg"
                s3.upload_fileobj(image_file, BUCKET_NAME, image_key)
                data["item_img"] = f"https://{BUCKET_NAME}.s3.amazonaws.com/{image_key}"
                
            table.put_item(Item=data)
            logger.info(f" Restaurant : {form.cleaned_data['name']} Menu Item Updated {datetime.datetime.now()} ")
            return redirect("restaurant_menu")
    else:
        form = EditMenuForm(initial={
            "name": menu_item.get("name", ""),
            "description": menu_item.get("description", ""),
            "price":menu_item.get("price", ""),
        })
    return render(request,"restaurant/editMenuItem.html",{'form':form, "menu_item": menu_item})
    
def delete_menu_item(request,item_id):
    restaurant_id = request.session.get("restaurant_id")
    
    if not restaurant_id:
        logger.debug(f" /delete_menu_item : restaurant not logged in ")
        return redirect("restaurant_login")
        
    try:
        table = dynamodb.Table('menu')
        table.delete_item(Key={"id": item_id})
        logger.info(f" Restaurant : Menu Item deleted {datetime.datetime.now()} ")
    except Exception as e:
        logger.info(f" Cannot delete Item : Error{e} ")
    return redirect("restaurant_menu")
    
def addoffer(request):
    if request.method == 'POST':
        form = OfferForm(request.POST)
        if form.is_valid():
            offer_id = str(uuid.uuid4())  # Generate unique offer ID
            offer_title = form.cleaned_data['title']
            offer_description = form.cleaned_data['description']

            # Save offer to DynamoDB
           

            # Invoke AWS Lambda function to send email notification
            payload = {
                "offer_title": offer_title,
                "offer_description": offer_description
            }
            res = lambda_client.invoke(
                FunctionName="SendOfferEmailLambda",
                InvocationType="Event",
                Payload=json.dumps(payload)
            )
            print(res)
            return redirect('restaurant_home')  # Redirect to offer list page after adding
    else:
        form = OfferForm()

    return render(request, 'restaurant/add_offer.html', {'form': form})