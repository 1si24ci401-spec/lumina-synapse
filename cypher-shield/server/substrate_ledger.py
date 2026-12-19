import hashlib
import json
import os
import time
import urllib.request

import database

ZENITH_URL = os.environ.get("ZENITH_MESH_URL", "http://127.0.0.1:9944")


class ZenithMeshSubstrateLedger:
    """
    Persistent Substrate Blockchain Bridge for Cypher-Shield (Layer 3).
    Stores blocks locally in SQLite AND forwards every commitment to the
    real PoW-sealed Zenith-Mesh blockchain node on port 9944.
    """

    def __init__(self):
        database.init_db()
        self.chain = []
        self._load_or_init()

    def _load_or_init(self):
        rows = database.get_local_blocks()
        if rows:
            for r in rows:
                try:
                    payload = json.loads(r["payload_json"])
                except Exception:
                    payload = {}
                self.chain.append({
                    "index": r["id"],
                    "block_hash": f"0x{r['block_hash'][:32]}...",
                    "full_hash": r["block_hash"],
                    "previous_hash": r["previous_hash"],
                    "merkle_root": f"0x{r['merkle_root'][:32]}...",
                    "timestamp": r["timestamp"],
                    "event_type": r["event_type"],
                    "intent_digest_tau_audit": f"tau_audit_{hashlib.sha256(r['block_hash'].encode()).hexdigest()[:16]}",
                    "payload": payload,
                })
        else:
            self._create_block(
                previous_hash="0" * 64,
                merkle_root="0" * 64,
                event_type="GENESIS",
                payload={"mesh": "Zenith-Mesh-Node-1"},
                forward=False,
            )

    def _hash_data(self, data: str) -> str:
        return hashlib.sha256(data.encode("utf-8")).hexdigest()

    def _forward_to_zenith(self, endpoint: str, data: dict):
        try:
            req = urllib.request.Request(
                f"{ZENITH_URL}{endpoint}",
                data=json.dumps(data).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=2.0) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception:
            return None

    def _create_block(self, previous_hash: str, merkle_root: str, event_type: str, payload: dict, forward: bool = True) -> dict:
        index = len(self.chain) + 1
        ts_num = time.time()
        ts_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts_num))
        payload_json = json.dumps(payload, sort_keys=True)
        block_content = f"{index}:{ts_num}:{previous_hash}:{merkle_root}:{event_type}:{payload_json}"
        block_hash = hashlib.sha256(block_content.encode("utf-8")).hexdigest()

        database.save_local_block(block_hash, previous_hash, merkle_root, event_type, payload_json, ts_str)

        block = {
            "index": index,
            "block_hash": f"0x{block_hash[:32]}...",
            "full_hash": block_hash,
            "previous_hash": previous_hash,
            "merkle_root": f"0x{merkle_root[:32]}...",
            "timestamp": ts_str,
            "event_type": event_type,
            "intent_digest_tau_audit": f"tau_audit_{hashlib.sha256(block_hash.encode()).hexdigest()[:16]}",
            "payload": payload,
        }
        self.chain.append(block)

        if forward:
            if event_type == "FORENSIC_ATTRIBUTION_PROOF":
                self._forward_to_zenith("/ledger/forensic", {
                    "receipt_id": payload.get("receipt_id"),
                    "canary_id": payload.get("canary_id"),
                    "attacker_ip": payload.get("egress_ip", "127.0.0.1"),
                    "reason": "Cypher-Shield Canary Breach",
                })
            else:
                self._forward_to_zenith("/ledger/commit", {
                    "intent_hash": "0x" + block_hash,
                    "agent_uuid": "cypher-shield-l3",
                    "query": f"Cypher-Shield {event_type}",
                    "response": payload_json,
                    "mode": "pqc_ratchet",
                    "tool_uri": "cap://cypher-shield/lattice/ratchet",
                })
        return block

    def commit_ratchet_event(self, old_k: int, new_k: int, q_cost: float, memory_zeroed: bool) -> dict:
        prev_hash = self.chain[-1]["full_hash"] if self.chain else "0" * 64
        payload = {
            "action": "DYNAMIC_LATTICE_RATCHET",
            "previous_matrix_dimension_k": old_k,
            "escalated_matrix_dimension_k": new_k,
            "q_cost_physical_qubits": q_cost,
            "memory_zeroed": memory_zeroed,
            "status": "RATCHETED_AND_SEALED",
        }
        merkle_root = self._hash_data(json.dumps(payload, sort_keys=True))
        return self._create_block(prev_hash, merkle_root, "KEY_ROTATION_RATCHET", payload)

    def commit_forensic_receipt(self, receipt: dict) -> dict:
        prev_hash = self.chain[-1]["full_hash"] if self.chain else "0" * 64
        payload = {
            "action": "FORENSIC_CANARY_ATTRIBUTION",
            "receipt_id": receipt.get("receipt_id"),
            "canary_id": receipt.get("canary_id"),
            "egress_ip": receipt.get("egress_ip"),
            "asn": receipt.get("asn"),
            "legal_attribution": "SEALED_ON_CHAIN",
        }
        merkle_root = self._hash_data(json.dumps(payload, sort_keys=True))
        return self._create_block(prev_hash, merkle_root, "FORENSIC_ATTRIBUTION_PROOF", payload)

    def get_chain(self) -> list:
        return self.chain[::-1]


substrate_ledger = ZenithMeshSubstrateLedger()
