"""
P2P Discovery — Descubrimiento descentralizado de nodos Are.

Permite que diferentes instancias de Are se descubran entre sí
sin depender de un servidor central. Cada nodo puede:

1. Registrarse en la red publicando su dirección en IPFS DHT
2. Descubrir otros nodos Are consultando el DHT
3. Mantener un registro local de pares conocidos
4. Sincronizar conocimiento con otros nodos

Arquitectura:
- Cada nodo Are tiene un ID único (derivado de su hostname + seed)
- Publica su multiaddress en IPFS bajo una clave única /are/peers/{node_id}
- Los nodos se descubren mutuamente a través del DHT de IPFS
- Sistema de heartbeat para detectar nodos caídos
"""

import json
import os
import time
import uuid
from pathlib import Path
from typing import Optional

# ── Config from environment ──
NODE_NAME = os.environ.get("PEER_NODE_NAME", f"are-node-{uuid.uuid4().hex[:8]}")
NODE_HOST = os.environ.get("PEER_NODE_HOST", "localhost")
API_PORT = int(os.environ.get("PEER_API_PORT", "80"))

# IPFS key for publishing our address in the DHT
# We use a namespace /are/peers/ to organize Are nodes in the DHT
IPFS_DHT_PREFIX = "/are/peers/"

# ── Local peer database ──
from . import database as db
from .ipfs_knowledge import IPFS_API_URL, _ipfs_health


def get_node_id() -> str:
    """Get this node's unique identifier.

    Uses the node name + host to create a deterministic ID
    so the same node always has the same ID.
    """
    import hashlib
    raw = f"{NODE_NAME}@{NODE_HOST}:{API_PORT}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def get_dht_key() -> str:
    """Get the DHT key for this node."""
    return f"{IPFS_DHT_PREFIX}{get_node_id()}"


def publish_to_dht() -> Optional[str]:
    """
    Publish this node's address to the IPFS DHT.

    Uses IPFS's 'name publish' (IPNS) or DHT put to make our
    address discoverable by other Are nodes.

    Returns:
        The IPNS name (hash) if successful, None otherwise.
    """
    if not _ipfs_health():
        return None

    try:
        import requests as req

        # Create a JSON payload with our node info
        payload = {
            "node_id": get_node_id(),
            "name": NODE_NAME,
            "host": NODE_HOST,
            "api_port": API_PORT,
            "version": "0.3.0",
            "capabilities": ["checkpoint_sync", "federated_learning", "ipfs_storage"],
            "last_seen": time.time(),
        }

        # First, add the payload to IPFS to get a CID
        resp = req.post(
            f"{IPFS_API_URL}/add",
            files={"file": (f"peer_{get_node_id()}.json", json.dumps(payload).encode())},
            timeout=30,
        )
        if resp.status_code != 200:
            print(f"⚠️  DHT publish add error: {resp.status_code}")
            return None

        result = resp.json()
        cid = result.get("Hash") or result.get("hash")
        if not cid:
            return None

        # Pin the peer info
        try:
            req.post(f"{IPFS_API_URL}/pin/add?arg={cid}", timeout=15)
        except Exception:
            pass

        # Publish to IPNS so the CID is resolvable by our DHT key
        # This makes our address mutable — we can update it later
        # NOTE: IPNS publish on Kubo can be slow (30-90s) on first publish
        # because it needs to generate keys and publish to the DHT.
        # We use a generous timeout and fall back gracefully.
        try:
            ipns_resp = req.post(
                f"{IPFS_API_URL}/name/publish?arg={cid}&key=self&lifetime=168h",
                timeout=120,  # IPNS can be slow on first publish
            )
            if ipns_resp.status_code == 200:
                ipns_result = ipns_resp.json()
                ipns_name = ipns_result.get("Name") or ipns_result.get("name", "")
                if ipns_name:
                    print(f"  📡 Peer publicado en IPNS: {ipns_name[:20]}...")
                    local_peer_id = get_node_id()
                    db.register_peer(
                        node_id=local_peer_id,
                        name=NODE_NAME,
                        host=NODE_HOST,
                        api_port=API_PORT,
                        node_ipfs_id=ipns_name,
                        metadata={"cid": cid, "ipns": ipns_name, "last_publish": time.time()},
                    )
                    return ipns_name
        except Exception as e:
            is_timeout = "Timeout" in type(e).__name__ or "timed out" in str(e).lower()
            if is_timeout:
                print(f"  ⏳ IPNS publish timed out (normal for first publish). CID está en IPFS: {cid[:20]}...")
            else:
                print(f"  ⚠️  IPNS publish error (non-critical): {e}")

        # Fallback: if IPNS times out or fails, at least the CID is pinned in IPFS.
        # Other nodes can still discover us via the /api/p2p/register endpoint
        # or by resolving our CID directly if they know it.
        print(f"  📡 Peer data publicado en IPFS (CID): {cid[:20]}...")
        db.register_peer(
            node_id=get_node_id(),
            name=NODE_NAME,
            host=NODE_HOST,
            api_port=API_PORT,
            metadata={"cid": cid, "last_publish": time.time()},
        )
        return cid

    except Exception as e:
        print(f"⚠️  Error publicando peer en DHT: {e}")
        return None


