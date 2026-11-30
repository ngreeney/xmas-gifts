"""Send email from your own Gmail account through the Gmail API.

One-time setup:
  1. In Google Cloud Console, enable the Gmail API and create an OAuth
     client of type "Desktop app". Download its JSON as client_secret.json
     into this folder. On the OAuth consent screen, add your Gmail address
     as a test user.
  2. pip install -r requirements.txt

The first send opens a browser to sign in. The resulting token is saved
in token.json, so later runs don't ask again until it expires (about 7 days
while the app is in "Testing" mode, after which you sign in again).

Only the gmail.send scope is requested: the script can send as you but
cannot read your mail. Sent messages show up in your Gmail "Sent" folder.
"""

import base64
import os
from email.message import EmailMessage

SCOPES = ['https://www.googleapis.com/auth/gmail.send']


def get_service(client_secret='client_secret.json', token_file='token.json'):
    """Return an authorized Gmail API client, signing in through the browser if needed."""
    try:
        from google.auth.exceptions import RefreshError
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError:
        raise SystemExit('Google client libraries are missing; run: pip install -r requirements.txt')

    creds = None
    if os.path.exists(token_file):
        creds = Credentials.from_authorized_user_file(token_file, SCOPES)
    if creds and not creds.valid and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except RefreshError:
            creds = None  # token expired or revoked; sign in again
    if not creds or not creds.valid:
        if not os.path.exists(client_secret):
            raise SystemExit('Missing {}; see the setup notes at the top of mailer.py'.format(client_secret))
        flow = InstalledAppFlow.from_client_secrets_file(client_secret, SCOPES)
        creds = flow.run_local_server(port=0)
    with open(token_file, 'w') as f:
        f.write(creds.to_json())
    return build('gmail', 'v1', credentials=creds, cache_discovery=False)


def build_message(to, subject, text, html=None):
    msg = EmailMessage()
    msg['To'] = to
    msg['Subject'] = subject
    msg.set_content(text)
    if html:
        msg.add_alternative(html, subtype='html')
    return msg


def send(service, msg):
    """Send an EmailMessage from the signed-in account; returns the Gmail message id."""
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    result = service.users().messages().send(userId='me', body={'raw': raw}).execute()
    return result['id']
