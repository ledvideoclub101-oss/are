"""
IPFS Persistence — Almacenamiento descentralizado sobre IPFS.

Mantiene SQLite como caché local para consultas rápidas, pero
persiste todos los datos importantes en IPFS para que:
- Cualquier nodo Are pueda reconstruir su estado desde IPFS
- Los datos sean inmutables y verificables por contenido (CIDs)
- No haya dependencia de un solo servidor central

Arquitectura:
┌──────────────────────┐     ┌─────────────────┐
│   SQLite (caché)     │ ◄──►│   IPFS (origen)  │
│   Consultas rápidas  │     │   Persistencia   │
│   Búsquedas          │     │   Distribución   │
└──────────────────────┘     └─────────────────┘

Estrategia de sincronización:
- Escritura: SQLite primero, IPFS después (para no bloquear)
- Lectura: SQLite primero, IPFS como respaldo si falta
- Restauración: IPFS → SQLite (reconstrucción completa)
"""

import json
import os
import time
from pathlib import Path
from typing import Optional

from . import database as db
from .ipfs_knowledge import IPFS_API_URL, _ipfs_health, _compute_sha256

# ── Paths ──
CHECKPOINTS_DIR = Path(__file__).parent / "data" / "checkpoints"
USER_DATA_DIR = Path(__file__).parent / "data" / "ipfs" / "users"
USER_DATA_DIR.mkdir(parents=True, exist_ok=True)


def publish_user_checkpoint(user_id: str, checkpoint_path: str) -> Optional[str]:
    """
    Publish a user's personal checkpoint to IPFS.

    This allows users to restore their Are from any node,
    not just the one where they originally trained it.

    Args:
        user_id: The user's UUID
        checkpoint_path: Path to the .pt checkpoint file

    Returns:
        CID string if successful, None otherwise
    """
    if not _ipfs_health():
        return None

    ckpt_path = Path(checkpoint_path)
    if not ckpt_path.exists():
        return None

    try:
        import requests as req

        # Compute integrity hash
        sha256 = _compute_sha256(ckpt_path)
        file_size = ckpt_path.stat().st_size

        # Upload to IPFS
        with open(ckpt_path, "rb") as f:
            files = {"file": (f"user_{user_id[:8]}.pt", f)}
            resp = req.post(f"{IPFS_API_URL}/add", files=files, timeout=60)

        if resp.status_code != 200:
            return None

        result = resp.json()
        cid = result.get("Hash") or result.get("hash")
        if not cid:
            return None

        # Pin it
        try:
            req.post(f"{IPFS_API_URL}/pin/add?arg={cid}", timeout=15)
        except Exception:
            pass

        # Record in local DB
        db.save_ipfs_pin(
            cid=cid,
            pin_type="user_checkpoint",
            reference=user_id,
            size_bytes=file_size,
            metadata={"sha256": sha256, "user_id": user_id},
        )

        print(f"  📦 Checkpoint de usuario {user_id[:8]} publicado en IPFS: {cid[:12]}...")
        return cid

    except Exception as e:
        print(f"⚠️  Error publicando checkpoint de usuario en IPFS: {e}")
        return None


def publish_conversation_to_ipfs(conversation_id: str, user_id: str) -> Optional[str]:
    """
    Publish a conversation (all messages) to IPFS.

    The conversation is stored as a JSON document on IPFS,
    making it accessible from any node.

    Args:
        conversation_id: The conversation UUID
        user_id: The user's UUID

    Returns:
        CID string if successful, None otherwise
    """
    if not _ipfs_health():
        return None

    try:
        import requests as req

        # Get conversation data from SQLite
        conversation = db.get_conversation(conversation_id)
        if not conversation:
            return None

        messages = db.get_conversation_messages(conversation_id)

        # Build JSON document
        doc = {
            "type": "are_conversation",
            "version": "0.3.0",
            "conversation": {
                "id": conversation["id"],
                "user_id": conversation["user_id"],
                "title": conversation["title"],
                "created_at": conversation["created_at"],
                "updated_at": conversation["updated_at"],
            },
            "messages": [
                {
                    "id": m["id"],
                    "role": m["role"],
                    "content": m["content"],
                    "created_at": m["created_at"],
                    "training_loss": m.get("training_loss"),
                    "training_accuracy": m.get("training_accuracy"),
                }
                for m in messages
            ],
            "message_count": len(messages),
            "published_at": time.time(),
        }

        # Upload to IPFS
        resp = req.post(
            f"{IPFS_API_URL}/add",
            files={"file": (f"conv_{conversation_id[:8]}.json", json.dumps(doc).encode())},
            timeout=30,
        )

        if resp.status_code != 200:
            return None

        result = resp.json()
        cid = result.get("Hash") or result.get("hash")
        if not cid:
            return None

        # Pin it
        try:
            req.post(f"{IPFS_API_URL}/pin/add?arg={cid}", timeout=15)
        except Exception:
            pass

        db.save_ipfs_pin(
            cid=cid,
            pin_type="conversation",
            reference=conversation_id,
            size_bytes=len(json.dumps(doc)),
            metadata={"user_id": user_id, "message_count": len(messages)},
        )

        return cid

    except Exception as e:
        print(f"⚠️  Error publicando conversación en IPFS: {e}")
        return None


