import firebase_admin
from firebase_admin import credentials, storage
import os

# Initialize Firebase only once
if not firebase_admin._apps:
    config = {
        "apiKey": "AIzaSyCJfK55SILG8X0QHFzFoBMh1Eyu4lq-oHM",
        "authDomain": "test1-3a1ac.firebaseapp.com",
        "databaseURL": "https://test1-3a1ac-default-rtdb.firebaseio.com",
        "projectId": "test1-3a1ac",
        "storageBucket": "test1-3a1ac.appspot.com",
        "messagingSenderId": "1079616842106",
        "appId": "1:1079616842106:web:691b33a5a4bb1ac3dacec3",
        "measurementId": "G-39HFM41EB3"
    }

    # You must download your Firebase Admin SDK key JSON from console → Service Accounts
    cred = credentials.Certificate(r"app\firebase-service-account.json")
    firebase_admin.initialize_app(cred, {"storageBucket": config["storageBucket"]})

bucket = storage.bucket()


def upload_to_firebase(local_path: str, filename: str) -> str:
    """Uploads file to Firebase Storage and returns the public URL"""
    blob = bucket.blob(f"uploads/{filename}")
    blob.upload_from_filename(local_path)
    blob.make_public()  # Optional: make accessible via public URL
    print(f"✅ Uploaded to Firebase: {blob.public_url}")
    return blob.public_url
