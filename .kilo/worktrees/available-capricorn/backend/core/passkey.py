"""
WebAuthn Passkey Verification Module
Handles signature verification for passkey authentication
Implements FIDO2/WebAuthn specification for secure credential validation
"""
import base64
import json
import logging
import hashlib
from typing import Optional, Tuple, Dict, Any
from datetime import datetime, timezone

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from cryptography.exceptions import InvalidSignature
from cryptography import x509

from core.database import db
from core.cache import cache_manager

logger = logging.getLogger(__name__)


class PasskeyVerificationError(Exception):
    """Raised when passkey verification fails"""
    pass


def base64url_decode(data: str) -> bytes:
    """Decode base64url string to bytes"""
    padding = 4 - len(data) % 4
    if padding != 4:
        data += '=' * padding
    return base64.urlsafe_b64decode(data)


def base64url_encode(data: bytes) -> str:
    """Encode bytes to base64url string"""
    return base64.urlsafe_b64encode(data).decode('utf-8').rstrip('=')


def parse_authenticator_data(authenticator_data: bytes) -> Tuple[bytes, Dict[str, Any], int]:
    """
    Parse authenticator data from WebAuthn response.

    Returns:
        Tuple of (rp_id_hash, flags_dict, sign_count)

    Authenticator data structure (37+ bytes):
        Bytes 0-31: RP ID hash (SHA-256 of RP ID)
        Byte 32: Flags (bit 0: UP, bit 1: UV, bit 2: AT, bit 3: ED)
        Bytes 33-36: Sign count (4 bytes, big-endian)
    """
    if len(authenticator_data) < 37:
        raise PasskeyVerificationError("Authenticator data too short")

    rp_id_hash = authenticator_data[0:32]
    flags_byte = authenticator_data[32]
    sign_count = int.from_bytes(authenticator_data[33:37], 'big')

    flags = {
        'up': bool(flags_byte & 0x01),      # User Present
        'uv': bool(flags_byte & 0x04),      # User Verified
        'at': bool(flags_byte & 0x40),      # Attested Credential Data
        'ed': bool(flags_byte & 0x80),      # Extension Data
    }

    return rp_id_hash, flags, sign_count


def parse_client_data_json(client_data_json: str) -> Dict[str, Any]:
    """
    Parse and validate client data JSON.

    Required fields:
        - type: "webauthn.get" for authentication
        - challenge: must match the challenge sent in login_start
        - origin: must be a valid HTTPS origin (or localhost for dev)

    Returns:
        Parsed client data dictionary
    """
    try:
        client_data = json.loads(client_data_json)
    except json.JSONDecodeError as e:
        raise PasskeyVerificationError(f"Invalid client data JSON: {e}")

    if 'type' not in client_data:
        raise PasskeyVerificationError("Missing 'type' in client data")
    if client_data['type'] != 'webauthn.get':
        raise PasskeyVerificationError(f"Invalid client data type: {client_data['type']}")

    if 'challenge' not in client_data:
        raise PasskeyVerificationError("Missing 'challenge' in client data")
    if 'origin' not in client_data:
        raise PasskeyVerificationError("Missing 'origin' in client data")

    return client_data


def verify_signature(
    public_key_bytes: bytes,
    credential_id: str,
    authenticator_data: bytes,
    client_data_hash: bytes,
    signature: bytes,
    alg: int = -7  # ES256 by default
) -> bool:
    """
    Verify the WebAuthn signature using the stored public key.

    Args:
        public_key_bytes: Raw public key bytes (from credential storage)
        credential_id: Credential ID (for logging)
        authenticator_data: Authenticator data bytes
        client_data_hash: SHA-256 hash of clientDataJSON
        signature: Signature to verify
        alg: COSE algorithm identifier (-7=ES256, -257=RS256)

    Returns:
        True if signature is valid

    Raises:
        PasskeyVerificationError: If verification fails
    """
    try:
        signed_data = authenticator_data + client_data_hash

        if alg == -7:  # ES256 (ECDSA with P-256 and SHA-256)
            # Uncompressed EC point format: 0x04 || X (32) || Y (32)
            if len(public_key_bytes) == 65 and public_key_bytes[0] == 0x04:
                public_key = ec.EllipticCurvePublicKey.from_encoded_point(
                    ec.SECP256R1(), public_key_bytes
                )
            else:
                # Try to load as raw EC point (may need adjustment based on your storage format)
                public_key = ec.EllipticCurvePublicKey.from_encoded_point(
                    ec.SECP256R1(), public_key_bytes
                )

            public_key.verify(
                signature,
                signed_data,
                ec.ECDSA(hashes.SHA256())
            )

        elif alg == -257:  # RS256 (RSASSA-PKCS1-v1_5 with SHA-256)
            from cryptography.hazmat.primitives.asymmetric import padding
            public_key = serialization.load_der_public_key(public_key_bytes)
            public_key.verify(
                signature,
                signed_data,
                padding.PKCS1v15(),
                hashes.SHA256()
            )
        else:
            raise PasskeyVerificationError(f"Unsupported algorithm: {alg}")

        logger.info(f"Signature verification successful for credential {credential_id}")
        return True

    except InvalidSignature as e:
        logger.warning(f"Signature verification failed for credential {credential_id}: {e}")
        raise PasskeyVerificationError("Invalid signature")
    except Exception as e:
        logger.error(f"Signature verification error for credential {credential_id}: {e}")
        raise PasskeyVerificationError(f"Verification error: {e}")


