"""
Crypto Routes for GCN Backend
Zero-Knowledge E2E Encryption with Public Key Cryptography
Blockchain Impact Receipts
"""
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone
from typing import Optional
import uuid
import hashlib
import json

from core.database import db
from core.auth import get_current_user

router = APIRouter(tags=["Crypto"])


# ============== E2E ENCRYPTION - PUBLIC KEY INFRASTRUCTURE ==============

@router.post("/crypto/keys/generate")
async def generate_key_pair(current_user: dict = Depends(get_current_user)):
    """
    Store user's public key for E2E encryption.
    The private key is generated and stored ONLY on the client side.
    Server never sees or stores private keys (zero-knowledge).
    
    Client should use Web Crypto API to generate:
    - Algorithm: RSA-OAEP or ECDH for key exchange
    - Key size: 4096 bits for RSA or P-384 curve for ECDH
    """
    # This endpoint stores the public key sent from the client
    # The actual key generation happens on the client side
    return {
        "message": "Use client-side Web Crypto API to generate keys",
        "instructions": {
            "algorithm": "ECDH with P-384 curve (recommended) or RSA-OAEP 4096-bit",
            "steps": [
                "1. Generate key pair on client using Web Crypto API",
                "2. Export public key as JWK or SPKI format",
                "3. Store private key in IndexedDB or secure client storage",
                "4. POST public key to /crypto/keys/register"
            ],
            "client_code_example": """
                // Generate ECDH key pair
                const keyPair = await crypto.subtle.generateKey(
                    { name: 'ECDH', namedCurve: 'P-384' },
                    true,
                    ['deriveKey', 'deriveBits']
                );
                // Export public key
                const publicKeyJwk = await crypto.subtle.exportKey('jwk', keyPair.publicKey);
                // Store private key locally (NEVER send to server)
                localStorage.setItem('gcn_private_key', JSON.stringify(
                    await crypto.subtle.exportKey('jwk', keyPair.privateKey)
                ));
            """
        }
    }


@router.post("/crypto/keys/register")
async def register_public_key(key_data: dict, current_user: dict = Depends(get_current_user)):
    """
    Register user's public key for E2E encryption.
    This enables other users to encrypt messages that only this user can decrypt.
    
    Request body:
    - public_key: JWK format public key
    - algorithm: 'ECDH' or 'RSA-OAEP'
    - key_id: Optional client-generated key ID
    """
    public_key = key_data.get("public_key")
    algorithm = key_data.get("algorithm", "ECDH")
    key_id = key_data.get("key_id", str(uuid.uuid4()))
    
    if not public_key:
        raise HTTPException(status_code=400, detail="public_key is required")
    
    # Validate it's a public key (no 'd' parameter which would indicate private key)
    if isinstance(public_key, dict) and 'd' in public_key:
        raise HTTPException(status_code=400, detail="Never send private key to server!")
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Store user's public key
    key_doc = {
        "id": key_id,
        "user_id": current_user["id"],
        "public_key": public_key,
        "algorithm": algorithm,
        "created_at": now,
        "is_active": True
    }
    
    # Mark any existing keys as inactive
    await db.public_keys.update_many(
        {"user_id": current_user["id"]},
        {"$set": {"is_active": False}}
    )
    
    await db.public_keys.insert_one(key_doc)
    
    # Update user record
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$set": {"has_e2e_keys": True, "e2e_key_id": key_id}}
    )
    
    return {
        "message": "Public key registered",
        "key_id": key_id,
        "algorithm": algorithm,
        "zero_knowledge": True,
        "note": "Your private key should ONLY exist on your device"
    }


@router.get("/crypto/keys/{user_id}")
async def get_user_public_key(user_id: str, current_user: dict = Depends(get_current_user)):
    """
    Get another user's public key to encrypt messages for them.
    This is how E2E encryption works - sender encrypts with recipient's public key.
    """
    key = await db.public_keys.find_one(
        {"user_id": user_id, "is_active": True},
        {"_id": 0}
    )
    
    if not key:
        raise HTTPException(status_code=404, detail="User has not registered E2E encryption keys")
    
    return {
        "user_id": user_id,
        "public_key": key["public_key"],
        "algorithm": key["algorithm"],
        "key_id": key["id"]
    }


@router.get("/crypto/keys")
async def get_my_public_key(current_user: dict = Depends(get_current_user)):
    """Get current user's registered public key"""
    key = await db.public_keys.find_one(
        {"user_id": current_user["id"], "is_active": True},
        {"_id": 0}
    )
    
    if not key:
        return {"has_keys": False, "message": "No E2E keys registered"}
    
    return {
        "has_keys": True,
        "key_id": key["id"],
        "algorithm": key["algorithm"],
        "public_key": key["public_key"],
        "created_at": key["created_at"]
    }


