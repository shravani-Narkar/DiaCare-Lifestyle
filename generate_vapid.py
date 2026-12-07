"""Generate VAPID keys for Web Push.  Run once:  python generate_vapid.py"""
import base64

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec


def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


key = ec.generate_private_key(ec.SECP256R1())
private = key.private_numbers().private_value.to_bytes(32, "big")
public = key.public_key().public_bytes(
    serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)

print("\nAdd these two lines to your .env file (and to Render env vars):\n")
print(f"VAPID_PRIVATE_KEY={b64(private)}")
print(f"VAPID_PUBLIC_KEY={b64(public)}")
print("VAPID_SUBJECT=mailto:you@example.com\n")
print("Keep the private key secret. Do not commit it.\n")
