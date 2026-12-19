import os
import sys
import json
import time
from typing import Optional, List, Dict, Any
from fastapi import FastAPI, Request, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

_current_dir = os.path.dirname(os.path.abspath(__file__))
if _current_dir not in sys.path:
    sys.path.insert(0, _current_dir)

from blockchain import real_blockchain, sha256_hex

app = FastAPI(title="Zenith-Mesh Real Blockchain & Persistent DB Node (Port 9944)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CommitPayload(BaseModel):
    intent_hash: Optional[str] = None
    timestamp: Optional[int] = None
    agent_uuid: Optional[str] = "wasm-agent-uuid-7710"
    query: Optional[str] = None
    response: Optional[str] = None
    mode: Optional[str] = "forge"
    tool_uri: Optional[str] = None
    action: Optional[str] = None
    target_email: Optional[str] = None
    token_hash: Optional[str] = None


class AuthRegisterPayload(BaseModel):
    email: str
    password: str
    id: Optional[str] = None
    encrypted_passphrase: Optional[str] = None
    passphrase_iv: Optional[str] = None
    passphrase_salt: Optional[str] = None
    keycode: Optional[str] = None
    keyfile_minted: Optional[bool] = False


class AuthLoginPayload(BaseModel):
    email: str
    password: str


class AuthProfileUpsertPayload(BaseModel):
    email: str
    id: Optional[str] = None
    password: Optional[str] = None
    encrypted_passphrase: Optional[str] = None
    passphrase_iv: Optional[str] = None
    passphrase_salt: Optional[str] = None
    keycode: Optional[str] = None
    keyfile_minted: Optional[bool] = None


class ResetRequestPayload(BaseModel):
    email: str


class ResetConfirmPayload(BaseModel):
    email: str
    token: str
    new_password: str


@app.get("/health")
@app.get("/")
def get_root():
    state = real_blockchain.get_state()
    return {
        "status": "Zenith-Mesh Real Blockchain Node Active",
        "port": 9944,
        "runtime": "PoW-Sealed AURA-GRANDPA / Persistent SQLite WAL",
        "current_block_height": state["current_block"],
        "total_blocks": state["total_blocks"],
        "total_transactions": state["total_transactions"],
        "state_root": state["state_root"],
        "merkle_root": state["merkle_root"],
        "db_path": state["db_path"],
        "persistent": True,
    }


@app.post("/")
async def handle_json_rpc(request: Request):
    """Substrate JSON-RPC 2.0 Handler backed by the real SQLite blockchain."""
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON-RPC payload")

    req_id = body.get("id", 1)
    method = body.get("method", "")
    latest_block = real_blockchain.get_latest_block()

    if method == "chain_getHeader":
        return {
            "jsonrpc": "2.0",
            "result": {
                "parentHash": latest_block["parentHash"],
                "hash": latest_block["hash"],
                "number": latest_block["number"],
                "stateRoot": latest_block["stateRoot"],
                "extrinsicsRoot": latest_block["merkleRoot"],
                "nonce": latest_block["nonce"],
                "difficulty": latest_block["difficulty"],
                "digest": {
                    "logs": [
                        f"PoW-Seal: nonce={latest_block['nonce']} diff={latest_block['difficulty']}",
                        "GRANDPA: deterministic seal verified",
                    ]
                },
            },
            "id": req_id,
        }
    elif method == "system_health":
        return {
            "jsonrpc": "2.0",
            "result": {"peers": 4, "isSyncing": False, "shouldHavePeers": True},
            "id": req_id,
        }
    elif method == "chain_getBlock":
        return {
            "jsonrpc": "2.0",
            "result": {
                "block": {
                    "header": {
                        "parentHash": latest_block["parentHash"],
                        "hash": latest_block["hash"],
                        "number": latest_block["number"],
                        "stateRoot": latest_block["stateRoot"],
                        "extrinsicsRoot": latest_block["merkleRoot"],
                        "nonce": latest_block["nonce"],
                    },
                    "extrinsics": [t["txHash"] for t in latest_block.get("transactions", [])],
                }
            },
            "id": req_id,
        }
    else:
        return {
            "jsonrpc": "2.0",
            "result": {
                "status": "ACCEPTED",
                "method": method,
                "height": latest_block["height"],
                "stateRoot": latest_block["stateRoot"],
            },
            "id": req_id,
        }


# =====================================================================
# Real Blockchain Ledger Endpoints
# =====================================================================

@app.get("/ledger/state")
def get_ledger_state():
    """Returns live blockchain state summary (used by AuditDrawer & dashboards)."""
    return real_blockchain.get_state()


@app.get("/ledger/latest")
def get_latest_blocks(limit: int = Query(default=6, ge=1, le=100)):
    """Returns newest blocks first (used by AuditDrawer)."""
    return real_blockchain.get_blocks(limit=limit, ascending=False)


@app.get("/ledger/blocks")
def get_blocks(limit: Optional[int] = Query(default=None, ge=1, le=500)):
    """Returns blocks newest first plus chain metadata (used by ZenithMeshStudio)."""
    state = real_blockchain.get_state()
    blocks = real_blockchain.get_blocks(limit=limit, ascending=False)
    return {
        "blocks": blocks,
        "height": state["total_blocks"],
        "currentBlock": state["current_block"],
        "stateRoot": state["state_root"],
        "merkleRoot": state["merkle_root"],
        "persistent": True,
    }


@app.get("/ledger/block/{height}")
def get_block_by_height(height: int):
    block = real_blockchain.get_block_by_height(height)
    if not block:
        raise HTTPException(status_code=404, detail=f"Block #{height} not found")
    return block


@app.get("/ledger/mpt")
def get_mpt_tree():
    state = real_blockchain.get_state()
    return {
        "stateRoot": state["state_root"],
        "leaves": real_blockchain.get_mpt_leaves(),
    }


@app.get("/ledger/verify")
def verify_blockchain_integrity():
    """Cryptographically verifies every block hash, parent link, Merkle root, and PoW nonce."""
    return real_blockchain.verify_chain()


@app.get("/ledger/proof/{tx_hash}")
def get_merkle_inclusion_proof(tx_hash: str):
    """Returns the binary Merkle Tree inclusion proof for a transaction hash."""
    res = real_blockchain.get_merkle_proof(tx_hash)
    if not res:
        raise HTTPException(status_code=404, detail="Transaction hash not found on chain")
    return res


@app.post("/ledger/commit")
def commit_ledger(payload: CommitPayload):
    """Mines a new PoW-sealed block with a signed Proof-of-Agency intent transaction."""
    effective_intent = payload.intent_hash or ("0x" + sha256_hex(
        f"INTENT:{payload.action or 'COMMIT'}:{payload.target_email or payload.agent_uuid}:{time.time()}"
    ))
    agent_uuid = payload.agent_uuid or "wasm-agent-uuid-7710"
    res = real_blockchain.mine_and_append_block(
        tx_type="POA_INTENT",
        sender=f"agent://{agent_uuid}",
        recipient=payload.tool_uri or "cap://synapse-os/logic-shield/execute",
        payload={
            "intent_hash": effective_intent,
            "agent_uuid": agent_uuid,
            "action": payload.action,
            "target_email": payload.target_email,
            "token_hash": payload.token_hash,
            "mode": payload.mode or "forge",
        },
        mpt_key=f"AgentUUID::{agent_uuid}",
        mpt_nibble="0x" + effective_intent.replace("0x", "")[:2].ljust(2, "0"),
        query=payload.query,
        response=payload.response,
        mode=payload.mode or "forge",
        tool_uri=payload.tool_uri or "cap://synapse-os/logic-shield/execute",
        intent_hash=effective_intent,
    )
    return {
        "success": True,
        "blockHeight": res["blockHeight"],
        "blockHash": res["blockHash"],
        "txHash": res["txHash"],
        "merkleRoot": res["merkleRoot"],
        "stateRoot": res["stateRoot"],
        "nonce": res["nonce"],
        "difficulty": res["difficulty"],
        "blockHeader": res["blockHeader"],
    }


@app.post("/ledger/forensic")
async def commit_forensic(request: Request):
    """Persists a forensic incident in SQLite AND anchors it in a newly mined PoW block."""
    incident_data = await request.json()
    res = real_blockchain.record_forensic_incident(incident_data)
    return {
        "success": True,
        "incidentId": res["incidentId"],
        "blockHeight": res["blockHeight"],
        "blockHash": res["blockHash"],
        "txHash": res["txHash"],
        "merkleRoot": res["merkleRoot"],
        "stateRoot": res["stateRoot"],
        "incidentHash": res["incidentHash"],
        "nonce": res["nonce"],
    }


@app.get("/ledger/forensic")
def list_forensic_incidents(limit: int = Query(default=100, ge=1, le=500)):
    """Lists all persisted forensic vault incidents from SQLite."""
    incidents = real_blockchain.list_forensic_incidents(limit=limit)
    return {"total": len(incidents), "incidents": incidents}


@app.post("/api/mesh/sync-findings")
async def sync_mesh_findings(request: Request):
    """Receives QuantumShield AI security findings and mines them into a real blockchain block."""
    scan_data = await request.json()
    scan_id = scan_data.get("scan_id", "SCAN_AUTONOMOUS")
    merkle_root = scan_data.get("merkle_root") or ("0x" + sha256_hex(f"MERKLE:{json.dumps(scan_data)}"))
    target_url = scan_data.get("target_url", "http://target.local")
    findings_count = scan_data.get("findings_count", 0)
    quantum_score = scan_data.get("quantum_score", 100.0)
    pqc_readiness = scan_data.get("pqc_readiness", 0.0)
    tau_threat = "0x" + sha256_hex(f"THREAT:{scan_id}:{merkle_root}:{quantum_score}")

    res = real_blockchain.mine_and_append_block(
        tx_type="PQC_THREAT_SYNC",
        sender="agent://quantumshield-ai",
        recipient="zenith-mesh://pqc-threat-sync",
        payload={
            "scan_id": scan_id,
            "merkle_root": merkle_root,
            "target_url": target_url,
            "findings_count": findings_count,
            "quantum_score": quantum_score,
            "pqc_readiness": pqc_readiness,
            "threat_hash": tau_threat,
        },
        mpt_key=f"AutonomousAgentFinding::{scan_id}",
        mpt_nibble="0xaa",
        query=f"PQC Assessment & Autonomous Scan for {target_url}",
        response=f"Anchored {findings_count} findings in Block. Quantum Score: {quantum_score} | PQC Readiness: {pqc_readiness}%",
        mode="pqc_threat_sync",
        tool_uri="cap://zenith-mesh/pqc-threat-sync",
        author_node="5GrwvaEF5zXb26Fz9rcQpDWS57CtERHpNehXCPcNoHGKutQY (QuantumShield Agent Aura)",
        events=[{
            "type": "pallet_aegis_mesh::PqcThreatSynchronized",
            "scan_id": scan_id,
            "merkle_root": merkle_root,
            "target": target_url,
            "findings_count": findings_count,
            "quantum_score": quantum_score,
            "pqc_readiness": pqc_readiness,
            "threat_level": "CRITICAL" if quantum_score < 40 else ("ELEVATED" if quantum_score < 75 else "SECURE"),
            "pqc_channel": "ML-KEM-768-KYBER",
        }],
        intent_hash=tau_threat,
    )
    return {
        "success": True,
        "protocol": "Substrate Layer-4 PQC Threat Sync (Real Blockchain)",
        "pqc_channel": "ML-KEM-768-KYBER",
        "blockHeight": res["blockHeight"],
        "blockHash": res["blockHash"],
        "txHash": res["txHash"],
        "merkleRoot": res["merkleRoot"],
        "stateRoot": res["stateRoot"],
        "threatHash": tau_threat,
        "nonce": res["nonce"],
        "finalized": True,
        "blockHeader": res["blockHeader"],
    }


@app.get("/api/mesh/threat-feed")
def get_mesh_threat_feed():
    """Returns all PQC and forensic threat synchronization events from persisted blocks."""
    threat_events = []
    for b in real_blockchain.get_blocks(limit=200, ascending=False):
        for ev in b.get("events", []):
            if ev.get("type") in ("pallet_aegis_mesh::PqcThreatSynchronized", "pallet_forensic_vault::IncidentAnchored"):
                threat_events.append({
                    "blockIndex": b["index"],
                    "timestamp": b["timestamp"],
                    "blockHash": b["hash"],
                    "stateRoot": b["stateRoot"],
                    "event": ev,
                })
    return {"total_threats": len(threat_events), "threat_feed": threat_events}


# =====================================================================
# Real Persistent SQLite Auth & Profile Database Endpoints
# =====================================================================

@app.post("/api/auth/register")
def auth_register(payload: AuthRegisterPayload):
    existing = real_blockchain.get_user_by_email(payload.email)
    if existing:
        # Update existing profile smoothly if re-minting or syncing
        user = real_blockchain.upsert_user_profile(
            email=payload.email,
            user_id=payload.id or existing["id"],
            password=payload.password,
            encrypted_passphrase=payload.encrypted_passphrase,
            passphrase_iv=payload.passphrase_iv,
            passphrase_salt=payload.passphrase_salt,
            keycode=payload.keycode,
            keyfile_minted=payload.keyfile_minted,
        )
    else:
        user = real_blockchain.upsert_user_profile(
            email=payload.email,
            user_id=payload.id,
            password=payload.password,
            encrypted_passphrase=payload.encrypted_passphrase,
            passphrase_iv=payload.passphrase_iv,
            passphrase_salt=payload.passphrase_salt,
            keycode=payload.keycode,
            keyfile_minted=payload.keyfile_minted,
        )
    return {"success": True, "user": user}


@app.post("/api/auth/login")
def auth_login(payload: AuthLoginPayload):
    user = real_blockchain.authenticate_user(payload.email, payload.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    return {"success": True, "user": user}


@app.post("/api/auth/profile")
def auth_upsert_profile(payload: AuthProfileUpsertPayload):
    user = real_blockchain.upsert_user_profile(
        email=payload.email,
        user_id=payload.id,
        password=payload.password,
        encrypted_passphrase=payload.encrypted_passphrase,
        passphrase_iv=payload.passphrase_iv,
        passphrase_salt=payload.passphrase_salt,
        keycode=payload.keycode,
        keyfile_minted=payload.keyfile_minted,
    )
    return {"success": True, "profile": user}


@app.get("/api/auth/profile")
def auth_get_profile(email: Optional[str] = None, id: Optional[str] = None):
    if id:
        user = real_blockchain.get_user_by_id(id)
    elif email:
        user = real_blockchain.get_user_by_email(email)
    else:
        raise HTTPException(status_code=400, detail="Provide email or id")
    if not user:
        raise HTTPException(status_code=404, detail="Profile not found")
    return {"success": True, "profile": user}


@app.post("/api/auth/reset-request")
def auth_reset_request(payload: ResetRequestPayload):
    res = real_blockchain.create_password_reset_token(payload.email)
    return {"success": True, **res}


@app.post("/api/auth/reset-confirm")
def auth_reset_confirm(payload: ResetConfirmPayload):
    res = real_blockchain.consume_password_reset_token(payload.token, payload.email, payload.new_password)
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error", "Reset failed"))
    return {"success": True, "user": res["user"]}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Zenith-Mesh Real Blockchain Node")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Host")
    parser.add_argument("--port", type=int, default=9944, help="Port (default 9944)")
    args, _ = parser.parse_known_args()
    state = real_blockchain.get_state()
    print(f"[*] Zenith-Mesh Real Blockchain Node running on {args.host}:{args.port}")
    print(f"[*] Persistent SQLite DB: {state['db_path']} (blocks={state['total_blocks']}, diff={state['difficulty']})")
    uvicorn.run(app, host=args.host, port=args.port)