def discover_peers_from_dht() -> list[dict]:
    """
    Discover other Are nodes by resolving known IPNS names.

    Uses IPNS resolution to find peers whose info is published
    on IPFS. This is a simpler and more reliable approach than
    DHT prefix queries.

    Returns:
        List of peer info dicts found via IPNS resolution.
    """
    if not _ipfs_health():
        return []

    peers = []
    try:
        import requests as req

        # Resolve known peers via IPNS
        # Each peer that called publish_to_dht() has an IPNS name stored
        local_peers = db.get_active_peers()
        for peer in local_peers:
            meta = peer.get("metadata", {})
            ipns = meta.get("ipns", "")
            if ipns and peer.get("node_id") != get_node_id():
                try:
                    resp = req.post(
                        f"{IPFS_API_URL}/name/resolve?arg={ipns}",
                        timeout=10,
                    )
                    if resp.status_code == 200:
                        resolved = resp.json()
                        cid = resolved.get("Path", "").replace("/ipfs/", "")
                        if cid:
                            # Fetch the peer info from the resolved CID
                            cat_resp = req.post(
                                f"{IPFS_API_URL}/cat?arg={cid}",
                                timeout=10,
                            )
                            if cat_resp.status_code == 200:
                                peer_info = json.loads(cat_resp.text)
                                if peer_info not in peers:
                                    peers.append(peer_info)
                                    print(f"  📡 Peer descubierto via IPNS: {peer_info.get('name', '?')}")
                except Exception:
                    pass

    except Exception as e:
        print(f"⚠️  Error discovering peers: {e}")

    return peers


def register_with_known_peer(peer_host: str, peer_port: int = 80) -> Optional[dict]:
    """
    Register this node with a known peer via its API.

    This is the HTTP-based discovery mechanism: we call the
    peer's /api/p2p/register endpoint to announce ourselves.

    Args:
        peer_host: Hostname or IP of the peer
        peer_port: API port of the peer

    Returns:
        Peer info dict if successful, None otherwise.
    """
    try:
        import requests as req

        our_info = {
            "node_id": get_node_id(),
            "name": NODE_NAME,
            "host": NODE_HOST,
            "api_port": API_PORT,
            "version": "0.3.0",
        }

        resp = req.post(
            f"http://{peer_host}:{peer_port}/api/p2p/register",
            json=our_info,
            timeout=10,
        )
        if resp.status_code == 200:
            data = resp.json()
            print(f"  ✅ Registrado con peer {peer_host}:{peer_port}")
            return data
        else:
            print(f"  ⚠️  Error registrando con peer {peer_host}:{peer_port}: {resp.status_code}")
            return None
    except Exception as e:
        print(f"  ⚠️  No se pudo conectar con peer {peer_host}:{peer_port}: {e}")
        return None


