"""
Zenith-Mesh Real Cryptographic Blockchain & Persistent SQLite Database Engine.

Implements:
- Persistent SQLite storage (WAL mode, foreign keys, crash-safe)
- Genesis block (#0) anchored deterministically
- Real SHA-256 block chaining (previous_hash -> block_hash)
- Real Binary Merkle Tree root calculation + Merkle inclusion proofs
- Real Proof-of-Work / Aura Seal mining (configurable leading-zero difficulty)
- Real full-chain cryptographic verification (tamper detection)
- Persistent Merkle-Patricia Trie (MPT) state leaves
- Persistent User Auth / Profile DB & Password Reset tokens
- Persistent Forensic Vault Incidents
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import threading
import time
from typing import Any, Dict, List, Optional, Tuple


DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aegis_ledger.db")
DEFAULT_DIFFICULTY = int(os.environ.get("AEGIS_POW_DIFFICULTY", "2"))
VALIDATOR_NODE = "5GrwvaEF5zXb26Fz9rcQpDWS57CtERHpNehXCPcNoHGKutQY (Alice - Aura #1)"
CHAIN_SIGNING_SECRET = os.environ.get("AEGIS_CHAIN_SECRET", "AEGIS_PRIME_ZENITH_MESH_L4_KEY").encode("utf-8")


def sha256_hex(data: str | bytes) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def sign_payload(payload_str: str) -> str:
    return hmac.new(CHAIN_SIGNING_SECRET, payload_str.encode("utf-8"), hashlib.sha256).hexdigest()


def compute_merkle_root(tx_hashes: List[str]) -> str:
    """Computes a genuine binary Merkle Tree root from transaction hashes."""
    if not tx_hashes:
        return "0x" + sha256_hex("EMPTY_MERKLE_TREE")
    level = [h[2:] if h.startswith("0x") else h for h in tx_hashes]
    while len(level) > 1:
        next_level: List[str] = []
        for i in range(0, len(level), 2):
            left = level[i]
            right = level[i + 1] if i + 1 < len(level) else left
            next_level.append(sha256_hex(left + right))
        level = next_level
    return "0x" + level[0]


def compute_merkle_proof(tx_hashes: List[str], target_tx_hash: str) -> Optional[List[Dict[str, str]]]:
    """Computes a Merkle inclusion proof (sibling hashes + position) for target_tx_hash."""
    norm_target = target_tx_hash[2:] if target_tx_hash.startswith("0x") else target_tx_hash
    level = [h[2:] if h.startswith("0x") else h for h in tx_hashes]
    if norm_target not in level:
        return None

    idx = level.index(norm_target)
    proof: List[Dict[str, str]] = []
    while len(level) > 1:
        is_right = (idx % 2) == 1
        sibling_idx = idx - 1 if is_right else idx + 1
        if sibling_idx >= len(level):
            sibling_idx = idx
        proof.append({
            "hash": "0x" + level[sibling_idx],
            "position": "left" if is_right else "right",
        })
        next_level: List[str] = []
        for i in range(0, len(level), 2):
            left = level[i]
            right = level[i + 1] if i + 1 < len(level) else left
            next_level.append(sha256_hex(left + right))
        level = next_level
        idx //= 2
    return proof


def hash_password(password: str, salt: Optional[str] = None) -> Tuple[str, str]:
    """PBKDF2-HMAC-SHA256 salted password hashing."""
    if salt is None:
        salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return dk.hex(), salt


def verify_password(password: str, stored_hash: str, salt: str) -> bool:
    computed, _ = hash_password(password, salt)
    return hmac.compare_digest(computed, stored_hash)


class RealBlockchainLedger:
    """
    SQLite-backed cryptographic blockchain with real PoW sealing,
    binary Merkle trees, inclusion proofs, full-chain verification,
    and unified persistent database tables for auth & forensic records.
    """

    def __init__(self, db_path: str = DB_PATH, difficulty: int = DEFAULT_DIFFICULTY) -> None:
        self.db_path = db_path
        self.difficulty = max(1, min(difficulty, 4))
        self._lock = threading.RLock()
        self._init_db()
        self._ensure_genesis()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=20.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _init_db(self) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS blocks (
                        height INTEGER PRIMARY KEY,
                        block_hash TEXT UNIQUE NOT NULL,
                        previous_hash TEXT NOT NULL,
                        merkle_root TEXT NOT NULL,
                        state_root TEXT NOT NULL,
                        timestamp INTEGER NOT NULL,
                        timestamp_iso TEXT NOT NULL,
                        nonce INTEGER NOT NULL,
                        difficulty INTEGER NOT NULL,
                        validator TEXT NOT NULL,
                        tx_count INTEGER NOT NULL DEFAULT 0,
                        block_json TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS transactions (
                        tx_hash TEXT PRIMARY KEY,
                        block_height INTEGER NOT NULL,
                        tx_type TEXT NOT NULL,
                        sender TEXT NOT NULL,
                        recipient TEXT NOT NULL,
                        payload_json TEXT NOT NULL,
                        signature TEXT NOT NULL,
                        timestamp INTEGER NOT NULL,
                        FOREIGN KEY (block_height) REFERENCES blocks(height) ON DELETE CASCADE
                    );

                    CREATE TABLE IF NOT EXISTS mpt_leaves (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        leaf_key TEXT NOT NULL,
                        nibble_path TEXT NOT NULL,
                        val TEXT NOT NULL,
                        block_height INTEGER NOT NULL,
                        created_at TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS users (
                        id TEXT PRIMARY KEY,
                        email TEXT UNIQUE NOT NULL,
                        password_hash TEXT NOT NULL,
                        password_salt TEXT NOT NULL,
                        encrypted_passphrase TEXT,
                        passphrase_iv TEXT,
                        passphrase_salt TEXT,
                        keycode TEXT,
                        keyfile_minted INTEGER NOT NULL DEFAULT 0,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS password_resets (
                        token TEXT PRIMARY KEY,
                        email TEXT NOT NULL,
                        issued_at INTEGER NOT NULL,
                        expires_at INTEGER NOT NULL,
                        used INTEGER NOT NULL DEFAULT 0
                    );

                    CREATE TABLE IF NOT EXISTS forensic_incidents (
                        id TEXT PRIMARY KEY,
                        attacker_ip TEXT NOT NULL,
                        fingerprint_tcp TEXT,
                        canary_id TEXT NOT NULL,
                        t_capture TEXT NOT NULL,
                        incident_hash TEXT NOT NULL,
                        block_height INTEGER,
                        reason TEXT,
                        target_user TEXT,
                        severity TEXT NOT NULL DEFAULT 'CRITICAL',
                        status TEXT NOT NULL DEFAULT 'ATTRIBUTED_AND_SEALED'
                    );

                    CREATE INDEX IF NOT EXISTS idx_tx_height ON transactions(block_height);
                    CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
                    CREATE INDEX IF NOT EXISTS idx_forensic_height ON forensic_incidents(block_height);
                    """
                )
                conn.commit()
            finally:
                conn.close()

    def _compute_mpt_root_from_conn(self, conn: sqlite3.Connection) -> str:
        rows = conn.execute(
            "SELECT leaf_key, nibble_path, val FROM mpt_leaves ORDER BY id ASC"
        ).fetchall()
        if not rows:
            return "0x" + sha256_hex("EMPTY_MPT_ROOT")
        leaf_hashes = [
            sha256_hex(f"LEAF:{r['leaf_key']}:{r['nibble_path']}:{r['val']}") for r in rows
        ]
        level = leaf_hashes
        while len(level) > 1:
            nxt: List[str] = []
            for i in range(0, len(level), 2):
                right = level[i + 1] if i + 1 < len(level) else level[i]
                nxt.append(sha256_hex(level[i] + right))
            level = nxt
        return "0x" + level[0]

    def _compute_header_hash(
        self,
        height: int,
        previous_hash: str,
        merkle_root: str,
        state_root: str,
        timestamp: int,
        nonce: int,
        difficulty: int,
        validator: str,
    ) -> str:
        header_canonical = json.dumps(
            {
                "height": height,
                "previousHash": previous_hash,
                "merkleRoot": merkle_root,
                "stateRoot": state_root,
                "timestamp": timestamp,
                "nonce": nonce,
                "difficulty": difficulty,
                "validator": validator,
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        return "0x" + sha256_hex(header_canonical)

    def _mine_block_header(
        self,
        height: int,
        previous_hash: str,
        merkle_root: str,
        state_root: str,
        timestamp: int,
        difficulty: int,
        validator: str,
    ) -> Tuple[int, str]:
        target_prefix = "0x" + ("0" * difficulty)
        nonce = 0
        while True:
            digest = self._compute_header_hash(
                height, previous_hash, merkle_root, state_root, timestamp, nonce, difficulty, validator
            )
            if digest.startswith(target_prefix):
                return nonce, digest
            nonce += 1

    def _build_tx(
        self,
        tx_type: str,
        sender: str,
        recipient: str,
        payload: Dict[str, Any],
        timestamp: int,
    ) -> Dict[str, Any]:
        payload_json = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        raw = f"{tx_type}|{sender}|{recipient}|{timestamp}|{payload_json}"
        tx_hash = "0x" + sha256_hex(raw)
        sig = "0x" + sign_payload(tx_hash)
        return {
            "txHash": tx_hash,
            "txType": tx_type,
            "sender": sender,
            "recipient": recipient,
            "payload": payload,
            "payloadJson": payload_json,
            "signature": sig,
            "timestamp": timestamp,
        }

    def _ensure_genesis(self) -> None:
        with self._lock:
            conn = self._connect()
            try:
                count = conn.execute("SELECT COUNT(*) FROM blocks").fetchone()[0]
                if count > 0:
                    return
                ts = int(time.time())
                ts_iso = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts))
                prev_hash = "0x" + ("0" * 64)

                genesis_tx = self._build_tx(
                    tx_type="GENESIS",
                    sender="system://aegis-prime",
                    recipient="chain://zenith-mesh",
                    payload={
                        "message": "Zenith-Mesh Sovereign Real Blockchain Genesis",
                        "consensus": "PoW-Sealed AURA-GRANDPA",
                        "hashAlgo": "SHA-256",
                        "merkleTree": "Binary SHA-256",
                    },
                    timestamp=ts,
                )

                conn.execute(
                    "INSERT INTO mpt_leaves (leaf_key, nibble_path, val, block_height, created_at) VALUES (?, ?, ?, ?, ?)",
                    ("AgentUUID::genesis-system-agent", "0x00", genesis_tx["txHash"], 0, ts_iso),
                )
                state_root = self._compute_mpt_root_from_conn(conn)
                merkle_root = compute_merkle_root([genesis_tx["txHash"]])
                nonce, block_hash = self._mine_block_header(
                    0, prev_hash, merkle_root, state_root, ts, self.difficulty, VALIDATOR_NODE
                )

                block_obj = {
                    "index": 0,
                    "height": 0,
                    "number": "0x0",
                    "hash": block_hash,
                    "parentHash": prev_hash,
                    "previousHash": prev_hash,
                    "merkleRoot": merkle_root,
                    "stateRoot": state_root,
                    "extrinsicsRoot": merkle_root,
                    "timestamp": ts_iso,
                    "timestampUnix": ts,
                    "nonce": nonce,
                    "difficulty": self.difficulty,
                    "authorNode": VALIDATOR_NODE,
                    "slotNumber": 0,
                    "finalized": True,
                    "consensus": "PoW-Sealed AURA-GRANDPA",
                    "intentHash": genesis_tx["txHash"],
                    "txCount": 1,
                    "transactions": [
                        {
                            "txHash": genesis_tx["txHash"],
                            "txType": genesis_tx["txType"],
                            "sender": genesis_tx["sender"],
                            "recipient": genesis_tx["recipient"],
                            "signature": genesis_tx["signature"],
                            "payload": genesis_tx["payload"],
                            "timestamp": genesis_tx["timestamp"],
                        }
                    ],
                    "query": "Genesis System Boot & IEEE Dual-Shield Bus Authorization",
                    "response": "Real SHA-256 blockchain initialized with Genesis Block #0, PoW sealing, and persistent SQLite storage.",
                    "mode": "genesis",
                    "toolUri": "cap://zenith-mesh/genesis",
                    "events": [{"type": "SubstratePalletPoA::GenesisInitialized", "txHash": genesis_tx["txHash"]}],
                }

                conn.execute(
                    """
                    INSERT INTO blocks (
                        height, block_hash, previous_hash, merkle_root, state_root,
                        timestamp, timestamp_iso, nonce, difficulty, validator, tx_count, block_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        0,
                        block_hash,
                        prev_hash,
                        merkle_root,
                        state_root,
                        ts,
                        ts_iso,
                        nonce,
                        self.difficulty,
                        VALIDATOR_NODE,
                        1,
                        json.dumps(block_obj),
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO transactions (
                        tx_hash, block_height, tx_type, sender, recipient, payload_json, signature, timestamp
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        genesis_tx["txHash"],
                        0,
                        genesis_tx["txType"],
                        genesis_tx["sender"],
                        genesis_tx["recipient"],
                        genesis_tx["payloadJson"],
                        genesis_tx["signature"],
                        genesis_tx["timestamp"],
                    ),
                )
                conn.commit()
            finally:
                conn.close()

    def mine_and_append_block(
        self,
        tx_type: str,
        sender: str,
        recipient: str,
        payload: Dict[str, Any],
        mpt_key: Optional[str] = None,
        mpt_nibble: str = "0x01",
        query: Optional[str] = None,
        response: Optional[str] = None,
        mode: str = "forge",
        tool_uri: str = "cap://synapse-os/logic-shield/execute",
        author_node: str = VALIDATOR_NODE,
        events: Optional[List[Dict[str, Any]]] = None,
        intent_hash: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Creates a signed transaction, updates MPT state, mines a PoW block, and commits atomically to SQLite."""
        with self._lock:
            conn = self._connect()
            try:
                last_row = conn.execute(
                    "SELECT height, block_hash FROM blocks ORDER BY height DESC LIMIT 1"
                ).fetchone()
                new_height = (last_row["height"] + 1) if last_row else 0
                prev_hash = last_row["block_hash"] if last_row else ("0x" + "0" * 64)

                ts = int(time.time())
                ts_iso = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts))

                tx = self._build_tx(tx_type, sender, recipient, payload, ts)
                merkle_root = compute_merkle_root([tx["txHash"]])

                if mpt_key:
                    conn.execute(
                        "INSERT INTO mpt_leaves (leaf_key, nibble_path, val, block_height, created_at) VALUES (?, ?, ?, ?, ?)",
                        (mpt_key, mpt_nibble, intent_hash or tx["txHash"], new_height, ts_iso),
                    )
                state_root = self._compute_mpt_root_from_conn(conn)

                nonce, block_hash = self._mine_block_header(
                    new_height, prev_hash, merkle_root, state_root, ts, self.difficulty, author_node
                )

                effective_intent = intent_hash or tx["txHash"]
                tx_public = {
                    "txHash": tx["txHash"],
                    "txType": tx["txType"],
                    "sender": tx["sender"],
                    "recipient": tx["recipient"],
                    "signature": tx["signature"],
                    "payload": tx["payload"],
                    "timestamp": tx["timestamp"],
                }

                block_obj = {
                    "index": new_height,
                    "height": new_height,
                    "number": hex(new_height),
                    "hash": block_hash,
                    "parentHash": prev_hash,
                    "previousHash": prev_hash,
                    "merkleRoot": merkle_root,
                    "stateRoot": state_root,
                    "extrinsicsRoot": merkle_root,
                    "timestamp": ts_iso,
                    "timestampUnix": ts,
                    "nonce": nonce,
                    "difficulty": self.difficulty,
                    "authorNode": author_node,
                    "slotNumber": new_height,
                    "finalized": True,
                    "consensus": "PoW-Sealed AURA-GRANDPA",
                    "intentHash": effective_intent,
                    "intentDigest": effective_intent,
                    "txHash": tx["txHash"],
                    "txCount": 1,
                    "transactions": [tx_public],
                    "query": query or f"Execution intent triggered via {tool_uri}",
                    "response": response or f"Block #{new_height} mined (nonce={nonce}) and committed to SQLite ledger.",
                    "mode": mode,
                    "toolUri": tool_uri,
                    "type": tx_type,
                    "status": "EVIDENCE_SEALED" if tx_type == "FORENSIC_INCIDENT" else "FINALIZED",
                    "events": events or [
                        {
                            "type": "pallet_proof_of_agency::IntentRegistered",
                            "tau_audit": effective_intent,
                            "txHash": tx["txHash"],
                        }
                    ],
                }

                conn.execute(
                    """
                    INSERT INTO blocks (
                        height, block_hash, previous_hash, merkle_root, state_root,
                        timestamp, timestamp_iso, nonce, difficulty, validator, tx_count, block_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        new_height,
                        block_hash,
                        prev_hash,
                        merkle_root,
                        state_root,
                        ts,
                        ts_iso,
                        nonce,
                        self.difficulty,
                        author_node,
                        1,
                        json.dumps(block_obj),
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO transactions (
                        tx_hash, block_height, tx_type, sender, recipient, payload_json, signature, timestamp
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        tx["txHash"],
                        new_height,
                        tx["txType"],
                        tx["sender"],
                        tx["recipient"],
                        tx["payloadJson"],
                        tx["signature"],
                        tx["timestamp"],
                    ),
                )
                conn.commit()
                return {
                    "blockHeight": new_height,
                    "blockHash": block_hash,
                    "previousHash": prev_hash,
                    "txHash": tx["txHash"],
                    "merkleRoot": merkle_root,
                    "stateRoot": state_root,
                    "nonce": nonce,
                    "difficulty": self.difficulty,
                    "blockHeader": block_obj,
                }
            finally:
                conn.close()

    def get_blocks(self, limit: Optional[int] = None, ascending: bool = False) -> List[Dict[str, Any]]:
        order = "ASC" if ascending else "DESC"
        sql = f"SELECT block_json FROM blocks ORDER BY height {order}"
        params: Tuple[Any, ...] = ()
        if limit is not None:
            sql += " LIMIT ?"
            params = (max(1, int(limit)),)
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(sql, params).fetchall()
                return [json.loads(r["block_json"]) for r in rows]
            finally:
                conn.close()

    def get_block_by_height(self, height: int) -> Optional[Dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute("SELECT block_json FROM blocks WHERE height = ?", (height,)).fetchone()
                return json.loads(row["block_json"]) if row else None
            finally:
                conn.close()

    def get_latest_block(self) -> Dict[str, Any]:
        blocks = self.get_blocks(limit=1, ascending=False)
        if blocks:
            return blocks[0]
        self._ensure_genesis()
        return self.get_blocks(limit=1, ascending=False)[0]

    def get_state(self) -> Dict[str, Any]:
        latest = self.get_latest_block()
        with self._lock:
            conn = self._connect()
            try:
                total_blocks = conn.execute("SELECT COUNT(*) FROM blocks").fetchone()[0]
                total_txs = conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
                total_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
                total_incidents = conn.execute("SELECT COUNT(*) FROM forensic_incidents").fetchone()[0]
                return {
                    "current_block": latest["height"],
                    "total_blocks": total_blocks,
                    "total_transactions": total_txs,
                    "total_users": total_users,
                    "total_forensic_incidents": total_incidents,
                    "state_root": latest["stateRoot"],
                    "merkle_root": latest["merkleRoot"],
                    "latest_hash": latest["hash"],
                    "difficulty": self.difficulty,
                    "consensus": "PoW-Sealed AURA-GRANDPA",
                    "db_path": self.db_path,
                    "persistent": True,
                }
            finally:
                conn.close()

    def get_mpt_leaves(self) -> List[Dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT leaf_key, nibble_path, val, block_height, created_at FROM mpt_leaves ORDER BY id ASC"
                ).fetchall()
                return [
                    {
                        "key": r["leaf_key"],
                        "nibblePath": r["nibble_path"],
                        "val": r["val"],
                        "blockHeight": r["block_height"],
                        "createdAt": r["created_at"],
                    }
                    for r in rows
                ]
            finally:
                conn.close()

    def get_merkle_proof(self, tx_hash: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                tx_row = conn.execute(
                    "SELECT block_height, tx_hash FROM transactions WHERE tx_hash = ?", (tx_hash,)
                ).fetchone()
                if not tx_row:
                    return None
                height = tx_row["block_height"]
                block_row = conn.execute(
                    "SELECT block_hash, merkle_root FROM blocks WHERE height = ?", (height,)
                ).fetchone()
                tx_rows = conn.execute(
                    "SELECT tx_hash FROM transactions WHERE block_height = ? ORDER BY rowid ASC", (height,)
                ).fetchall()
                tx_hashes = [r["tx_hash"] for r in tx_rows]
                proof = compute_merkle_proof(tx_hashes, tx_hash)
                return {
                    "txHash": tx_hash,
                    "blockHeight": height,
                    "blockHash": block_row["block_hash"],
                    "merkleRoot": block_row["merkle_root"],
                    "proof": proof,
                    "verified": proof is not None,
                }
            finally:
                conn.close()

    def verify_chain(self) -> Dict[str, Any]:
        """Performs full cryptographic verification of every block, link, Merkle root, and PoW nonce."""
        errors: List[Dict[str, Any]] = []
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    """
                    SELECT height, block_hash, previous_hash, merkle_root, state_root,
                           timestamp, nonce, difficulty, validator
                    FROM blocks ORDER BY height ASC
                    """
                ).fetchall()
                prev_hash = "0x" + ("0" * 64)
                for row in rows:
                    h = row["height"]
                    if row["previous_hash"] != prev_hash:
                        errors.append({
                            "height": h,
                            "error": "BROKEN_PREVIOUS_HASH_LINK",
                            "expected": prev_hash,
                            "actual": row["previous_hash"],
                        })

                    tx_rows = conn.execute(
                        "SELECT tx_hash FROM transactions WHERE block_height = ? ORDER BY rowid ASC", (h,)
                    ).fetchall()
                    tx_hashes = [t["tx_hash"] for t in tx_rows]
                    expected_merkle = compute_merkle_root(tx_hashes)
                    if row["merkle_root"] != expected_merkle:
                        errors.append({
                            "height": h,
                            "error": "MERKLE_ROOT_MISMATCH",
                            "expected": expected_merkle,
                            "actual": row["merkle_root"],
                        })

                    recomputed = self._compute_header_hash(
                        h,
                        row["previous_hash"],
                        row["merkle_root"],
                        row["state_root"],
                        row["timestamp"],
                        row["nonce"],
                        row["difficulty"],
                        row["validator"],
                    )
                    if row["block_hash"] != recomputed:
                        errors.append({
                            "height": h,
                            "error": "BLOCK_HASH_TAMPERED",
                            "expected": recomputed,
                            "actual": row["block_hash"],
                        })

                    target_prefix = "0x" + ("0" * row["difficulty"])
                    if not row["block_hash"].startswith(target_prefix):
                        errors.append({
                            "height": h,
                            "error": "POW_DIFFICULTY_NOT_MET",
                            "requiredPrefix": target_prefix,
                            "actual": row["block_hash"][:8],
                        })

                    prev_hash = row["block_hash"]

                return {
                    "valid": len(errors) == 0,
                    "totalBlocks": len(rows),
                    "genesisHash": rows[0]["block_hash"] if rows else None,
                    "tipHash": rows[-1]["block_hash"] if rows else None,
                    "stateRoot": rows[-1]["state_root"] if rows else None,
                    "errors": errors,
                    "verifiedAt": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()),
                }
            finally:
                conn.close()

    # ------------------------------------------------------------------
    # Persistent Forensic Vault Methods
    # ------------------------------------------------------------------
    def record_forensic_incident(self, incident: Dict[str, Any]) -> Dict[str, Any]:
        incident_id = incident.get("receipt_id") or incident.get("id") or f"INCIDENT-{int(time.time() * 1000)}"
        attacker_ip = incident.get("attacker_ip") or incident.get("attackerIp") or "127.0.0.1"
        fingerprint_tcp = incident.get("fingerprint_tcp") or incident.get("fingerprintTcp") or "0x000000000000"
        canary_id = incident.get("canary_id") or incident.get("canaryId") or "CYPHER-CANARY-AUTH"
        t_capture = incident.get("t_capture") or incident.get("tCapture") or time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        incident_hash = incident.get("incident_hash") or incident.get("incidentHash") or ("0x" + sha256_hex(f"FORENSIC:{incident_id}:{attacker_ip}:{canary_id}:{t_capture}"))
        reason = incident.get("reason") or "Unmatched Keyfile Signature - Diverted to Honey Data Decoy Grid"
        target_user = incident.get("target_user") or incident.get("targetUser") or "unauthorized_operator"
        severity = incident.get("severity") or "CRITICAL"
        status = incident.get("status") or "ATTRIBUTED_AND_SEALED"

        block_res = self.mine_and_append_block(
            tx_type="FORENSIC_INCIDENT",
            sender="cypher-shield://honey-grid",
            recipient="zenith-mesh://forensic-vault",
            payload={
                "incident_id": incident_id,
                "attacker_ip": attacker_ip,
                "fingerprint_tcp": fingerprint_tcp,
                "canary_id": canary_id,
                "incident_hash": incident_hash,
                "target_user": target_user,
                "reason": reason,
                "severity": severity,
            },
            mpt_key=f"ForensicIncident::{incident_id}",
            mpt_nibble="0xfe",
            query=f"Forensic Canary Breach Alert: IP {attacker_ip}",
            response=f"Immutable forensic incident sealed in Block. Canary ID: {canary_id}",
            mode="forensic",
            tool_uri="cap://cypher-shield/honey-grid/canary",
            author_node="5GrwvaEF5zXb26Fz9rcQpDWS57CtERHpNehXCPcNoHGKutQY (Forensic Vault)",
            events=[{"type": "pallet_forensic_vault::IncidentAnchored", "incident": {
                "receipt_id": incident_id,
                "canary_id": canary_id,
                "attacker_ip": attacker_ip,
                "fingerprint_tcp": fingerprint_tcp,
                "incident_hash": incident_hash,
                "target_user": target_user,
                "reason": reason,
            }}],
            intent_hash=incident_hash,
        )

        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO forensic_incidents (
                        id, attacker_ip, fingerprint_tcp, canary_id, t_capture,
                        incident_hash, block_height, reason, target_user, severity, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        incident_id,
                        attacker_ip,
                        fingerprint_tcp,
                        canary_id,
                        t_capture,
                        incident_hash,
                        block_res["blockHeight"],
                        reason,
                        target_user,
                        severity,
                        status,
                    ),
                )
                conn.commit()
            finally:
                conn.close()

        return {
            **block_res,
            "incidentHash": incident_hash,
            "incidentId": incident_id,
        }

    def list_forensic_incidents(self, limit: int = 100) -> List[Dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT * FROM forensic_incidents ORDER BY block_height DESC, rowid DESC LIMIT ?",
                    (max(1, limit),),
                ).fetchall()
                return [
                    {
                        "id": r["id"],
                        "attackerIp": r["attacker_ip"],
                        "fingerprintTcp": r["fingerprint_tcp"],
                        "canaryId": r["canary_id"],
                        "tCapture": r["t_capture"],
                        "incidentHash": r["incident_hash"],
                        "blockIndex": r["block_height"],
                        "reason": r["reason"],
                        "targetUser": r["target_user"],
                        "severity": r["severity"],
                        "status": r["status"],
                    }
                    for r in rows
                ]
            finally:
                conn.close()

    # ------------------------------------------------------------------
    # Persistent Auth & Profile Database (Replaces broken Supabase)
    # ------------------------------------------------------------------
    def upsert_user_profile(
        self,
        email: str,
        user_id: Optional[str] = None,
        password: Optional[str] = None,
        encrypted_passphrase: Optional[str] = None,
        passphrase_iv: Optional[str] = None,
        passphrase_salt: Optional[str] = None,
        keycode: Optional[str] = None,
        keyfile_minted: Optional[bool] = None,
    ) -> Dict[str, Any]:
        norm_email = email.strip().lower()
        now_iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        with self._lock:
            conn = self._connect()
            try:
                existing = conn.execute("SELECT * FROM users WHERE email = ?", (norm_email,)).fetchone()
                if existing:
                    uid = user_id or existing["id"]
                    pw_hash, pw_salt = (
                        hash_password(password) if password else (existing["password_hash"], existing["password_salt"])
                    )
                    conn.execute(
                        """
                        UPDATE users SET
                            id = ?,
                            password_hash = ?,
                            password_salt = ?,
                            encrypted_passphrase = COALESCE(?, encrypted_passphrase),
                            passphrase_iv = COALESCE(?, passphrase_iv),
                            passphrase_salt = COALESCE(?, passphrase_salt),
                            keycode = COALESCE(?, keycode),
                            keyfile_minted = COALESCE(?, keyfile_minted),
                            updated_at = ?
                        WHERE email = ?
                        """,
                        (
                            uid,
                            pw_hash,
                            pw_salt,
                            encrypted_passphrase,
                            passphrase_iv,
                            passphrase_salt,
                            keycode,
                            int(keyfile_minted) if keyfile_minted is not None else None,
                            now_iso,
                            norm_email,
                        ),
                    )
                else:
                    uid = user_id or ("usr_" + secrets.token_hex(6))
                    pw_hash, pw_salt = hash_password(password or secrets.token_hex(12))
                    conn.execute(
                        """
                        INSERT INTO users (
                            id, email, password_hash, password_salt,
                            encrypted_passphrase, passphrase_iv, passphrase_salt,
                            keycode, keyfile_minted, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            uid,
                            norm_email,
                            pw_hash,
                            pw_salt,
                            encrypted_passphrase,
                            passphrase_iv,
                            passphrase_salt,
                            keycode,
                            1 if keyfile_minted else 0,
                            now_iso,
                            now_iso,
                        ),
                    )
                conn.commit()
                row = conn.execute("SELECT * FROM users WHERE email = ?", (norm_email,)).fetchone()
                return self._public_user(row)
            finally:
                conn.close()

    def _public_user(self, row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "email": row["email"],
            "encrypted_passphrase": row["encrypted_passphrase"],
            "passphrase_iv": row["passphrase_iv"],
            "passphrase_salt": row["passphrase_salt"],
            "keycode": row["keycode"],
            "keyfile_minted": bool(row["keyfile_minted"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        norm_email = email.strip().lower()
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute("SELECT * FROM users WHERE email = ?", (norm_email,)).fetchone()
                return self._public_user(row) if row else None
            finally:
                conn.close()

    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
                return self._public_user(row) if row else None
            finally:
                conn.close()

    def authenticate_user(self, email: str, password: str) -> Optional[Dict[str, Any]]:
        norm_email = email.strip().lower()
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute("SELECT * FROM users WHERE email = ?", (norm_email,)).fetchone()
                if not row:
                    return None
                if verify_password(password, row["password_hash"], row["password_salt"]):
                    return self._public_user(row)
                return None
            finally:
                conn.close()

    def create_password_reset_token(self, email: str, ttl_seconds: int = 1800) -> Dict[str, Any]:
        norm_email = email.strip().lower()
        token = f"REC_{secrets.token_hex(4).upper()}_{int(time.time())}"
        now = int(time.time())
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    "INSERT INTO password_resets (token, email, issued_at, expires_at, used) VALUES (?, ?, ?, ?, 0)",
                    (token, norm_email, now, now + ttl_seconds),
                )
                conn.commit()
            finally:
                conn.close()
        return {"token": token, "email": norm_email, "expiresAt": now + ttl_seconds}

    def consume_password_reset_token(self, token: str, email: str, new_password: str) -> Dict[str, Any]:
        norm_email = email.strip().lower()
        now = int(time.time())
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT * FROM password_resets WHERE token = ? AND email = ?",
                    (token, norm_email),
                ).fetchone()
                if not row:
                    return {"ok": False, "error": "Invalid recovery token."}
                if row["used"]:
                    return {"ok": False, "error": "Recovery token has already been used."}
                if row["expires_at"] < now:
                    return {"ok": False, "error": "Recovery token has expired."}
                conn.execute("UPDATE password_resets SET used = 1 WHERE token = ?", (token,))
                conn.commit()
            finally:
                conn.close()

        user = self.upsert_user_profile(email=norm_email, password=new_password)
        self.mine_and_append_block(
            tx_type="PASSWORD_RESET",
            sender=f"user://{norm_email}",
            recipient="auth://aegis-local-db",
            payload={"email": norm_email, "token_hash": sha256_hex(token)},
            query=f"Password reset confirmed for {norm_email}",
            response="Credentials updated in SQLite DB and anchored on blockchain.",
            mode="auth_reset",
            tool_uri="cap://lumina-auth/password-reset",
        )
        return {"ok": True, "user": user}


# Global singleton instance
real_blockchain = RealBlockchainLedger()
