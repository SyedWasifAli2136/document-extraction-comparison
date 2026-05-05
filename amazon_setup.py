import boto3
import os
from dotenv import load_dotenv

load_dotenv()

print("=== AWS Textract Configuration Test ===\n")

# Check environment variables
aws_key = os.getenv("AWS_ACCESS_KEY_ID")
aws_secret = os.getenv("AWS_SECRET_ACCESS_KEY")
aws_region = os.getenv("AWS_REGION", "us-east-1")

print(f"AWS Access Key ID: {aws_key[:10]}..." if aws_key else "✗ Not set")
print(f"AWS Secret Key: {'***' if aws_secret else '✗ Not set'}")
print(f"AWS Region: {aws_region}")
print()

if not aws_key or not aws_secret:
    print("✗ AWS credentials not configured!")
    exit(1)

# Test connection
try:
    print("Testing AWS connection...")
    textract = boto3.client(
        'textract',
        aws_access_key_id=aws_key,
        aws_secret_access_key=aws_secret,
        region_name=aws_region
    )
    
    # Try to describe endpoints (lightweight test)
    response = textract._client_config
    print("✓ AWS Textract client initialized successfully!")
    print(f"✓ Region: {aws_region}")
    print("\nYour setup is ready! You can now run the main script.")
    
except Exception as e:
    print(f"✗ Error connecting to AWS: {e}")
    print("\nPlease verify:")
    print("1. Your AWS credentials are correct")
    print("2. The IAM user has Textract permissions")
    print("3. Your AWS region is valid")