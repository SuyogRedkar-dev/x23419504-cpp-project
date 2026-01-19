import boto3
from django.conf import settings
from django.core.mail import send_mail
import json

sqs_client = boto3.client("sqs", region_name=settings.AWS_REGION)
QUEUE_URL = 'https://sqs.us-east-1.amazonaws.com/730367112763/OrderNotificationQueue'

def send_email(customer_email, subject, body):
    # Send order confirmation email using Django send_mail function.
    try:
        send_mail(
            subject=subject,
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[customer_email],
            fail_silently=False,
        )
        print(f"Email sent to {customer_email}")
    except Exception as e:
        print(f"Email sending failed: {e}")

def process_sqs_messages():
    print("Checking for messages...")
    response = sqs_client.receive_message(
        QueueUrl=QUEUE_URL,
        MaxNumberOfMessages=5, 
        WaitTimeSeconds=5
    )
    print('response',response)
    if "Messages" in response:
        for message in response["Messages"]:
            body = json.loads(message["Body"])

            customer_email = body.get("customer_email")
            restaurant_name = body.get("restaurant_name")
            order_total = body.get("order_total")
            items = body.get("items", [])

        # Formatting the items list
            items_list = "\n".join([f"- {item['name']} (x{item['quantity']}): €{item['price']}" for item in items])

            email_subject = "Order Confirmation"
            email_body = (
                f"Thank you for ordering from {restaurant_name}!\n\n"
                f"Your Order:\n{items_list}\n\n"
                f"Total: €{order_total}\n\n"
                "We appreciate your business!"
            )

        # Send email to customer
            send_email(customer_email, email_subject, email_body)

        # Delete the processed message
            sqs_client.delete_message(QueueUrl=QUEUE_URL, ReceiptHandle=message["ReceiptHandle"])
            print(f"Processed and deleted message for {customer_email}")
