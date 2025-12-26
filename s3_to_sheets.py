import os
import boto3
import zipfile
import io
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables from config.env file
load_dotenv('config.env')

# Configuration
# Ideally, load these from environment variables
AWS_ACCESS_KEY_ID = os.getenv('AWS_ACCESS_KEY_ID')
AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY')
AWS_REGION = 'us-east-1'
BUCKET_NAME = 'hireart-snorkel'

# Google Sheets Configuration
# Path to your Google Service Account JSON key file
GOOGLE_CREDS_FILE = 'service_account.json'
# The ID of your Google Sheet (found in the URL)
SPREADSHEET_KEY = 'https://docs.google.com/spreadsheets/d/1EG_Z2ikT6tg68lTI--iBXhfi30HcYH5o4_5c4mfYv8U/edit?gid=1518447045#gid=1518447045'

def get_s3_client():
    return boto3.client(
        's3',
        aws_access_key_id=AWS_ACCESS_KEY_ID,
        aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
        region_name=AWS_REGION
    )

def get_latest_file(s3_client, search_string):
    """Finds the most recent file in S3 containing the search string."""
    paginator = s3_client.get_paginator('list_objects_v2')
    pages = paginator.paginate(Bucket=BUCKET_NAME)
    
    all_files = []
    for page in pages:
        if 'Contents' in page:
            for obj in page['Contents']:
                if search_string in obj['Key']:
                    all_files.append(obj)
    
    if not all_files:
        return None
    
    # Sort by LastModified and get the last one
    files = sorted(all_files, key=lambda x: x['LastModified'])
    latest_file = files[-1]['Key']
    return latest_file

def download_and_extract_csv(s3_client, file_key):
    """Downloads a zip file from S3 and extracts the CSV content."""
    print(f"Downloading {file_key}...")
    obj = s3_client.get_object(Bucket=BUCKET_NAME, Key=file_key)
    buffer = io.BytesIO(obj['Body'].read())
    
    # Try opening as Zip
    try:
        with zipfile.ZipFile(buffer) as z:
            # Assume there is one CSV file in the zip or take the first one
            csv_files = [name for name in z.namelist() if name.endswith('.csv')]
            if not csv_files:
                print(f"No CSV file found in zip {file_key}")
                return None
            
            csv_filename = csv_files[0]
            print(f"Extracting {csv_filename}...")
            with z.open(csv_filename) as f:
                return pd.read_csv(f)
    except zipfile.BadZipFile:
        print(f"File {file_key} is not a valid zip file. Checking if it is GZIP...")
        # Fallback for GZIP if user was correct about .gz
        buffer.seek(0)
        try:
            return pd.read_csv(buffer, compression='gzip')
        except Exception as e:
            print(f"Failed to read {file_key}: {e}")
            return None

def upload_to_sheets(df, sheet_name, spreadsheet_key=None):
    """Uploads a pandas DataFrame to a Google Sheet tab."""
    print(f"Uploading to sheet '{sheet_name}'...")
    
    # Use provided spreadsheet_key or fall back to global default
    target_spreadsheet_key = spreadsheet_key if spreadsheet_key else SPREADSHEET_KEY
    
    try:
        scope = ['https://www.googleapis.com/auth/spreadsheets', 'https://www.googleapis.com/auth/drive']
        creds = Credentials.from_service_account_file(GOOGLE_CREDS_FILE, scopes=scope)
        client = gspread.authorize(creds)

        if target_spreadsheet_key.startswith('http'):
            sheet = client.open_by_url(target_spreadsheet_key)
        else:
            sheet = client.open_by_key(target_spreadsheet_key)
        
        # Try to get the worksheet, or create it if it doesn't exist
        try:
            worksheet = sheet.worksheet(sheet_name)
            worksheet.clear() # Clear existing content
        except gspread.WorksheetNotFound:
            worksheet = sheet.add_worksheet(title=sheet_name, rows=100, cols=20)
            
        # Update data
        # gspread requires lists of lists, handling NaN/inf is needed
        df = df.fillna('')
        worksheet.update([df.columns.values.tolist()] + df.values.tolist())
        print(f"Successfully uploaded to {sheet_name}")
        
    except Exception as e:
        print(f"Error uploading to Google Sheets: {e}")

def main():
    if not AWS_ACCESS_KEY_ID or not AWS_SECRET_ACCESS_KEY:
        print("Error: AWS credentials not found. Please set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY environment variables.")
        return

    s3 = get_s3_client()
    
    # Define the prefix and target sheet name
    # We only care about Snorkel_Offers now
    tasks = [
        {
            'prefix': 'Snorkel_Offers',
            'destinations': [
                {'sheet_name': 'current offers'},
                # Add your second sheet here. 
                # If it's in the same spreadsheet, just provide sheet_name.
                # If it's in a different spreadsheet, provide 'spreadsheet_key' as well.
                {'sheet_name': 'HireArt_offers', 'spreadsheet_key': '1qT-y49OtJ2tWvDezuja-uZJYMLUavkl2KhYvwztuPgY'}
            ]
        }
    ]
    
    for task in tasks:
        print(f"Processing {task['prefix']}...")
        latest_file = get_latest_file(s3, task['prefix'])
        
        if latest_file:
            print(f"Found latest file: {latest_file}")
            df = download_and_extract_csv(s3, latest_file)
            
            if df is not None:
                for dest in task['destinations']:
                    upload_to_sheets(
                        df, 
                        dest['sheet_name'], 
                        spreadsheet_key=dest.get('spreadsheet_key')
                    )
        else:
            print(f"No files found for prefix {task['prefix']}")

if __name__ == "__main__":
    main()

