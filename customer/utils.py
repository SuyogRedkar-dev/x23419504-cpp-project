import boto3
import logging
from botocore.exceptions import ClientError
from django.conf import settings

dynamodb = boto3.resource('dynamodb',region_name=settings.AWS_REGION)
client = boto3.client('dynamodb',region_name='us-east-1')

sns_client = boto3.client('sns', region_name='us-east-1')

SNS_TOPIC_NAME = "CustomerOffers"


class TableCreate: 
    @staticmethod
    # create customer table function
    def create_customer_table():
        try:
            # checks if table exists
            client.describe_table(TableName='customer')
        except ClientError as e:
            if e.response["Error"]["Code"] == "ResourceNotFoundException":
                table = dynamodb.create_table(
                                    TableName='customer',
                                    KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
                                    AttributeDefinitions=[{"AttributeName":"id","AttributeType":"S"},{"AttributeName":"email","AttributeType":"S"}],
                                    ProvisionedThroughput={"ReadCapacityUnits": 1,"WriteCapacityUnits": 1},
                                    GlobalSecondaryIndexes=[{
                                        "IndexName":"EmailIndex",
                                        "KeySchema": [{"AttributeName": "email", "KeyType": "HASH"}],
                                        "Projection": {"ProjectionType": "ALL"},
                                         "ProvisionedThroughput": {"ReadCapacityUnits": 1, "WriteCapacityUnits": 1},
                                    }]
                    )
                table.meta.client.get_waiter('table_exists').wait(TableName='customer')
                
            else:
                return 'table cannot be created'
                
    @staticmethod
    # create orders table function
    def create_orders_table():
        try:
            # checks if table exists
            client.describe_table(TableName='orders')
        except ClientError as e:
            if e.response["Error"]["Code"] == "ResourceNotFoundException":
                table = dynamodb.create_table(
                TableName='orders',
                KeySchema=[{"AttributeName": "order_id", "KeyType": "HASH"}],
                AttributeDefinitions=[
                    {"AttributeName": "order_id", "AttributeType": "S"},
                    {"AttributeName": "customer_id", "AttributeType": "S"},
                    {"AttributeName": "restaurant_id", "AttributeType": "S"}
                ],
                ProvisionedThroughput={"ReadCapacityUnits": 1, "WriteCapacityUnits": 1},
                GlobalSecondaryIndexes=[
                    {
                        "IndexName": "CustomerIndex",
                        "KeySchema": [{"AttributeName": "customer_id", "KeyType": "HASH"}],
                        "Projection": {"ProjectionType": "ALL"},
                        "ProvisionedThroughput": {"ReadCapacityUnits": 1, "WriteCapacityUnits": 1},
                    },
                    {
                        "IndexName": "RestaurantIndex",
                        "KeySchema": [{"AttributeName": "restaurant_id", "KeyType": "HASH"}],
                        "Projection": {"ProjectionType": "ALL"},
                        "ProvisionedThroughput": {"ReadCapacityUnits": 1, "WriteCapacityUnits": 1},
                    }
                ]
            )
                table.meta.client.get_waiter('table_exists').wait(TableName='orders')
            print("orders table created successfully!")
        else:
            print("Table cannot be created:", e)


def get_or_create_sns_topic():
    # create sns topic if it does not exists
    response = sns_client.list_topics()
    topic_arn = None

    for topic in response.get('Topics', []):
        if SNS_TOPIC_NAME in topic['TopicArn']:
            topic_arn = topic['TopicArn']
            break

    if not topic_arn:
        response = sns_client.create_topic(Name=SNS_TOPIC_NAME)
        topic_arn = response['TopicArn']
        print(f"Created new SNS topic: {topic_arn}")

    return topic_arn


def subscribe_email(topic_arn, email):
    #  send subscribtion email to customers on signup
    response = sns_client.list_subscriptions_by_topic(TopicArn=topic_arn)
    existing_subscriptions = [sub['Endpoint'] for sub in response.get('Subscriptions', [])]

    if email not in existing_subscriptions:
        sns_client.subscribe(
            TopicArn=topic_arn,
            Protocol='email',
            Endpoint=email
        )
        print(f"Subscribed {email} to SNS topic: {topic_arn}")