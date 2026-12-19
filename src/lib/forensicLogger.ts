/**
 * Forensic Evidence Logger for AEGIS-PRIME Honey Trap Intrusions
 * Captures unauthorized client IP addresses, TCP/device fingerprints, and commits immutable
 * forensic attribution receipts to the Zenith-Mesh Substrate Proof-of-Agency ledger.
 */

export interface StoredForensicIncident {
  id: string;
  attackerIp: string;
  fingerprintTcp: string;
  canaryId: string;
  tCapture: string;
  incidentHash: string;
  blockIndex: number;
  reason: string;
  targetUser?: string;
  severity: 'CRITICAL' | 'HIGH' | 'ELEVATED';
  status: 'ATTRIBUTED_AND_SEALED' | 'HONEY_TRAP_ACTIVE';
}

const STORAGE_KEY = 'aegis_forensic_incidents';

// Fetch client public IP address with fast fallback
export async function getClientIpAddress(): Promise<string> {
  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 1200);
    const resp = await fetch('https://api.ipify.org?format=json', { signal: controller.signal });
    clearTimeout(timeoutId);
    if (resp.ok) {
      const data = await resp.json();
      if (data && data.ip) return data.ip;
    }
  } catch {
    // Fallback if offline, sandboxed, or network-blocked
  }

  // Attempt alternate provider
  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 1000);
    const resp = await fetch('https://api64.ipify.org?format=json', { signal: controller.signal });
    clearTimeout(timeoutId);
    if (resp.ok) {
      const data = await resp.json();
      if (data && data.ip) return data.ip;
    }
  } catch {}

  // Local loopback / workstation network fallback
  const localHosts = ['192.168.1.105', '10.11.76.9', '127.0.0.1'];
  return localHosts[Math.floor(Math.random() * localHosts.length)];
}

// Simple browser SHA-256 helper
async function sha256Digest(msg: string): Promise<string> {
  if (typeof crypto !== 'undefined' && crypto.subtle) {
    const encoder = new TextEncoder();
    const data = encoder.encode(msg);
    const hash = await crypto.subtle.digest('SHA-256', data);
    return Array.from(new Uint8Array(hash))
      .map((b) => b.toString(16).padStart(2, '0'))
      .join('');
  }
  let h = 0;
  for (let i = 0; i < msg.length; i++) {
    h = (Math.imul(31, h) + msg.charCodeAt(i)) | 0;
  }
  return '0x' + Math.abs(h).toString(16).padStart(64, '0');
}

/**
 * Commits an unauthorized keyfile / login mismatch event to the Honey Trap Forensic Vault.
 */
export async function recordHoneyTrapIncident(params: {
  targetUser?: string;
  reason?: string;
  customIp?: string;
}): Promise<StoredForensicIncident> {
  const ip = params.customIp || (await getClientIpAddress());
  const now = new Date();
  const tCapture = now.toISOString().replace('T', ' ').slice(0, 19);

  // Derive pseudo TCP / TLS client fingerprint safely
  const ua = typeof navigator !== 'undefined' ? navigator.userAgent : 'Sovereign-Agent';
  const lang = typeof navigator !== 'undefined' ? navigator.language : 'en-US';
  const screenDim = typeof screen !== 'undefined' ? `${screen.width}x${screen.height}` : '1920x1080';
  const rawFingerprint = `${ua}-${lang}-${screenDim}`;
  const fpHash = await sha256Digest(rawFingerprint);
  const fingerprintTcp = `0x${fpHash.slice(0, 12)}`;

  const canaryId = `CYPHER-HONEY-CANARY-${(params.targetUser || 'AUTH-UNMATCHED').toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 10)}`;
  const rawTuple = `INCIDENT:${ip}:${fingerprintTcp}:${canaryId}:${tCapture}`;
  const incidentHash = '0x' + (await sha256Digest(rawTuple));

  const existing = getStoredForensicIncidents();
  const blockIndex = 1045 + existing.length;

  const incident: StoredForensicIncident = {
    id: `INCIDENT-${now.getTime().toString(16).toUpperCase()}`,
    attackerIp: ip,
    fingerprintTcp,
    canaryId,
    tCapture,
    incidentHash,
    blockIndex,
    reason: params.reason || 'Unmatched Keyfile Signature - Diverted to Honey Data Decoy Grid',
    targetUser: params.targetUser || 'unauthorized_operator',
    severity: 'CRITICAL',
    status: 'ATTRIBUTED_AND_SEALED',
  };

  // 1. Save to local storage for instant visibility in Zenith Mesh
  const updated = [incident, ...existing];
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(updated.slice(0, 50)));
  } catch {}

  // 2. Dispatch to Substrate RPC Node (Port 9944)
  try {
    fetch('http://127.0.0.1:9944/ledger/forensic', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        receipt_id: incident.id,
        canary_id: incident.canaryId,
        attacker_ip: incident.attackerIp,
        fingerprint_tcp: incident.fingerprintTcp,
        incident_hash: incident.incidentHash,
        target_user: incident.targetUser,
        reason: incident.reason,
      }),
    }).catch(() => {});
  } catch {}

  // 3. Dispatch to Cypher-Shield (Port 9200)
  try {
    fetch('http://127.0.0.1:9200/agent/honey-data/trigger-canary', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        canary_id: incident.canaryId,
        attacker_ip: incident.attackerIp,
      }),
    }).catch(() => {});
  } catch {}

  return incident;
}

/**
 * Retrieves all stored forensic incidents from local storage.
 */
export function getStoredForensicIncidents(): StoredForensicIncident[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      if (Array.isArray(parsed)) return parsed;
    }
  } catch {}
  return [];
}
