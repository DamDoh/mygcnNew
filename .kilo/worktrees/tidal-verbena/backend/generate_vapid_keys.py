#!/usr/bin/env python3
"""
Generate VAPID keys for WebPush notifications
"""
import base64
import os
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.backends import default_backend

def generate_vapid_keys():
    """Generate VAPID key pair for WebPush"""
    # Generate EC P-256 key pair
    private_key = ec.generate_private_key(
        ec.SECP256R1(),
        default_backend()
    )
    
    # Get public key
    public_key = private_key.public_key()
    
    # Serialize private key in DER format (uncompressed)
    private_der = private_key.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )
    
    # Serialize public key in uncompressed format (0x04 + x + y)
    public_der = public_key.public_bytes(
        encoding=serialization.Encoding.X962,
        format=serialization.PublicFormat.UncompressedPoint
    )
    
    # For WebPush, we need the raw uncompressed public key (65 bytes)
    # The first byte is 0x04 (uncompressed), followed by 32 bytes X, 32 bytes Y
    if public_der[0] != 0x04:
        raise ValueError("Expected uncompressed public key")
    
    # Extract X and Y coordinates (skip the 0x04 byte)
    x_coord = public_der[1:33]
    y_coord = public_der[33:65]
    
    # VAPID public key is the uncompressed point (65 bytes) base64url encoded
    # But many libraries expect just the 64-byte concatenation of X||Y
    vapid_public_key_raw = x_coord + y_coord  # 64 bytes
    
    # Base64url encode (URL-safe base64 without padding)
    vapid_public_key = base64.urlsafe_b64encode(vapid_public_key_raw).decode('utf-8').rstrip('=')
    
    # Private key: base64url encode the raw private key (32 bytes for P-256)
    # Extract the private key value (last 32 bytes of DER encoded private key)
    # For PKCS8 format, the private key is in the last 32 bytes
    private_key_raw = private_der[-32:]
    vapid_private_key = base64.urlsafe_b64encode(private_key_raw).decode('utf-8').rstrip('=')
    
    return vapid_public_key, vapid_private_key

if __name__ == '__main__':
    public_key, private_key = generate_vapid_keys()
    
    print("=" * 60)
    print("VAPID Keys Generated Successfully!")
    print("=" * 60)
    print()
    print("Add these to your .env file:")
    print("-" * 60)
    print(f"VAPID_PUBLIC_KEY={public_key}")
    print(f"VAPID_PRIVATE_KEY={private_key}")
    print(f"VAPID_SUBJECT=mailto:admin@gcn.org")
    print("-" * 60)
    print()
    print("Or set as environment variables:")
    print(f"export VAPID_PUBLIC_KEY='{public_key}'")
    print(f"export VAPID_PRIVATE_KEY='{private_key}'")
    print(f"export VAPID_SUBJECT='mailto:admin@gcn.org'")
    print()
    print("=" * 60)
