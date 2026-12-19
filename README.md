# AEGIS-PRIME-MAJOR

> **Autonomous Enterprise Guarded Invariant Sovereign Microkernel & Quantum-Resistant Blockchain Mesh**

AEGIS-PRIME is a unified, defense-grade multi-agent operating system and cryptographic mesh integrating Post-Quantum Cryptography (NIST ML-KEM-768), Formal Invariant Verification (Z3 SMT Solver), Capability-Based Sandboxing (WASI/Wasmtime), and a Substrate Proof-of-Agency (PoA) Blockchain.

---

## 🏛️ System Architecture

```
                                  +---------------------------------------+
                                  |         SYNAPSE-OS WORKSPACE          |
                                  |  - Sovereign Agentic UI (React+Vite)  |
                                  |  - Model Mixer & Multi-Agent Fusion   |
                                  |  - Neo4j Knowledge Graph & Mesh       |
                                  |  - Lumina-Auth & Exit Gate            |
                                  +-------------------+-------------------+
                                                      |
                                          (Stage 1 & 2 Dispatch)
                                                      |
                                                      v
                                  +-------------------+-------------------+
                                  |           IEEE 802.1Qbb               |
                                  |        DUAL-SHIELD DATA BUS           |
                                  +---------+-------------------+---------+
                                            |                   |
                     (Lattice Cryptography) |                   | (Proof-of-Agency Extrinsics)
                                            v                   v
                    +-----------------------+---+   +-----------+-----------------------+
                    |       CYPHER-SHIELD       |   |       ZENITH-MESH SUBSTRATE       |
                    |   (FastAPI / Port 9200)   |   |   (Substrate PoA / Port 9944)     |
                    | - NIST ML-KEM-768 Kyber   |   | - Merkle Patricia Trie (MPT) Root |
                    | - ChaCha20-Poly1305 Tunnel|   | - Invariant Proof Receipts        |
                    | - Honey Data Decoy Grid   |   | - Transparent Block Audit Vault   |
                    +---------------------------+   +-----------------------------------+
```

---

## 📦 Monorepo Structure

```
AEGIS-PRIME-MAJOR/
├── synapse-os-repo/          # Sovereign Multi-Agent OS & Frontend Dashboard (Port 5173)
│   ├── src/
│   │   ├── components/       # UI Components (Dock, Model Mixer, Neo4j Visualizer, Admin, etc.)
│   │   ├── lib/              # AEGIS 4-Stage Dispatcher & Knowledge Synthesizer
│   │   └── data/             # Models and Architectural Comparison Matrices
│   └── package.json
│
├── cypher-shield/            # Post-Quantum Cryptographic Defense Engine (Port 9200 & 5175)
│   ├── server/               # Python ML-KEM-768 & Honey Encryption Backend
│   ├── client/               # PQC Lattice Visualization Frontend
│   └── tests/                # Cryptographic Unit & Invariant Tests
│
├── zenith-mesh/              # Substrate Proof-of-Agency Blockchain Node (Port 9944 & 5176)
│   ├── server/               # Substrate PoA Node & Synapse Invariant Gateway
│   ├── client/               # Blockchain Block Explorer & User Data Inspector
│   └── node/                 # Rust / Python Substrate Micro-Runtime
│
├── ai-autonomous-agent/      # Autonomous Classical & Quantum Security Scanner (Port 8000 & 3000)
│   └── quantumshield-ai/     # Dual-Engine Security Scanner, Quantum Circuit Runner & UI
│       ├── backend/          # FastAPI Engine (Port 8000)
│       └── frontend/         # React + Vite Security Dashboard (Port 3000)
│
├── start_aegis_prime.ps1     # One-Click Unified Bootstrap Script (PowerShell)
├── start_aegis_prime.bat     # Windows Batch Runner
├── test_integration.py       # End-to-End AEGIS Bus Integration & Latency Prover
└── README.md
```

---

## 🚀 Quick Start

### 1. Launch All Microservices
Run the automated unified startup launcher:
```powershell
.\start_aegis_prime.ps1
```

### 2. Access the System
- **Synapse-OS Dashboard**: `http://localhost:5173`
- **Cypher-Shield PQC Engine**: `http://localhost:5175` (Backend API: `http://localhost:9200`)
- **Zenith-Mesh Substrate Explorer**: `http://localhost:5176` (RPC Node: `http://localhost:9944`)
- **Autonomous Agent Dashboard**: `http://localhost:3000` (Backend API: `http://localhost:8000`)

---

## 🛡️ Key Features

