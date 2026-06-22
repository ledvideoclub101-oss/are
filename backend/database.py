"""
SQLite database for the Are AI baby.
Stores users, conversations, messages, and model metadata.
"""

import sqlite3
import json
import os
import time
from pathlib import Path
from typing import Optional


DB_DIR = Path(__file__).parent / "data"
DB_PATH = DB_DIR / "are.db"


def get_db() -> sqlite3.Connection:
    """Get a database connection with row factory."""
    DB_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    """Initialize the database schema."""
    conn = get_db()
    # Add language column if upgrading from an older schema
    try:
        conn.execute("ALTER TABLE users ADD COLUMN language TEXT DEFAULT 'es'")
    except sqlite3.OperationalError:
        pass  # Column already exists
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id          TEXT PRIMARY KEY,
            seed_phrase TEXT NOT NULL,
            seed_hash   TEXT NOT NULL UNIQUE,
            short_id    TEXT NOT NULL,
            created_at  REAL NOT NULL,
            total_interactions INTEGER DEFAULT 0,
            vocab_size  INTEGER DEFAULT 0,
            last_active REAL,
            language    TEXT DEFAULT 'es'
        );

        CREATE TABLE IF NOT EXISTS conversations (
            id          TEXT PRIMARY KEY,
            user_id     TEXT NOT NULL,
            title       TEXT NOT NULL DEFAULT 'Nueva conversación',
            created_at  REAL NOT NULL,
            updated_at  REAL NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS messages (
            id              TEXT PRIMARY KEY,
            conversation_id TEXT NOT NULL,
            role            TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
            content         TEXT NOT NULL,
            created_at      REAL NOT NULL,
            training_loss   REAL,
            training_accuracy REAL,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id)
        );

        CREATE INDEX IF NOT EXISTS idx_messages_conv
            ON messages(conversation_id, created_at);

        CREATE INDEX IF NOT EXISTS idx_conversations_user
            ON conversations(user_id, updated_at DESC);

        CREATE TABLE IF NOT EXISTS fl_state (
            id          INTEGER PRIMARY KEY CHECK(id = 1),
            current_round INTEGER NOT NULL DEFAULT 0,
            pending_count INTEGER NOT NULL DEFAULT 0,
            last_aggregated_at REAL
        );

        CREATE TABLE IF NOT EXISTS federated_deltas (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     TEXT NOT NULL,
            round       INTEGER NOT NULL,
            delta_path  TEXT NOT NULL,
            contributed_at REAL NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        -- Initialize FL state if not exists
        INSERT OR IGNORE INTO fl_state (id, current_round, pending_count, last_aggregated_at)
        VALUES (1, 0, 0, NULL);

        CREATE TABLE IF NOT EXISTS model_checkpoints (
            user_id    TEXT PRIMARY KEY,
            path       TEXT NOT NULL,
            updated_at REAL NOT NULL,
            vocab_size INTEGER DEFAULT 0,
            interactions INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS peer_nodes (
            id              TEXT PRIMARY KEY,
            name            TEXT NOT NULL,
            host            TEXT NOT NULL,
            api_port        INTEGER NOT NULL DEFAULT 80,
            node_id         TEXT,
            multiaddresses  TEXT DEFAULT '[]',
            last_seen       REAL,
            first_seen      REAL NOT NULL,
            is_active       INTEGER DEFAULT 0,
            ipfs_cid        TEXT,
            metadata        TEXT DEFAULT '{}'
        );

        CREATE INDEX IF NOT EXISTS idx_peer_nodes_active
            ON peer_nodes(is_active, last_seen);

        CREATE TABLE IF NOT EXISTS ipfs_pins (
            cid         TEXT PRIMARY KEY,
            pin_type    TEXT NOT NULL CHECK(pin_type IN ('global_checkpoint', 'user_checkpoint', 'conversation', 'peer_data', 'node_identity')),
            reference   TEXT,
            pinned_at   REAL NOT NULL,
            size_bytes  INTEGER DEFAULT 0,
            metadata    TEXT DEFAULT '{}'
        );

        CREATE INDEX IF NOT EXISTS idx_ipfs_pins_type
            ON ipfs_pins(pin_type);
    """)
    conn.commit()
    conn.close()


# ── User operations ──

def create_user(user_id: str, seed_phrase: str, seed_hash: str, short_id: str, language: str = "es") -> bool:
    """Create a new user. Returns True if created, False if exists."""
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO users (id, seed_phrase, seed_hash, short_id, created_at, last_active, language) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user_id, seed_phrase, seed_hash, short_id, time.time(), time.time(), language),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def get_user_by_seed_hash(seed_hash: str) -> Optional[dict]:
    """Get user by seed hash."""
    conn = get_db()
    row = conn.execute("SELECT * FROM users WHERE seed_hash = ?", (seed_hash,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_user(user_id: str) -> Optional[dict]:
    """Get user by ID."""
    conn = get_db()
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_user_stats(user_id: str, total_interactions: int, vocab_size: int):
    """Update user learning statistics."""
    conn = get_db()
    conn.execute(
        "UPDATE users SET total_interactions = ?, vocab_size = ?, last_active = ? WHERE id = ?",
        (total_interactions, vocab_size, time.time(), user_id),
    )
    conn.commit()
    conn.close()


# ── Conversation operations ──

def create_conversation(conv_id: str, user_id: str, title: str = "Nueva conversación") -> bool:
    """Create a new conversation."""
    now = time.time()
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO conversations (id, user_id, title, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (conv_id, user_id, title, now, now),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def get_user_conversations(user_id: str, limit: int = 50) -> list[dict]:
    """Get all conversations for a user, most recent first."""
    conn = get_db()
    rows = conn.execute(
        "SELECT c.*, "
        "(SELECT content FROM messages WHERE conversation_id = c.id "
        " AND role = 'user' ORDER BY created_at ASC LIMIT 1) as preview "
        "FROM conversations c WHERE c.user_id = ? "
        "ORDER BY c.updated_at DESC LIMIT ?",
        (user_id, limit),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_conversation(conv_id: str) -> Optional[dict]:
    """Get a single conversation."""
    conn = get_db()
    row = conn.execute("SELECT * FROM conversations WHERE id = ?", (conv_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_conversation_title(conv_id: str, title: str):
    """Update conversation title."""
    conn = get_db()
    conn.execute(
        "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
        (title, time.time(), conv_id),
    )
    conn.commit()
    conn.close()


def update_conversation_time(conv_id: str):
    """Update conversation timestamp."""
    conn = get_db()
    conn.execute(
        "UPDATE conversations SET updated_at = ? WHERE id = ?",
        (time.time(), conv_id),
    )
    conn.commit()
    conn.close()


# ── Message operations ──

def add_message(
    msg_id: str,
    conversation_id: str,
    role: str,
    content: str,
    training_loss: Optional[float] = None,
    training_accuracy: Optional[float] = None,
) -> bool:
    """Add a message to a conversation."""
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO messages (id, conversation_id, role, content, created_at, "
            "training_loss, training_accuracy) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (msg_id, conversation_id, role, content, time.time(), training_loss, training_accuracy),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def get_conversation_messages(conversation_id: str) -> list[dict]:
    """Get all messages in a conversation, oldest first."""
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
        (conversation_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Checkpoint operations ──

def save_checkpoint_meta(user_id: str, path: str, vocab_size: int, interactions: int):
    """Save checkpoint metadata."""
    conn = get_db()
    conn.execute(
        "INSERT OR REPLACE INTO model_checkpoints (user_id, path, updated_at, vocab_size, interactions) "
        "VALUES (?, ?, ?, ?, ?)",
        (user_id, path, time.time(), vocab_size, interactions),
    )
    conn.commit()
    conn.close()


def get_checkpoint_meta(user_id: str) -> Optional[dict]:
    """Get checkpoint metadata."""
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM model_checkpoints WHERE user_id = ?", (user_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


# ── Federated Learning operations ──

def get_fl_state() -> dict:
    """Get current FL round and pending count."""
    conn = get_db()
    row = conn.execute("SELECT * FROM fl_state WHERE id = 1").fetchone()
    conn.close()
    if row:
        return dict(row)
    return {"current_round": 0, "pending_count": 0, "last_aggregated_at": None}


def store_federated_delta(user_id: str, round_num: int, delta_path: str):
    """Record a weight delta contribution from a user."""
    conn = get_db()
    conn.execute(
        "INSERT INTO federated_deltas (user_id, round, delta_path, contributed_at) "
        "VALUES (?, ?, ?, ?)",
        (user_id, round_num, delta_path, time.time()),
    )
    conn.execute(
        "UPDATE fl_state SET pending_count = pending_count + 1 WHERE id = 1"
    )
    conn.commit()
    conn.close()


def get_pending_delta_paths(round_num: int) -> list[str]:
    """Get all delta file paths for a given round."""
    conn = get_db()
    rows = conn.execute(
        "SELECT delta_path FROM federated_deltas WHERE round = ? ORDER BY id",
        (round_num,),
    ).fetchall()
    conn.close()
    return [r["delta_path"] for r in rows]


def clear_round_deltas(round_num: int):
    """Delete all deltas for a round after aggregation."""
    conn = get_db()
    conn.execute("DELETE FROM federated_deltas WHERE round = ?", (round_num,))
    conn.execute(
        "UPDATE fl_state SET pending_count = 0, last_aggregated_at = ?, current_round = current_round + 1 WHERE id = 1",
        (time.time(),),
    )
    conn.commit()
    conn.close()


def get_user_contributed_round(user_id: str, round_num: int) -> bool:
    """Check if user already contributed in this round."""
    conn = get_db()
    row = conn.execute(
        "SELECT 1 FROM federated_deltas WHERE user_id = ? AND round = ? LIMIT 1",
        (user_id, round_num),
    ).fetchone()
    conn.close()
    return row is not None


def get_round_contributors(round_num: int) -> list[dict]:
    """
    Get all contributors for a given FL round with user details.
    
    Returns:
        list of dicts with user_id, short_id, contributed_at
    """
    conn = get_db()
    rows = conn.execute(
        "SELECT fd.user_id, u.short_id, fd.contributed_at "
        "FROM federated_deltas fd "
        "LEFT JOIN users u ON fd.user_id = u.id "
        "WHERE fd.round = ? "
        "ORDER BY fd.contributed_at ASC",
        (round_num,),
    ).fetchall()
    conn.close()
    return [{
        "user_id": r["user_id"][:8] + "...",
        "short_id": r["short_id"] or "???",
        "contributed_at": r["contributed_at"],
    } for r in rows]


# ── Peer Node operations ──

def register_peer(node_id: str, name: str, host: str, api_port: int = 80,
                   node_ipfs_id: str = None, multiaddresses: list = None,
                   metadata: dict = None) -> bool:
    """Register or update a peer node."""
    conn = get_db()
    now = time.time()
    try:
        existing = conn.execute("SELECT id FROM peer_nodes WHERE id = ?", (node_id,)).fetchone()
        if existing:
            conn.execute(
                "UPDATE peer_nodes SET name=?, host=?, api_port=?, node_id=?, "
                "multiaddresses=?, last_seen=?, is_active=1, metadata=? WHERE id=?",
                (name, host, api_port, node_ipfs_id or '',
                 json.dumps(multiaddresses or []), now,
                 json.dumps(metadata or {}), node_id),
            )
        else:
            conn.execute(
                "INSERT INTO peer_nodes (id, name, host, api_port, node_id, "
                "multiaddresses, last_seen, first_seen, is_active, metadata) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?)",
                (node_id, name, host, api_port, node_ipfs_id or '',
                 json.dumps(multiaddresses or []), now, now,
                 json.dumps(metadata or {})),
            )
        conn.commit()
        return True
    except Exception as e:
        print(f"⚠️  Error registering peer: {e}")
        return False
    finally:
        conn.close()


def get_active_peers() -> list[dict]:
    """Get all active peer nodes."""
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM peer_nodes WHERE is_active = 1 ORDER BY last_seen DESC"
    ).fetchall()
    conn.close()
    result = []
    for r in rows:
        d = dict(r)
        d["multiaddresses"] = json.loads(d.get("multiaddresses", "[]"))
        d["metadata"] = json.loads(d.get("metadata", "{}"))
        result.append(d)
    return result


def get_peer(peer_id: str) -> Optional[dict]:
    """Get a specific peer node."""
    conn = get_db()
    row = conn.execute("SELECT * FROM peer_nodes WHERE id = ?", (peer_id,)).fetchone()
    conn.close()
    if row:
        d = dict(row)
        d["multiaddresses"] = json.loads(d.get("multiaddresses", "[]"))
        d["metadata"] = json.loads(d.get("metadata", "{}"))
        return d
    return None


def mark_peer_inactive(peer_id: str):
    """Mark a peer as inactive."""
    conn = get_db()
    conn.execute("UPDATE peer_nodes SET is_active = 0 WHERE id = ?", (peer_id,))
    conn.commit()
    conn.close()


def peer_heartbeat(peer_id: str):
    """Update last_seen timestamp for a peer."""
    conn = get_db()
    conn.execute(
        "UPDATE peer_nodes SET last_seen = ?, is_active = 1 WHERE id = ?",
        (time.time(), peer_id),
    )
    conn.commit()
    conn.close()


# ── IPFS Pins operations ──

def save_ipfs_pin(cid: str, pin_type: str, reference: str = None,
                  size_bytes: int = 0, metadata: dict = None):
    """Record a pinned CID in the database."""
    conn = get_db()
    conn.execute(
        "INSERT OR REPLACE INTO ipfs_pins (cid, pin_type, reference, pinned_at, size_bytes, metadata) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (cid, pin_type, reference, time.time(), size_bytes,
         json.dumps(metadata or {})),
    )
    conn.commit()
    conn.close()


def get_ipfs_pins(pin_type: str = None) -> list[dict]:
    """Get pinned CIDs, optionally filtered by type."""
    conn = get_db()
    if pin_type:
        rows = conn.execute(
            "SELECT * FROM ipfs_pins WHERE pin_type = ? ORDER BY pinned_at DESC",
            (pin_type,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM ipfs_pins ORDER BY pinned_at DESC"
        ).fetchall()
    conn.close()
    result = []
    for r in rows:
        d = dict(r)
        d["metadata"] = json.loads(d.get("metadata", "{}"))
        result.append(d)
    return result


# ── Stats ──

def get_global_stats() -> dict:
    """Get global application statistics."""
    conn = get_db()
    users = conn.execute("SELECT COUNT(*) as c FROM users").fetchone()["c"]
    conversations = conn.execute("SELECT COUNT(*) as c FROM conversations").fetchone()["c"]
    messages = conn.execute("SELECT COUNT(*) as c FROM messages").fetchone()["c"]
    conn.close()
    return {
        "total_users": users,
        "total_conversations": conversations,
        "total_messages": messages,
    }
