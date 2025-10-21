"""
auth_helpers.py
---------------
Handles Firebase initialization, credential encryption/decryption, 
and Firestore interactions for storing/retrieving user credentials.
"""

import os
import firebase_admin
from firebase_admin import credentials, firestore
from cryptography.fernet import Fernet

# --- Firebase Initialization ---

def initialize_firebase():
    """
    Initializes the Firebase Admin SDK using environment variables.
    """
    if not firebase_admin._apps:
        firebase_creds_json = os.getenv("FIREBASE_CREDENTIALS_JSON")
        if not firebase_creds_json:
            raise ValueError("FIREBASE_CREDENTIALS_JSON environment variable not set.")
        
        creds = credentials.Certificate(firebase_creds_json)
        firebase_admin.initialize_app(creds)

# --- Encryption/Decryption ---

def get_encryption_key():
    """
    Retrieves the encryption key from environment variables.
    """
    key = os.getenv("ENCRYPTION_KEY")
    if not key:
        raise ValueError("ENCRYPTION_KEY environment variable not set.")
    return key.encode()

def encrypt_credential(data: str) -> bytes:
    """
    Encrypts a string using the application's encryption key.
    """
    f = Fernet(get_encryption_key())
    return f.encrypt(data.encode())

def decrypt_credential(encrypted_data: bytes) -> str:
    """
    Decrypts data using the application's encryption key.
    """
    f = Fernet(get_encryption_key())
    return f.decrypt(encrypted_data).decode()

# --- Firestore Operations ---

def save_user_credentials(user_id: str, creds_data: dict):
    """
    Saves encrypted user credentials to Firestore.
    """
    db = firestore.client()
    user_ref = db.collection("user_credentials").document(user_id)
    
    encrypted_creds = {
        "openai_api_key": encrypt_credential(creds_data["openai_api_key"]),
        "google_refresh_token": encrypt_credential(creds_data["google_refresh_token"])
    }
    
    user_ref.set(encrypted_creds)

def get_user_credentials(user_id: str) -> dict:
    """
    Retrieves and decrypts user credentials from Firestore.
    """
    db = firestore.client()
    user_ref = db.collection("user_credentials").document(user_id)
    doc = user_ref.get()

    if not doc.exists:
        return None

    encrypted_creds = doc.to_dict()
    return {
        "openai_api_key": decrypt_credential(encrypted_creds["openai_api_key"]),
        "google_refresh_token": decrypt_credential(encrypted_creds["google_refresh_token"])
    }
