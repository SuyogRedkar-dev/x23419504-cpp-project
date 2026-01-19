import boto3
import logging
from botocore.exceptions import ClientError
from django.conf import settings

dynamodb = boto3.resource('dynamodb',region_name=settings.AWS_REGION)
client = boto3.client('dynamodb',region_name='us-east-1')

class TableCreate: 
    @staticmethod
    # create restaurant table
    def create_table():
        try:
            # check if table exists
            client.describe_table(TableName='restaurant')
        except ClientError as e:
            if e.response["Error"]["Code"] == "ResourceNotFoundException":
                table = dynamodb.create_table(
                                    TableName='restaurant',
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
                table.meta.client.get_waiter('table_exists').wait(TableName='restaurant')
                
            else:
                return 'table cannot be created'
    
    @staticmethod
    # create menu table 
    def create_menu_table():
        try:
            # check if table exists
            client.describe_table(TableName='menu')
        except ClientError as e:
            if e.response["Error"]["Code"] == "ResourceNotFoundException":
                table = dynamodb.create_table(
                                    TableName='menu',
                                    KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
                                    AttributeDefinitions=[{"AttributeName":"id","AttributeType":"S"},{"AttributeName":"restaurant_id","AttributeType":"S"}],
                                    ProvisionedThroughput={"ReadCapacityUnits": 1,"WriteCapacityUnits": 1},
                                    GlobalSecondaryIndexes=[{
                                        "IndexName":"EmailIndex",
                                       "KeySchema": [{"AttributeName": "restaurant_id", "KeyType": "HASH"}],
                                        "Projection": {"ProjectionType": "ALL"},
                                         "ProvisionedThroughput": {"ReadCapacityUnits": 1, "WriteCapacityUnits": 1},
                                    }]
                    )
                table.meta.client.get_waiter('table_exists').wait(TableName='menu')
                
            else:
                return 'table cannot be created'

class BucketCreate:
    @staticmethod
    # create restaurent s3 bucket
    def create_bucket(region=None):
        try:
            if region is None:
                s3_client = boto3.client('s3')
                s3_client.create_bucket(Bucket='projrestaurant')
            else:
                s3_client = boto3.client('s3', region_name=region)
                location = {'LocationConstraint': region}
                s3_client.create_bucket(Bucket='projrestaurant',
                                    CreateBucketConfiguration=location)
        except ClientError as e:
            print('here',e)
            logging.error(e)
            return False
        return True