def sync_checkpoint_from_peer(peer_host: str, peer_port: int = 80) -> Optional[str]:
    """
    Download the global checkpoint from a peer node.

    This is how Are nodes share knowledge without a central server.
    Any node can pull the latest checkpoint from any other node.

    Hace backup del checkpoint local antes de sobrescribirlo.

    Args:
        peer_host: Hostname or IP of the peer
        peer_port: API port of the peer

    Returns:
        CID of the downloaded checkpoint, or None on failure.
    """
    try:
        import requests as req
        import shutil
        from pathlib import Path

        ckpt_dir = Path(__file__).parent / "data" / "global"
        ckpt_dir.mkdir(parents=True, exist_ok=True)
        ckpt_path = ckpt_dir / "global_checkpoint.pt"

        # Backup existing checkpoint before overwriting
        backup_path = None
        if ckpt_path.exists():
            import time
            backup_path = ckpt_dir / f"global_checkpoint.bak.{int(time.time())}.pt"
            shutil.copy2(ckpt_path, backup_path)
            print(f"  💾 Backup del checkpoint local: {backup_path.name}")

        # First, get the peer's global stats to find the latest CID
        stats_resp = req.get(
            f"http://{peer_host}:{peer_port}/api/global/stats",
            timeout=15,
        )
        if stats_resp.status_code != 200:
            print(f"  ⚠️  Error getting stats from peer: {stats_resp.status_code}")
            # Restore backup
            if backup_path and backup_path.exists():
                shutil.copy2(backup_path, ckpt_path)
            return None

        stats = stats_resp.json()
        ipfs_info = stats.get("ipfs", {})
        cid = ipfs_info.get("cid", "")

        download_ok = False
        method = ""

        # ── Intento 1: IPFS (si hay CID) ──
        if cid:
            try:
                from .ipfs_knowledge import fetch_global_checkpoint
                # output_path=ckpt_path saves directly to data/global/ (no data/ipfs/)
                result = fetch_global_checkpoint(cid, output_path=ckpt_path)
                if result and ckpt_path.exists() and ckpt_path.stat().st_size > 1000:
                    download_ok = True
                    method = f"IPFS CID: {cid[:12]}..."
            except Exception as e:
                print(f"  ⚠️  IPFS download error: {e}")

        # ── Intento 2: HTTP (fallback universal) ──
        if not download_ok:
            print(f"  📥 Descargando via HTTP desde {peer_host}:{peer_port}...")
            try:
                ckpt_resp = req.get(
                    f"http://{peer_host}:{peer_port}/api/global/checkpoint",
                    timeout=60,
                )
                if ckpt_resp.status_code == 200 and len(ckpt_resp.content) > 1000:
                    with open(ckpt_path, "wb") as f:
                        f.write(ckpt_resp.content)
                    download_ok = True
                    vocab = ckpt_resp.headers.get("X-Checkpoint-Vocab-Size", "?")
                    method = f"HTTP ({len(ckpt_resp.content)//1024} KB, {vocab} palabras)"
            except Exception as e:
                print(f"  ⚠️  HTTP download error: {e}")

        # ── Resultado ──
        if download_ok:
            print(f"  📥 Checkpoint sincronizado desde {peer_host}:{peer_port} via {method}")
            if backup_path and backup_path.exists():
                backup_path.unlink(missing_ok=True)
            return method
        else:
            print(f"  ❌ Falló la descarga del checkpoint (IPFS y HTTP)")
            if backup_path and backup_path.exists():
                shutil.copy2(backup_path, ckpt_path)
                print(f"     Backup restaurado: {backup_path.name}")
            return None

    except Exception as e:
        print(f"  ⚠️  Error syncing checkpoint from peer {peer_host}: {e}")
        return None


def heartbeat_all_peers():
    """
    Send heartbeats to all known active peers.

    Called periodically to:
    1. Notify peers we're still alive
    2. Update our info on their registries
    3. Discover if any peers have gone offline
    """
    peers = db.get_active_peers()
    our_id = get_node_id()

    for peer in peers:
        if peer.get("node_id") == our_id:
            continue  # Skip ourselves

        peer_host = peer.get("host", "")
        peer_port = peer.get("api_port", 80)
        if not peer_host:
            continue

        try:
            import requests as req
            resp = req.post(
                f"http://{peer_host}:{peer_port}/api/p2p/heartbeat",
                json={"node_id": our_id, "name": NODE_NAME, "timestamp": time.time()},
                timeout=5,
            )
            if resp.status_code == 200:
                db.peer_heartbeat(peer.get("id"))
        except Exception:
            # Peer might be offline — mark as inactive
            db.mark_peer_inactive(peer.get("id"))
            print(f"  📡 Peer {peer.get('name', peer_host)} marcado como inactivo")


def get_network_status() -> dict:
    """
    Get the current status of the P2P network.

    Returns:
        dict with node info, peer count, IPFS health, etc.
    """
    peers = db.get_active_peers()
    our_peer = db.get_peer(get_node_id())

    return {
        "node_id": get_node_id(),
        "node_name": NODE_NAME,
        "host": NODE_HOST,
        "api_port": API_PORT,
        "registered": our_peer is not None,
        "ipfs_available": _ipfs_health(),
        "known_peers": len(peers),
        "active_peers": len([p for p in peers if p.get("is_active")]),
        "peers": [
            {
                "node_id": p.get("node_id", p.get("id", "?"))[:12] + "...",
                "name": p.get("name", "unknown"),
                "host": p.get("host", "?"),
                "api_port": p.get("api_port", 80),
                "last_seen": p.get("last_seen"),
                "is_active": bool(p.get("is_active")),
            }
            for p in peers
            if p.get("node_id") != get_node_id()
        ],
    }
