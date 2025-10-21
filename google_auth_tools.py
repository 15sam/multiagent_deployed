"""
google_auth_tools.py
--------------------
Handles Google OAuth and the creation of the Google Calendar service.
"""

import os
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/calendar']

def get_calendar_service_from_token(refresh_token: str):
    """
    Creates a Google Calendar service object from a refresh token.
    """
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")

    if not client_id or not client_secret:
        raise ValueError("GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET environment variables not set.")

    creds = Credentials.from_authorized_user_info(
        info={
            "refresh_token": refresh_token,
            "client_id": client_id,
            "client_secret": client_secret,
        },
        scopes=SCOPES
    )

    return build('calendar', 'v3', credentials=creds)
