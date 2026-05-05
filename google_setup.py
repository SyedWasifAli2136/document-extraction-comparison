import os
from google.oauth2 import service_account
from dotenv import load_dotenv

load_dotenv()

key_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

print("=== Service Account Key Verification ===")
print(f"Key path from .env: {key_path}")

if not key_path:
    print("✗ ERROR: GOOGLE_APPLICATION_CREDENTIALS not set in .env file")
elif not os.path.exists(key_path):
    print(f"✗ ERROR: Key file not found at: {key_path}")
    print("  → You need to download a new JSON key file")
else:
    print(f"✓ Key file exists at: {key_path}")
    
    try:
        # Try to load the credentials
        credentials = service_account.Credentials.from_service_account_file(key_path)
        print(f"✓ Successfully loaded credentials")
        print(f"  Service Account: {credentials.service_account_email}")
        print(f"  Project ID: {credentials.project_id}")
        print(f"  Token URI: {credentials.token_uri}")
    except Exception as e:
        print(f"✗ ERROR loading key file: {e}")
        print("  → The file may be corrupted or in wrong format")