@router.delete("/crypto/keys")
async def revoke_keys(current_user: dict = Depends(get_current_user)):
    """
    Revoke all E2E encryption keys.
    Use this if you believe your private key was compromised.
    """
    await db.public_keys.update_many(
        {"user_id": current_user["id"]},
        {"$set": {"is_active": False, "revoked_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$set": {"has_e2e_keys": False, "e2e_key_id": None}}
    )
    
    return {"message": "All keys revoked. Generate new keys to continue using E2E encryption."}


# ============== BLOCKCHAIN IMPACT RECEIPTS ==============

def generate_receipt_hash(data: dict) -> str:
    """Generate SHA-256 hash of receipt data"""
    # Canonicalize the data
    canonical = json.dumps(data, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(canonical.encode()).hexdigest()


def generate_merkle_root(hashes: list) -> str:
    """Generate Merkle root from list of hashes"""
    if not hashes:
        return hashlib.sha256(b"empty").hexdigest()
    
    if len(hashes) == 1:
        return hashes[0]
    
    # Pad to even number
    if len(hashes) % 2 == 1:
        hashes.append(hashes[-1])
    
    # Build tree
    while len(hashes) > 1:
        new_level = []
        for i in range(0, len(hashes), 2):
            combined = hashes[i] + hashes[i+1]
            new_level.append(hashlib.sha256(combined.encode()).hexdigest())
        hashes = new_level
    
    return hashes[0]


@router.post("/blockchain/receipts/mint")
async def mint_impact_receipt(receipt_data: dict, current_user: dict = Depends(get_current_user)):
    """
    Mint an immutable blockchain impact receipt.
    
    This creates a cryptographic proof of impact that cannot be altered.
    The receipt is stored on-chain (simulated) with a unique hash.
    
    Request body:
    - impact_type: 'solution', 'event', 'milestone', 'connection', 'vote'
    - reference_id: ID of the related item
    - metrics: { points_earned, sector, category }
    - description: Human-readable description
    """
    impact_type = receipt_data.get("impact_type")
    reference_id = receipt_data.get("reference_id")
    metrics = receipt_data.get("metrics", {})
    description = receipt_data.get("description", "")
    
    if not impact_type or not reference_id:
        raise HTTPException(status_code=400, detail="impact_type and reference_id required")
    
    now = datetime.now(timezone.utc).isoformat()
    receipt_id = str(uuid.uuid4())
    
    # Get previous receipt for chain linking
    prev_receipt = await db.impact_receipts.find_one(
        {"user_id": current_user["id"]},
        sort=[("block_number", -1)]
    )
    prev_hash = prev_receipt["receipt_hash"] if prev_receipt else "0" * 64
    block_number = (prev_receipt["block_number"] + 1) if prev_receipt else 1
    
    # Create receipt data
    receipt_payload = {
        "receipt_id": receipt_id,
        "user_id": current_user["id"],
        "user_name": current_user["full_name"],
        "impact_type": impact_type,
        "reference_id": reference_id,
        "metrics": metrics,
        "description": description,
        "timestamp": now,
        "block_number": block_number,
        "prev_hash": prev_hash
    }
    
    # Generate cryptographic hash
    receipt_hash = generate_receipt_hash(receipt_payload)
    
    # Create full receipt document
    receipt_doc = {
        "id": receipt_id,
        "user_id": current_user["id"],
        "user_name": current_user["full_name"],
        "impact_type": impact_type,
        "reference_id": reference_id,
        "metrics": metrics,
        "description": description,
        "timestamp": now,
        "block_number": block_number,
        "prev_hash": prev_hash,
        "receipt_hash": receipt_hash,
        "verified": True,
        "chain": "gcn-impact-chain"
    }
    
    await db.impact_receipts.insert_one(receipt_doc)
    
    # Update user's total receipts
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$inc": {"impact_receipts_count": 1}}
    )
    
    return {
        "message": "Impact receipt minted",
        "receipt_id": receipt_id,
        "receipt_hash": receipt_hash,
        "block_number": block_number,
        "prev_hash": prev_hash,
        "timestamp": now,
        "verification_url": f"/api/blockchain/receipts/{receipt_id}/verify"
    }


@router.get("/blockchain/receipts/{receipt_id}/verify")
async def verify_impact_receipt(receipt_id: str):
    """
    Verify the authenticity and integrity of an impact receipt.
    Returns the receipt data and proof of authenticity.
    """
    receipt = await db.impact_receipts.find_one({"id": receipt_id}, {"_id": 0})
    
    if not receipt:
        raise HTTPException(status_code=404, detail="Receipt not found")
    
    # Reconstruct and verify hash
    receipt_payload = {
        "receipt_id": receipt["id"],
        "user_id": receipt["user_id"],
        "user_name": receipt["user_name"],
        "impact_type": receipt["impact_type"],
        "reference_id": receipt["reference_id"],
        "metrics": receipt["metrics"],
        "description": receipt["description"],
        "timestamp": receipt["timestamp"],
        "block_number": receipt["block_number"],
        "prev_hash": receipt["prev_hash"]
    }
    
    computed_hash = generate_receipt_hash(receipt_payload)
    is_valid = computed_hash == receipt["receipt_hash"]
    
    # Check chain integrity
    chain_valid = True
    if receipt["block_number"] > 1:
        prev_receipt = await db.impact_receipts.find_one({
            "user_id": receipt["user_id"],
            "block_number": receipt["block_number"] - 1
        })
        if prev_receipt:
            chain_valid = prev_receipt["receipt_hash"] == receipt["prev_hash"]
    
    return {
        "receipt": receipt,
        "verification": {
            "hash_valid": is_valid,
            "chain_valid": chain_valid,
            "computed_hash": computed_hash,
            "stored_hash": receipt["receipt_hash"],
            "verified_at": datetime.now(timezone.utc).isoformat()
        }
    }


@router.get("/blockchain/receipts")
async def get_my_impact_receipts(
    current_user: dict = Depends(get_current_user),
    skip: int = 0,
    limit: int = 20,
    impact_type: Optional[str] = None
):
    """Get user's impact receipts (blockchain history)"""
    query = {"user_id": current_user["id"]}
    if impact_type:
        query["impact_type"] = impact_type
    
    receipts = await db.impact_receipts.find(query, {"_id": 0}).sort("block_number", -1).skip(skip).limit(limit).to_list(limit)
    total = await db.impact_receipts.count_documents(query)
    
    return {
        "receipts": receipts,
        "total": total,
        "chain": "gcn-impact-chain"
    }


@router.get("/blockchain/receipts/user/{user_id}")
async def get_user_impact_receipts(user_id: str, skip: int = 0, limit: int = 20):
    """Get a user's public impact receipts"""
    receipts = await db.impact_receipts.find(
        {"user_id": user_id},
        {"_id": 0}
    ).sort("block_number", -1).skip(skip).limit(limit).to_list(limit)
    
    total = await db.impact_receipts.count_documents({"user_id": user_id})
    
    return {
        "receipts": receipts,
        "total": total,
        "user_id": user_id
    }


@router.get("/blockchain/chain/stats")
async def get_chain_stats(current_user: dict = Depends(get_current_user)):
    """Get blockchain statistics"""
    total_receipts = await db.impact_receipts.count_documents({})
    user_receipts = await db.impact_receipts.count_documents({"user_id": current_user["id"]})
    
    # Get type distribution
    type_pipeline = [
        {"$group": {"_id": "$impact_type", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    type_stats = await db.impact_receipts.aggregate(type_pipeline).to_list(None)
    
    # Get latest block
    latest = await db.impact_receipts.find_one(
        {"user_id": current_user["id"]},
        sort=[("block_number", -1)]
    )
    
    return {
        "chain": "gcn-impact-chain",
        "total_receipts": total_receipts,
        "user_receipts": user_receipts,
        "user_latest_block": latest["block_number"] if latest else 0,
        "impact_types": {item["_id"]: item["count"] for item in type_stats if item["_id"]}
    }


@router.get("/blockchain/merkle-proof/{user_id}")
async def get_merkle_proof(user_id: str, current_user: dict = Depends(get_current_user)):
    """
    Generate a Merkle proof for a user's impact history.
    This provides cryptographic proof of all their contributions.
    """
    receipts = await db.impact_receipts.find(
        {"user_id": user_id},
        {"receipt_hash": 1}
    ).to_list(None)
    
    if not receipts:
        return {"merkle_root": None, "total_receipts": 0}
    
    hashes = [r["receipt_hash"] for r in receipts]
    merkle_root = generate_merkle_root(hashes)
    
    return {
        "user_id": user_id,
        "merkle_root": merkle_root,
        "total_receipts": len(receipts),
        "proof_timestamp": datetime.now(timezone.utc).isoformat(),
        "algorithm": "SHA-256 Merkle Tree"
    }