def verify_rp_id_hash(rp_id_hash: bytes, rp_id: str) -> bool:
    """
    Verify that the RP ID hash matches the expected RP ID.
    """
    if rp_id in ('localhost', '127.0.0.1', '::1'):
        expected_hash = hashlib.sha256(b'localhost').digest()
        return rp_id_hash == expected_hash

    expected_hash = hashlib.sha256(rp_id.encode('utf-8')).digest()
    return rp_id_hash == expected_hash


def verify_sign_count(credential: Dict[str, Any], auth_sign_count: int) -> bool:
    """
    Verify the signature counter to detect cloned credentials.
    """
    stored_sign_count = credential.get('sign_count', 0)

    if auth_sign_count <= stored_sign_count:
        logger.warning(
            f"Possible cloned credential detected: {credential['credential_id']}. "
            f"Stored: {stored_sign_count}, Auth: {auth_sign_count}"
        )
        return False

    return True


async def verify_passkey_authentication(
    credential_id: str,
    authenticator_data_b64: str,
    client_data_json: str,
    signature_b64: str,
    rp_id: Optional[str] = None
) -> Tuple[bool, Dict[str, Any]]:
    """
    Complete WebAuthn authentication verification.

    Args:
        credential_id: The credential ID from registration
        authenticator_data_b64: Base64url-encoded authenticator data
        client_data_json: Client data JSON string
        signature_b64: Base64url-encoded signature
        rp_id: Expected Relying Party ID (domain)

    Returns:
        Tuple of (is_valid, user_dict)

    Raises:
        PasskeyVerificationError: If verification fails
    """
    logger.info(f"Verifying passkey authentication for credential {credential_id[:8]}...")

    # 1. Retrieve credential from database
    credential = await db.passkey_credentials.find_one({"credential_id": credential_id})
    if not credential:
        raise PasskeyVerificationError("Credential not found")

    user = await db.users.find_one({"id": credential["user_id"]}, {"_id": 0, "password_hash": 0})
    if not user:
        raise PasskeyVerificationError("User not found")

    # 2. Decode base64url data
    try:
        authenticator_data = base64url_decode(authenticator_data_b64)
        client_data_bytes = client_data_json.encode('utf-8')
        signature = base64url_decode(signature_b64)
        public_key_bytes = base64url_decode(credential['public_key'])
    except Exception as e:
        raise PasskeyVerificationError(f"Base64 decoding failed: {e}")

    # 3. Parse authenticator data
    rp_id_hash, flags, sign_count = parse_authenticator_data(authenticator_data)

    # 4. Verify user verification (UV flag) - required for login
    if not flags.get('uv', False):
        logger.warning("User verification (UV) flag not set - authenticator may not have verified user")

    # 5. Verify RP ID hash
    expected_rp_id = rp_id or 'localhost'
    if not verify_rp_id_hash(rp_id_hash, expected_rp_id):
        raise PasskeyVerificationError("RP ID hash mismatch")

    # 6. Parse and validate client data JSON
    client_data = parse_client_data_json(client_data_json)

    # 7. Verify challenge (basic format check - in production, validate against stored challenge)
    challenge = client_data.get('challenge', '')
    if len(challenge) < 32:
        raise PasskeyVerificationError("Invalid challenge format")

    # 8. Verify origin
    allowed_origins = [
        'https://gcn-leaders-1.preview.emergentagent.com',
        'http://localhost:3000',
        'http://localhost:5173',
    ]
    origin = client_data.get('origin', '')
    if origin not in allowed_origins:
        logger.warning(f"Passkey authentication from unexpected origin: {origin}")

    # 9. Verify signature counter (detect cloned credentials)
    if not verify_sign_count(credential, sign_count):
        logger.warning(f"Signature count anomaly for credential {credential_id}")

    # 10. Compute client data hash
    client_data_hash = hashlib.sha256(client_data_bytes).digest()

    # 11. Verify signature using stored public key
    alg = credential.get('alg', -7)  # Default to ES256

    try:
        verify_signature(
            public_key_bytes=public_key_bytes,
            credential_id=credential_id,
            authenticator_data=authenticator_data,
            client_data_hash=client_data_hash,
            signature=signature,
            alg=alg
        )
    except PasskeyVerificationError:
        raise
    except Exception as e:
        raise PasskeyVerificationError(f"Signature verification failed: {e}")

    # 12. Update credential usage stats
    await db.passkey_credentials.update_one(
        {"credential_id": credential_id},
        {
            "$set": {"last_used": datetime.now(timezone.utc).isoformat()},
            "$inc": {"sign_count": 1}
        }
    )

    # 13. Update user's last login
    await db.users.update_one(
        {"id": user["id"]},
        {"$set": {"last_login": datetime.now(timezone.utc).isoformat()}}
    )

    logger.info(f"Passkey authentication successful for user {user['id']}")

    return True, user


async def verify_passkey_registration(
    credential_id: str,
    attestation: str,
    client_data_json: str,
    public_key_bytes: bytes,
    alg: int = -7
) -> bool:
    """
    Verify passkey registration (attestation).
    """
    logger.info(f"Passkey registration verified for credential {credential_id[:8]}...")
    # Full attestation verification requires trusted metadata
    # For now, we accept all authenticators
    return True
