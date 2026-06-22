"""
IPFS Knowledge — Publicación del checkpoint global en IPFS.

Permite que el checkpoint global de Are sea accesible a través de IPFS,
haciendo que el conocimiento de la comunidad esté disponible de forma
distribuida y descentralizada.

Cualquier nodo Are en el mundo puede obtener el checkpoint global
por su Content ID (CID) sin necesidad de un servidor central.

Flujo:
1. sync_user_vocab_to_global() → guarda checkpoint global en disco
2. publish_global_checkpoint() → sube a IPFS → devuelve CID
3. Cualquier nodo: fetch_global_checkpoint(cid) → descarga y carga el modelo

Usa requests HTTP directamente contra la API REST de IPFS (en vez de
ipfshttpclient, que tiene problemas de compatibilidad con versiones recientes
del daemon).
"""

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Optional

# ── Paths (definidos localmente para evitar circular import) ──
IPFS_DIR = Path(__file__).parent / "data" / "ipfs"
CID_FILE = IPFS_DIR / "latest_cid.json"

# Create IPFS data directory at module load (best-effort, graceful if fails)
try:
    IPFS_DIR.mkdir(parents=True, exist_ok=True)
except Exception:
    pass

# Ruta al checkpoint global (duplicada de global_knowledge para evitar circular imports)
GLOBAL_CHECKPOINT_PATH = Path(__file__).parent / "data" / "global" / "global_checkpoint.pt"

# IPFS HTTP API endpoint (configurable via $IPFS_API_URL env var)
# Default: local IPFS daemon on port 5001
# Examples:
#   export IPFS_API_URL="http://192.168.1.42:5001/api/v0"  # remote node
#   export IPFS_API_URL="https://ipfs.example.com/api/v0"  # custom gateway
IPFS_API_URL = os.environ.get("IPFS_API_URL", "http://127.0.0.1:5001/api/v0")


def _ipfs_health() -> bool:
    """Quick check if IPFS daemon is available via /api/v0/id."""
    try:
        import requests as req
        resp = req.post(f"{IPFS_API_URL}/id", timeout=5)
        return resp.status_code == 200
    except Exception:
        return False


def _save_cid_info(cid: str, checkpoint_hash: str):
    """
    Save the latest CID and metadata to a local JSON file.
    
    This allows the API to report the current CID even when
    IPFS daemon restarts.
    """
    info = {
        "cid": cid,
        "checkpoint_sha256": checkpoint_hash,
        "published_at": time.time(),
        "file": str(GLOBAL_CHECKPOINT_PATH),
    }
    with open(CID_FILE, "w") as f:
        json.dump(info, f, indent=2)


def get_latest_cid_info() -> dict:
    """
    Get the latest published CID and metadata.
    
    Returns:
        dict with cid, checkpoint_sha256, published_at, file
        or empty dict if never published.
    """
    if CID_FILE.exists():
        try:
            with open(CID_FILE, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def _compute_sha256(filepath: Path) -> str:
    """Compute SHA-256 hash of a file."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def publish_global_checkpoint() -> Optional[str]:
    """
    Publish the global checkpoint to IPFS.
    
    Steps:
    1. Check if checkpoint file exists
    2. Compute SHA-256 for integrity verification
    3. Upload to IPFS via HTTP API (/api/v0/add)
    4. Pin the CID to ensure persistence
    5. Save CID locally for API reporting
    
    Returns:
        CID string if successful, None if IPFS unavailable or error
    """
    if not GLOBAL_CHECKPOINT_PATH.exists():
        return None

    if not _ipfs_health():
        return None  # IPFS not available — graceful degradation

    try:
        import requests as req

        # Compute integrity hash
        sha256 = _compute_sha256(GLOBAL_CHECKPOINT_PATH)

        # Upload to IPFS via /api/v0/add (multipart form)
        with open(GLOBAL_CHECKPOINT_PATH, "rb") as f:
            files = {"file": (GLOBAL_CHECKPOINT_PATH.name, f)}
            resp = req.post(f"{IPFS_API_URL}/add", files=files, timeout=60)

        if resp.status_code != 200:
            print(f"⚠️  IPFS add error: {resp.status_code}")
            return None

        result = resp.json()
        cid = result.get("Hash") or result.get("hash")

        if cid:
            # Pin to ensure persistence (graceful if fails)
            try:
                req.post(f"{IPFS_API_URL}/pin/add?arg={cid}", timeout=30)
            except Exception:
                pass
            _save_cid_info(cid, sha256)

        return cid

    except Exception as e:
        print(f"⚠️  Error publicando a IPFS: {e}")
        return None


def fetch_global_checkpoint(cid: str, output_path: Optional[Path] = None) -> Optional[Path]:
    """
    Download a checkpoint from IPFS by CID.
    
    This is how other Are nodes would obtain the global checkpoint
    without a central server.
    
    Args:
        cid: IPFS Content ID to fetch
        output_path: where to save (default: data/ipfs/checkpoint_{cid[:8]}.pt)
    
    Returns:
        Path to downloaded file, or None on failure
    """
    if output_path is None:
        short_cid = cid[:8] if len(cid) >= 8 else cid
        output_path = IPFS_DIR / f"checkpoint_{short_cid}.pt"

    if not _ipfs_health():
        return None

    try:
        import requests as req

        # Download via /api/v0/cat (raw bytes)
        resp = req.post(f"{IPFS_API_URL}/cat?arg={cid}", timeout=60)

        if resp.status_code != 200:
            print(f"⚠️  IPFS cat error: {resp.status_code}")
            return None

        with open(output_path, "wb") as f:
            f.write(resp.content)

        print(f"📥 Checkpoint descargado de IPFS: {cid} → {output_path.name}")
        return output_path

    except Exception as e:
        print(f"⚠️  Error descargando de IPFS: {e}")
        return None
