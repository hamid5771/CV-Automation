import os
import base64
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from db_manager import extract_and_store_jobs
from datetime import datetime

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/gmail.modify']

# File paths
CREDENTIALS_FILE = 'credentials/credentials.json'
TOKEN_FILE = 'credentials/token.json'

def get_gmail_service():
    """Handles authentication and returns the Gmail API service object."""
    creds = None
    
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
            
        os.makedirs(os.path.dirname(TOKEN_FILE), exist_ok=True)
        with open(TOKEN_FILE, 'w') as token:
            token.write(creds.to_json())

    return build('gmail', 'v1', credentials=creds)

def fetch_linkedin_emails(service):
    """Searches for recent UNREAD LinkedIn job alerts and processes them."""
    
    days_to_check = 4  # Change this to 1 or 2 for daily runs
    query = f'is:unread newer_than:{days_to_check}d (from:"LinkedIn Job Alerts" OR from:"LinkedIn Job Recommendations")'
    
    print(f"Searching for matching emails using query:\n{query}\nin the last {days_to_check} days...")
    result = service.users().messages().list(userId='me', q=query).execute()
    messages = result.get('messages', [])

    if not messages:
        print(f"No matching unread LinkedIn emails found from the last {days_to_check} days.")
        return []

    print(f"Found {len(messages)} matching unread emails. Fetching content...")
    
    email_data = []
    # Fetching up to 5 emails for testing
    for msg in messages[:5]:
        txt = service.users().messages().get(userId='me', id=msg['id']).execute()
        
        payload = txt.get('payload', {})
        headers = payload.get('headers', [])
        
        subject = next((header['value'] for header in headers if header['name'] == 'Subject'), 'No Subject')
        date = next((header['value'] for header in headers if header['name'] == 'Date'), 'No Date')
        
        body = ""
        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/html':
                    data = part['body'].get('data', '')
                    body = base64.urlsafe_b64decode(data).decode('utf-8')
                    break
        else:
            data = payload['body'].get('data', '')
            if data:
                body = base64.urlsafe_b64decode(data).decode('utf-8')

        email_data.append({
            'id': msg['id'],
            'subject': subject,
            'date': date,
            'html_body': body
        })

    return email_data

if __name__ == '__main__':
    print("Initializing Gmail API...")
    gmail_service = get_gmail_service()
    
    emails = fetch_linkedin_emails(gmail_service)
    
    if emails:
        print(f"\nSuccessfully processed {len(emails)} emails. Extracting links...")
        # Pass the downloaded emails directly into database manager
        extract_and_store_jobs(emails)