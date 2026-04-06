import base64
import hashlib
from cryptography.fernet import Fernet

def generate_key_from_password(password: str) -> bytes:
    hashed = hashlib.sha256(password.encode()).digest()
    return base64.urlsafe_b64encode(hashed)

def encrypt_text(text: str, password: str) -> str:
    key = generate_key_from_password(password)
    f = Fernet(key)
    encrypted_data = f.encrypt(text.encode())
    return encrypted_data.decode()

def decrypt_text(encrypted_text: str, password: str) -> str:
    key = generate_key_from_password(password)
    f = Fernet(key)
    decrypted_data = f.decrypt(encrypted_text.encode())
    return decrypted_data.decode()