def publish_node_identity() -> Optional[str]:
    """
    Publish this node's identity and capabilities to IPFS.

    Other nodes can fetch this to learn about our node:
    - What version of Are we run
    - What capabilities we support
    - How to reach us

    Returns:
        CID string if successful, None otherwise
    """
    if not _ipfs_health():
        return None

    try:
        import requests as req
        from .p2p_discovery import get_node_id, NODE_NAME, NODE_HOST, API_PORT

        identity = {
            "type": "are_node_identity",
            "version": "0.3.0",
            "node_id": get_node_id(),
            "name": NODE_NAME,
            "host": NODE_HOST,
            "api_port": API_PORT,
            "capabilities": [
                "checkpoint_sync",
                "federated_learning",
                "ipfs_storage",
                "p2p_discovery",
            ],
            "published_at": time.time(),
            "ipfs_peer_id": "",
        }

        # Get IPFS peer ID if available
        try:
            id_resp = req.post(f"{IPFS_API_URL}/id", timeout=5)
            if id_resp.status_code == 200:
                id_data = id_resp.json()
                identity["ipfs_peer_id"] = id_data.get("ID", "")
                identity["multiaddresses"] = id_data.get("Addresses", [])
        except Exception:
            pass

        # Upload identity to IPFS
        resp = req.post(
            f"{IPFS_API_URL}/add",
            files={"file": ("node_identity.json", json.dumps(identity).encode())},
            timeout=30,
        )

        if resp.status_code != 200:
            return None

        result = resp.json()
        cid = result.get("Hash") or result.get("hash")
        if not cid:
            return None

        # Pin it
        try:
            req.post(f"{IPFS_API_URL}/pin/add?arg={cid}", timeout=15)
        except Exception:
            pass

        db.save_ipfs_pin(
            cid=cid,
            pin_type="node_identity",
            reference=get_node_id(),
            size_bytes=len(json.dumps(identity)),
            metadata={"name": NODE_NAME, "host": NODE_HOST},
        )

        print(f"  🆔 Identidad del nodo publicada en IPFS: {cid[:12]}...")
        return cid

    except Exception as e:
        print(f"⚠️  Error publicando identidad del nodo: {e}")
        return None


def restore_user_from_ipfs(user_id: str, cid: str) -> bool:
    """
    Restore a user's checkpoint from IPFS.

    Downloads the checkpoint file from IPFS and saves it
    to the local checkpoints directory.

    NOTE: The caller (api.py) is responsible for invalidating
    the in-memory model cache (_models) to avoid circular imports.

    Args:
        user_id: The user's UUID
        cid: IPFS Content ID of the checkpoint

    Returns:
        True if restoration was successful
    """
    if not _ipfs_health():
        return False

    try:
        import requests as req

        # Download checkpoint from IPFS
        resp = req.post(f"{IPFS_API_URL}/cat?arg={cid}", timeout=60)
        if resp.status_code != 200:
            return False

        # Save to local checkpoints directory
        CHECKPOINTS_DIR.mkdir(parents=True, exist_ok=True)
        checkpoint_path = CHECKPOINTS_DIR / f"{user_id}.pt"
        with open(checkpoint_path, "wb") as f:
            f.write(resp.content)

        print(f"  📥 Checkpoint de usuario {user_id[:8]} restaurado desde IPFS")
        return True

    except Exception as e:
        print(f"⚠️  Error restaurando usuario desde IPFS: {e}")
        return False


def get_all_ipfs_data() -> dict:
    """
    Get a comprehensive view of all data stored on IPFS.

    Returns:
        dict with categories of pinned data (checkpoints, conversations, etc.)
    """
    pins = db.get_ipfs_pins()

    # Map singular pin_type values to plural result keys
    TYPE_TO_KEY = {
        "global_checkpoint": "global_checkpoints",
        "user_checkpoint": "user_checkpoints",
        "conversation": "conversations",
        "node_identity": "node_identities",
        "peer_data": "peer_data",
    }

    result = {
        "total_pins": len(pins),
        "global_checkpoints": [],
        "user_checkpoints": [],
        "conversations": [],
        "node_identities": [],
        "peer_data": [],
    }

    for pin in pins:
        entry = {
            "cid": pin["cid"],
            "reference": pin.get("reference", ""),
            "pinned_at": pin.get("pinned_at"),
            "size_bytes": pin.get("size_bytes", 0),
            "metadata": pin.get("metadata", {}),
        }
        pin_type = pin.get("pin_type", "")
        target_key = TYPE_TO_KEY.get(pin_type)
        if target_key and target_key in result:
            result[target_key].append(entry)

    return result


def sync_all_to_ipfs():
    """
    Publish all local data to IPFS.

    Called on startup or on demand to ensure all data
    is backed up to the decentralized network.
    """
    if not _ipfs_health():
        print("  ⚠️  IPFS no disponible — skipping sync")
        return

    print("  📤 Sincronizando datos a IPFS...")

    # 1. Publish global checkpoint
    from .global_knowledge import GLOBAL_CHECKPOINT_PATH

    if GLOBAL_CHECKPOINT_PATH.exists():
        from .ipfs_knowledge import publish_global_checkpoint
        cid = publish_global_checkpoint()
        if cid:
            sha256 = _compute_sha256(GLOBAL_CHECKPOINT_PATH)
            db.save_ipfs_pin(
                cid=cid,
                pin_type="global_checkpoint",
                size_bytes=GLOBAL_CHECKPOINT_PATH.stat().st_size,
                metadata={"sha256": sha256},
            )
            print(f"  ✅ Checkpoint global publicado: {cid[:12]}...")

    # 2. Publish user checkpoints (skip exports and backups)
    for ckpt_path in CHECKPOINTS_DIR.glob("*.pt"):
        stem = ckpt_path.stem
        # Skip non-user checkpoint files
        if stem == "global_checkpoint" or "_export" in stem or ".bak" in stem:
            continue
        # Skip backup files with timestamp patterns
        if stem.startswith("global_checkpoint.bak"):
            continue
        user_id = stem
        publish_user_checkpoint(user_id, str(ckpt_path))

    # 3. Publish node identity
    publish_node_identity()

    print("  ✅ Sincronización IPFS completada")