1. **Neo4j Neural Knowledge Graph & Motion Mesh**: Dedicated directed invariant proof graph linking Model A & Model B axioms through Z3 SMT solvers and WASI sandboxes.
2. **Post-Quantum Encapsulation**: NIST FIPS 203 ML-KEM-768 lattice encryption with quantum noise decoy honey grids.
3. **Substrate-Style Proof-of-Agency (PoA) Real Blockchain**: Custom locally hosted cryptographic blockchain backed by SQLite (WAL mode) with PoW sealing, binary Merkle trees, inclusion proofs, and full-chain tamper verification.
4. **Autonomous Dual Consensus Mixer**: Multi-domain reasoning combining local AirLLM edge processes and sovereign inference.
5. **Lumina-Auth Security**: Capability-token (`τcap`) based session locking with verified exit gates.

---

## ⛓️ Blockchain & Persistent Database Architecture

This project uses a **custom, locally hosted cryptographic blockchain** built in **Python (FastAPI + SQLite WAL)** — not an external public chain (such as Ethereum, Solana, or Polygon). Its API and data model are modeled after **Substrate** (JSON-RPC 2.0 `chain_getHeader` / `chain_getBlock`, Proof-of-Agency extrinsics, and Merkle-Patricia state roots).

### Technology Stack
| Component | Technology | Details |
| :--- | :--- | :--- |
| **Platform / Runtime** | Python 3.12 + FastAPI + Uvicorn | Local node running on **`http://127.0.0.1:9944`** |
| **Persistent Storage** | SQLite (WAL mode) | Stored in `zenith-mesh/server/aegis_ledger.db` (`blocks`, `transactions`, `mpt_leaves`, `forensic_incidents`, `users`, `password_resets`) |
| **Hashing & Chaining** | SHA-256 (`hashlib`) | Every block header hashes `height`, `previousHash`, `merkleRoot`, `stateRoot`, `timestamp`, `nonce`, `difficulty`, and `validator` |
| **Consensus / Sealing** | Proof-of-Work (`PoW-Sealed AURA-GRANDPA`) | Mines a real `nonce` until `block_hash` starts with `difficulty` leading hex zeros (default `2` → `0x00...`, configurable via `AEGIS_POW_DIFFICULTY`) |
| **Merkle Tree & Proofs** | Binary SHA-256 Merkle Tree | Computes each block's `merkleRoot` from its transactions and generates inclusion proofs (`GET /ledger/proof/{tx_hash}`) |
| **Transaction Signing** | HMAC-SHA256 | Signs every transaction payload inside a block (`signature`) |
| **Auth DB Hashing** | PBKDF2-HMAC-SHA256 | Salted 100,000-iteration password hashing with single-use expiring password-reset tokens anchored on-chain |
| **Integrity Verification** | Full-chain tamper audit | `GET /ledger/verify` recomputes every block hash, parent link, Merkle root, and PoW nonce from Genesis `#0` to tip |

### Implementation Locations
**Backend:**
- `zenith-mesh/server/blockchain.py` — Core `RealBlockchainLedger` engine (Genesis `#0`, PoW mining, binary Merkle trees & proofs, SQLite persistence, full-chain verification, forensic vault anchoring, and user auth DB).
- `zenith-mesh/server/substrate_server.py` — FastAPI node on port `9944` exposing Substrate-style JSON-RPC 2.0 and REST endpoints (`/ledger/state`, `/ledger/latest`, `/ledger/blocks`, `/ledger/commit`, `/ledger/forensic`, `/ledger/verify`, `/ledger/proof/{tx_hash}`, `/api/mesh/sync-findings`, `/api/auth/*`).
- `cypher-shield/server/substrate_ledger.py` & `cypher-shield/server/database.py` — Cypher-Shield local SQLite persistence (`cypher_shield.db`, WAL mode) and bridge forwarding key-ratchet and canary-breach events to port `9944`.
- `zenith-mesh/core/merkle_ledger.py` — In-memory Proof-of-Agency / Merkle helper used by the standalone `zenith-mesh/main.py` module and its test suite.

**Frontend:**
- `src/lib/localDb.ts` — TypeScript client for the persistent SQLite auth DB, forensic vault reads, and `/ledger/verify`.
- `src/components/AuditDrawer.tsx` — Live block height, state root, recent blocks/PoW nonces, and **PoW Chain Verified / Tamper Detected** badge.
- `src/components/ZenithMeshStudio.tsx` — Full ledger explorer and Forensic Vault UI syncing persisted blocks and incidents from port `9944`.
- `src/components/LoginPage.tsx` — Persists user profiles and password-reset events to SQLite and anchors reset records on-chain via `/ledger/commit`.

> **Note:** Because it runs as a single local node (`127.0.0.1:9944`) with SQLite storage, it provides real cryptographic immutability, PoW sealing, Merkle proofs, and tamper detection locally without gas fees, wallets, or an external network. Multi-node decentralization (e.g., Hyperledger Fabric, a live Substrate node, or Ethereum/Sepolia smart contracts) can be plugged in behind the same `:9944` API.

---

## 📜 License
MIT License. Developed as part of the Aegis Prime Sovereign Microkernel Major Project.
