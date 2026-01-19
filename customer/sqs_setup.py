import boto3

AWS_REGION = "us-east-1"
QUEUE_NAME = "OrderNotificationQueue"


sqs = boto3.client("sqs", region_name=AWS_REGION)

def create_sqs_queue():
    # function to crease SQS queue
    response = sqs.create_queue(QueueName=QUEUE_NAME)
    queue_url = response["QueueUrl"]
    print(f"SQS Queue Created: {queue_url}")
    return queue_url

if __name__ == "__main__":
    create_sqs_queue()
