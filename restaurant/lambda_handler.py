import json
import boto3
import os

sns_client = boto3.client('sns', region_name='us-east-1')

SNS_TOPIC_ARN = 'arn:aws:sns:us-east-1:730367112763:CustomerOffers'

def lambda_handler(event, context):
    # lambda function to sent sns notification
    subject = f"New Offer: {event.get('offer_title', 'No Title')}"
    message = f"{event.get('offer_title', 'No Title')}\n{event.get('offer_description', 'No Description')}\nVisit us soon!"
    
    try:
        response = sns_client.publish(
            TopicArn=SNS_TOPIC_ARN,
            Message=message,
            Subject=subject
        )
        print(response)
    except Exception as e:
        print(f"SNS Error: {e}")
    
    return {
        'statusCode': 200,
        'body': json.dumps("Offer email sent successfully!")
    }