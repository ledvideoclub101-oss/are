"""
FastAPI REST API for the Are AI Baby.
Handles auth, chat, training, export/import, and stats.
"""

import uuid
import time
import hashlib
import os
import sqlite3
from pathlib import Path
from typing import Optional

from pathlib import Path
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from .model import BebeRNN
from .seed import generate_phrase, phrase_to_seed, phrase_to_identity, validate_phrase
from . import database as db
from .global_knowledge import (
    create_model_with_heritage,
    sync_user_vocab_to_global,
    pull_global_vocab,
    ensure_global_model,
    get_global_vocab_size,
    get_global_stats_detailed,
    get_fl_status,
    compute_weight_delta,
    apply_aggregated_delta,
    check_and_auto_aggregate,
    GLOBAL_CHECKPOINT_PATH,
)
# ── IPFS info (graceful degradation if module unavailable) ──
try:
    from .ipfs_knowledge import get_latest_cid_info, _ipfs_health
except ImportError:
    def get_latest_cid_info():
        return {}
    def _ipfs_health():
        return False

# ── P2P Discovery (graceful degradation) ──
try:
    from . import p2p_discovery
except ImportError:
    p2p_discovery = None

# ── IPFS Persistence (graceful degradation) ──
try:
    from . import ipfs_persistence
except ImportError:
    ipfs_persistence = None

# ── Paths ──
CHECKPOINTS_DIR = Path(__file__).parent / "data" / "checkpoints"
CHECKPOINTS_DIR.mkdir(parents=True, exist_ok=True)

# ── Background task configuration ──
# Intervals for periodic background tasks (configurable via env vars)
P2P_PUBLISH_INTERVAL_HOURS = int(os.environ.get("P2P_PUBLISH_INTERVAL_HOURS", "6"))
P2P_HEARTBEAT_INTERVAL_MINUTES = int(os.environ.get("P2P_HEARTBEAT_INTERVAL_MINUTES", "30"))
IPFS_SYNC_INTERVAL_HOURS = int(os.environ.get("IPFS_SYNC_INTERVAL_HOURS", "1"))

# Track background task status
_background_status = {
    "last_p2p_publish": 0,
    "last_heartbeat": 0,
    "last_ipfs_sync": 0,
    "publish_count": 0,
    "heartbeat_count": 0,
    "sync_count": 0,
    "running": True,
}


async def _background_p2p_worker():
    """
    Background worker that periodically publishes to IPFS DHT,
    heartbeats peers, and syncs data to IPFS.

    Runs as an asyncio task throughout the application lifecycle.
    All errors are caught individually so one failure doesn't
    stop the rest of the cycle.
    """
    import asyncio

    # Convert intervals to seconds
    publish_seconds = P2P_PUBLISH_INTERVAL_HOURS * 3600
    heartbeat_seconds = P2P_HEARTBEAT_INTERVAL_MINUTES * 60
    sync_seconds = IPFS_SYNC_INTERVAL_HOURS * 3600

    print(f"⏰ Background worker started:")
    print(f"   • P2P publish: cada {P2P_PUBLISH_INTERVAL_HOURS}h")
    print(f"   • Heartbeat:   cada {P2P_HEARTBEAT_INTERVAL_MINUTES}min")
    print(f"   • IPFS sync:   cada {IPFS_SYNC_INTERVAL_HOURS}h")

    # Track time of last run for each task
    last_publish = time.time()
    last_heartbeat = time.time()
    last_sync = time.time()

    while True:
        try:
            now = time.time()

            # ── P2P Publish (every N hours) ──
            if (now - last_publish) >= publish_seconds:
                try:
                    if p2p_discovery:
                        print(f"  📡 Background: Publicando nodo en IPFS...")
                        cid = p2p_discovery.publish_to_dht()
                        if cid:
                            print(f"  ✅ Publicado: {cid[:20]}...")
                            _background_status["publish_count"] += 1
                        else:
                            print(f"  ⚠️  Publicación saltada (IPFS no disponible)")
                    _background_status["last_p2p_publish"] = now
                    last_publish = now
                except Exception as e:
                    print(f"  ⚠️  Error en background P2P publish: {e}")

            # ── Peer Heartbeat (every N minutes) ──
            if (now - last_heartbeat) >= heartbeat_seconds:
                try:
                    if p2p_discovery:
                        p2p_discovery.heartbeat_all_peers()
                        _background_status["heartbeat_count"] += 1
                    _background_status["last_heartbeat"] = now
                    last_heartbeat = now
                except Exception as e:
                    print(f"  ⚠️  Error en background heartbeat: {e}")

            # ── IPFS Sync (every N hours) ──
            if (now - last_sync) >= sync_seconds:
                try:
                    if ipfs_persistence and _ipfs_health():
                        print(f"  📤 Background: Sincronizando datos a IPFS...")
                        ipfs_persistence.sync_all_to_ipfs()
                        _background_status["sync_count"] += 1
                    _background_status["last_ipfs_sync"] = now
                    last_sync = now
                except Exception as e:
                    print(f"  ⚠️  Error en background IPFS sync: {e}")

            # Sleep 60 seconds between checks (avoids busy-waiting)
            await asyncio.sleep(60)

        except asyncio.CancelledError:
            print("⏹  Background worker cancelled")
            _background_status["running"] = False
            raise  # Re-raise for clean cancellation
        except Exception as e:
            print(f"⚠️  Background worker error (recovering): {e}")
            await asyncio.sleep(60)


# ── App ──
app = FastAPI(title="Are AI Baby API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Serve frontend static files (for production) ──
# Path for frontend build: supports both Docker (/app/frontend/dist) and local (./dist)
FRONTEND_DIRS = [
    Path(__file__).parent.parent / "frontend" / "dist",  # Docker path
    Path(__file__).parent.parent / "dist",               # Local dev path
]
FRONTEND_DIR = next((d for d in FRONTEND_DIRS if d.exists()), None)
if FRONTEND_DIR:
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="assets")

    @app.get("/")
    async def serve_frontend():
        return FileResponse(str(FRONTEND_DIR / "index.html"))

    @app.exception_handler(404)
    async def not_found_handler(request, exc):
        if request.url.path.startswith("/api/"):
            return JSONResponse(status_code=404, content={"detail": "Not found"})
        return FileResponse(str(FRONTEND_DIR / "index.html"))

    print(f"🌟 Sirviendo frontend desde {FRONTEND_DIR}")
else:
    print("⚠️  Frontend build no encontrado. Sirviendo solo API en /api/*")

# ── In-memory model cache ──
# We keep models in memory keyed by user_id for fast inference
_models: dict[str, BebeRNN] = {}


def _get_or_create_model(user_id: str) -> BebeRNN:
    """Get or create a model for a user."""
    if user_id in _models:
        return _models[user_id]

    # Get user to find seed + language preference
    user = db.get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    language = user.get("language", "es")

    # Try to load from checkpoint
    checkpoint_path = CHECKPOINTS_DIR / f"{user_id}.pt"
    if checkpoint_path.exists():
        model = BebeRNN().load_checkpoint(str(checkpoint_path))

        # 🛡️ Safeguard: if checkpoint has too few tokens, re-seed base knowledge
        if model.ensure_base_knowledge(epochs=2, language=language):
            model.save_checkpoint(str(checkpoint_path))

        # 🔄 Pull global vocabulary into existing user's model
        # This lets existing users inherit words other users have taught
        added = pull_global_vocab(model)
        if added > 0:
            print(f"🔄 #{user_id[:8]} heredó {added} palabras nuevas del conocimiento global")
            model.save_checkpoint(str(checkpoint_path))

        _models[user_id] = model
        return model

    # Create fresh model from seed
    seed = user["seed_phrase"]
    seed_int = phrase_to_seed(seed) if isinstance(seed, str) else seed

    # 🌍 Hereditary checkpoint: new user inherits global knowledge
    # The model gets:
    #   - Seed personality (unique weight initialization)
    #   - Global vocabulary (all words the community has taught)
    #   - Base knowledge in the user's language (can form sentences from day 1)
    model = create_model_with_heritage(seed_int, language=language)

    _models[user_id] = model

    # Save initial checkpoint
    model.save_checkpoint(str(checkpoint_path))
    return model


def _save_model(user_id: str):
    """Save model checkpoint to disk."""
    if user_id in _models:
        checkpoint_path = CHECKPOINTS_DIR / f"{user_id}.pt"
        _models[user_id].save_checkpoint(str(checkpoint_path))

        meta = _models[user_id].get_stats()
        db.save_checkpoint_meta(
            user_id=user_id,
            path=str(checkpoint_path),
            vocab_size=meta["vocab_size"],
            interactions=db.get_user(user_id)["total_interactions"] if db.get_user(user_id) else 0,
        )


# ── Request/Response models ──

class CreateUserRequest(BaseModel):
    phrase: Optional[str] = None  # If None, generate a new phrase
    phrase_length: int = 12
    language: str = "es"  # Language for base knowledge ("es"=Spanish, "en"=English)


class CreateUserResponse(BaseModel):
    user_id: str
    phrase: str
    short_id: str
    seed: int


class LoginRequest(BaseModel):
    phrase: str


class LoginResponse(BaseModel):
    user_id: str
    short_id: str
    exists: bool


class ChatRequest(BaseModel):
    user_id: str
    conversation_id: str
    message: str


class ChatResponse(BaseModel):
    message_id: str
    response: str
    training_loss: float
    training_accuracy: float
    vocab_size: int
    total_interactions: int


class NewConversationRequest(BaseModel):
    user_id: str
    title: str = "Nueva conversación"


class StatsResponse(BaseModel):
    vocab_size: int
    total_params: int
    total_interactions: int
    total_conversations: int
    total_messages: int


# ── Init db on startup ──

@app.on_event("startup")
async def startup():
    db.init_db()
    # ⚡ Check for stale FL rounds on server restart
    try:
        if check_and_auto_aggregate():
            print("⚡ Auto-aggregated stale deltas on startup")
    except Exception as e:
        print(f"⚠️  Startup auto-aggregation check: {e}")

    # 🚀 Publish node identity + sync to IPFS on startup (best-effort)
    try:
        if p2p_discovery:
            cid = p2p_discovery.publish_to_dht()
            if cid:
                print(f"📡 Nodo publicado en red P2P: {cid[:20]}...")
    except Exception as e:
        print(f"⚠️  P2P startup publish: {e}")

    try:
        if ipfs_persistence:
            ipfs_persistence.sync_all_to_ipfs()
    except Exception as e:
        print(f"⚠️  IPFS sync on startup: {e}")

    # ⏰ Start background worker for periodic P2P publish + IPFS sync
    import asyncio
    asyncio.create_task(_background_p2p_worker())


# ── Routes ──

@app.get("/api/health")
async def health():
    return {"status": "ok", "timestamp": time.time()}


@app.post("/api/auth/create", response_model=CreateUserResponse)
async def create_user(req: CreateUserRequest):
    """Create a new user with a seed phrase identity."""
    if req.phrase:
        # Use provided phrase
        phrase_words = req.phrase.strip().lower().split()
        valid, error = validate_phrase(" ".join(phrase_words))
        if not valid:
            raise HTTPException(status_code=400, detail=error)
        phrase_str = " ".join(phrase_words)
    else:
        # Generate new phrase
        phrase_words = generate_phrase(req.phrase_length)
        phrase_str = " ".join(phrase_words)

    identity = phrase_to_identity(phrase_str)
    user_id = str(uuid.uuid4())

    created = db.create_user(
        user_id=user_id,
        seed_phrase=phrase_str,
        seed_hash=identity["short_id"],
        short_id=identity["short_id"],
        language=req.language,
    )

    if not created:
        raise HTTPException(status_code=409, detail="La frase semilla ya está registrada")

    return CreateUserResponse(
        user_id=user_id,
        phrase=phrase_str,
        short_id=identity["short_id"],
        seed=identity["seed"],
    )


@app.post("/api/auth/login", response_model=LoginResponse)
async def login(req: LoginRequest):
    """Login with a seed phrase."""
    identity = phrase_to_identity(req.phrase)
    user = db.get_user_by_seed_hash(identity["short_id"])

    if user:
        return LoginResponse(
            user_id=user["id"],
            short_id=user["short_id"],
            exists=True,
        )

    # Check if phrase with different normalization matches
    # Get all users and try to match
    return LoginResponse(
        user_id="",
        short_id=identity["short_id"],
        exists=False,
    )


@app.post("/api/conversations/new")
async def new_conversation(req: NewConversationRequest):
    """Create a new conversation."""
    conv_id = str(uuid.uuid4())
    db.create_conversation(conv_id, req.user_id, req.title)
    return {"conversation_id": conv_id, "title": req.title}


@app.get("/api/conversations/{user_id}")
async def list_conversations(user_id: str):
    """List all conversations for a user."""
    convs = db.get_user_conversations(user_id)
    return {"conversations": convs}


@app.get("/api/conversation/{conversation_id}/messages")
async def get_messages(conversation_id: str):
    """Get all messages in a conversation."""
    messages = db.get_conversation_messages(conversation_id)
    return {"messages": messages}


@app.post("/api/chat/send", response_model=ChatResponse)
async def chat(req: ChatRequest):
    """
    Send a message to the AI.
    The model:
    1. Trains on the user's message (online learning)
    2. Generates a response
    3. Stores everything in the database
    """
    model = _get_or_create_model(req.user_id)
    user = db.get_user(req.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    # 1. Train on user message (the AI learns from every interaction!)
    train_result = model.train_on_text(req.message, epochs=3, lr=0.01)

    # 2. Generate response
    response = model.generate(
        prompt=req.message,
        max_length=50,
        temperature=0.9,
        top_k=35,
    )

    # If response is too short or empty, try with higher temperature
    if len(response.strip()) < 3:
        response = model.generate(
            prompt=req.message,
            max_length=70,
            temperature=1.1,
            top_k=50,
        )

    # 3. Store messages
    user_msg_id = str(uuid.uuid4())
    assistant_msg_id = str(uuid.uuid4())

    db.add_message(user_msg_id, req.conversation_id, "user", req.message)
    db.add_message(
        assistant_msg_id, req.conversation_id, "assistant", response,
        training_loss=train_result["loss"],
        training_accuracy=train_result["accuracy"],
    )

    # 4. Update conversation
    db.update_conversation_time(req.conversation_id)

    # 5. Update user stats
    total_interactions = user["total_interactions"] + 1
    db.update_user_stats(
        req.user_id,
        total_interactions=total_interactions,
        vocab_size=train_result["vocab_size"],
    )

    # 6. Save model checkpoint
    _save_model(req.user_id)

    # 6b. 📤 Publish conversation to IPFS (best-effort, decentralized backup)
    try:
        if ipfs_persistence:
            ipfs_persistence.publish_conversation_to_ipfs(req.conversation_id, req.user_id)
    except Exception:
        pass

    # 7. 🌍 Sync new vocabulary to global checkpoint
    #    Any word the user taught their Are becomes part of the
    #    collective knowledge that ALL new Ares inherit at birth
    new_words = sync_user_vocab_to_global(model)
    if new_words > 0:
        print(f"🌍 Usuario #{req.user_id[:8]} aportó {new_words} palabras al conocimiento global")

    # 8. 🧬 Federated Learning: contribute weight delta
    #    The user's training improves not only their personal model
    #    but also the global model via Federated Averaging.
    #    We pull global vocab first so weight shapes match.
    try:
        fl_state = db.get_fl_state()
        round_num = fl_state["current_round"]

        # Only contribute once per round per user
        if not db.get_user_contributed_round(req.user_id, round_num):
            # Ensure user model has same vocab as global (matching weight shapes)
            added = pull_global_vocab(model)
            if added > 0:
                model.save_checkpoint(str(CHECKPOINTS_DIR / f"{req.user_id}.pt"))

            delta_path = compute_weight_delta(model, round_num)
            if delta_path:
                db.store_federated_delta(req.user_id, round_num, delta_path)
                print(f"🧬 Usuario #{req.user_id[:8]} contribuyó weight delta (round {round_num})")
                # ⚡ Auto-aggregate if conditions are met
                check_and_auto_aggregate()
    except Exception as e:
        print(f"⚠️  FL contribution error: {e}")

    return ChatResponse(
        message_id=assistant_msg_id,
        response=response,
        training_loss=train_result["loss"],
        training_accuracy=train_result["accuracy"],
        vocab_size=train_result["vocab_size"],
        total_interactions=total_interactions,
    )


@app.get("/api/stats/{user_id}")
async def get_stats(user_id: str):
    """Get learning statistics for a user."""
    model = _get_or_create_model(user_id)
    user = db.get_user(user_id)
    convs = db.get_user_conversations(user_id)

    model_stats = model.get_stats()

    # Count total messages
    total_messages = 0
    for c in convs:
        msgs = db.get_conversation_messages(c["id"])
        total_messages += len(msgs)

    return StatsResponse(
        vocab_size=model_stats["vocab_size"],
        total_params=model_stats["total_params"],
        total_interactions=user["total_interactions"] if user else 0,
        total_conversations=len(convs),
        total_messages=total_messages,
    )


@app.post("/api/model/export/{user_id}")
async def export_model(user_id: str):
    """Export the model checkpoint as a downloadable file."""
    model = _get_or_create_model(user_id)
    export_path = CHECKPOINTS_DIR / f"{user_id}_export.pt"
    model.save_checkpoint(str(export_path))

    from fastapi.responses import FileResponse
    return FileResponse(
        path=str(export_path),
        filename=f"are_ai_{user_id[:8]}.pt",
        media_type="application/octet-stream",
    )


@app.post("/api/model/import")
async def import_model(request: Request, user_id: str = Query(...)):
    """
    Import a model checkpoint for a user.

    Accepts a .pt checkpoint file upload via raw body and saves it as
    the user's model. The user must exist in the database.

    Args:
        request: FastAPI Request object (raw body = .pt file)
        user_id: The user's UUID

    Returns:
        dict with import status and model stats
    """
    user = db.get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    body = await request.body()
    if len(body) < 100:
        raise HTTPException(status_code=400, detail="Archivo demasiado pequeño o vacío")

    # Save to user's checkpoint path
    checkpoint_path = CHECKPOINTS_DIR / f"{user_id}.pt"
    with open(checkpoint_path, "wb") as f:
        f.write(body)

    # Load to verify it's valid and get stats
    try:
        from .model import BebeRNN
        model = BebeRNN().load_checkpoint(str(checkpoint_path))
        stats = model.get_stats()

        # Invalidate in-memory cache so next request loads the imported model
        if user_id in _models:
            del _models[user_id]

        print(f"📥 Checkpoint importado para usuario {user_id[:8]}: {stats['vocab_size']} palabras")
        return {
            "status": "imported",
            "user_id": user_id[:8] + "...",
            "vocab_size": stats["vocab_size"],
            "total_params": stats["total_params"],
        }
    except Exception as e:
        if checkpoint_path.exists():
            checkpoint_path.unlink()
        raise HTTPException(status_code=400, detail=f"Archivo de checkpoint inválido: {e}")


@app.post("/api/model/export-onnx/{user_id}")
async def export_model_onnx(user_id: str):
    """
    Export a user's model to ONNX format for fast inference.

    The exported ONNX model can be used without PyTorch dependency.
    Note: ONNX models have a fixed vocabulary size and cannot learn
    new words after export.

    Args:
        user_id: The user's UUID

    Returns:
        dict with export info (vocab_size, total_params)
        and the .onnx file as download.
    """
    model = _get_or_create_model(user_id)
    export_path = CHECKPOINTS_DIR / f"{user_id}_export.onnx"
    info = model.export_to_onnx(str(export_path))

    from fastapi.responses import FileResponse
    return FileResponse(
        path=str(export_path),
        filename=f"are_ai_{user_id[:8]}.onnx",
        media_type="application/octet-stream",
        headers={
            "X-Model-Vocab-Size": str(info["vocab_size"]),
            "X-Model-Params": str(info["total_params"]),
        },
    )


@app.post("/api/model/generate-phrase")
async def generate_new_phrase(length: int = Query(12, ge=6, le=12), language: str = Query("es", regex="^(es|en)$")):
    """Generate a new random seed phrase."""
    phrase = generate_phrase(length, language=language)
    identity = phrase_to_identity(phrase)
    return {
        "phrase": " ".join(phrase),
        "short_id": identity["short_id"],
        "seed": identity["seed"],
        "word_count": len(phrase),
        "language": language,
    }


@app.get("/api/global/stats")
async def global_stats():
    """
    Get comprehensive global statistics.
    Returns checkpoint state + user statistics aggregated.
    """
    # Global checkpoint details
    checkpoint = get_global_stats_detailed()

    # Database stats
    app_stats = db.get_global_stats()

    # Get user list with their stats
    conn = sqlite3.connect(str(db.DB_PATH))
    conn.row_factory = sqlite3.Row
    users = [dict(r) for r in conn.execute(
        "SELECT short_id, total_interactions, vocab_size, created_at FROM users ORDER BY created_at"
    ).fetchall()]
    conn.close()

    # IPFS info
    ipfs_info = get_latest_cid_info()

    return {
        "checkpoint": checkpoint,
        "ipfs": ipfs_info,
        "application": app_stats,
        "users": users,
    }


# ── Federated Learning endpoints ──

class FLContributeRequest(BaseModel):
    """Request body for contributing a weight delta."""
    user_id: str
    delta_base64: str = ""  # base64-encoded torch.save() of delta dict


@app.post("/api/global/federated/contribute")
async def fl_contribute(req: FLContributeRequest):
    """
    Contribute a weight delta to the current FL round.

    This endpoint accepts a pre-computed weight delta (serialized as
    base64-encoded .pt file) from an external Are node. For local users,
    the delta is computed automatically after each chat — this endpoint
    is mainly for external nodes that want to contribute.

    The delta_base64 field can be empty — in that case the system will
    auto-compute the delta from the user's in-memory model (if available
    on this server).
    """
    user = db.get_user(req.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    fl_state = db.get_fl_state()
    round_num = fl_state["current_round"]

    if db.get_user_contributed_round(req.user_id, round_num):
        return {"round": round_num, "status": "already_contributed"}

    if req.delta_base64:
        # External contribution: decode base64 and save as delta file
        import base64
        import time
        from pathlib import Path
        round_dir = Path(__file__).parent / "data" / "federated" / f"round_{round_num}"
        round_dir.mkdir(parents=True, exist_ok=True)
        delta_path = round_dir / f"delta_ext_{int(time.time() * 1000)}.pt"
        try:
            decoded = base64.b64decode(req.delta_base64)
            with open(delta_path, "wb") as f:
                f.write(decoded)
            db.store_federated_delta(req.user_id, round_num, str(delta_path))
            check_and_auto_aggregate()
            return {"round": round_num, "status": "contributed", "contributors": fl_state["pending_count"] + 1}
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Error decoding delta: {e}")
    else:
        # Auto-compute from in-memory model
        model = _get_or_create_model(req.user_id)
        delta_path = compute_weight_delta(model, round_num)
        if delta_path:
            db.store_federated_delta(req.user_id, round_num, delta_path)
            check_and_auto_aggregate()
            return {"round": round_num, "status": "contributed", "contributors": fl_state["pending_count"] + 1}
        else:
            return {"round": round_num, "status": "no_delta", "reason": "Mismatched weight shapes"}


@app.post("/api/global/federated/aggregate")
async def fl_aggregate():
    """
    Trigger Federated Averaging: aggregate all pending deltas
    and apply to the global model.

    Returns:
        dict with number of deltas aggregated and new round number
    """
    num = apply_aggregated_delta()
    if num > 0:
        fl_status = get_fl_status()
        return {
            "aggregated": num,
            "new_round": fl_status["current_round"],
            "status": "success",
        }
    else:
        return {"aggregated": 0, "status": "no_pending_deltas"}


@app.get("/api/global/federated/status")
async def fl_status():
    """
    Get the current Federated Learning status.

    Returns:
        dict with current_round, pending_deltas, last_aggregated_at,
        auto thresholds, and list of contributors for the current round.
    """
    status = get_fl_status()
    # Add contributors for the current round
    status["contributors"] = db.get_round_contributors(status["current_round"])
    return status


@app.get("/fl-dashboard")
async def fl_dashboard_page():
    """Serve the FL Dashboard HTML page."""
    # Try mount path first, then local path
    for base in [Path("/app/static"), Path(__file__).parent.parent / "frontend"]:
        dash_path = base / "fl-dashboard.html"
        if dash_path.exists():
            return FileResponse(str(dash_path))
    raise HTTPException(status_code=404, detail="Dashboard page not found")


@app.get("/decentralized-dashboard")
async def decentralized_dashboard_page():
    """
    Serve the Decentralized Dashboard HTML page.

    Shows IPFS health, P2P network status, IPFS pinned data,
    global statistics, and peer nodes.
    """
    for base in [Path("/app/static"), Path(__file__).parent.parent / "frontend"]:
        dash_path = base / "decentralized-dashboard.html"
        if dash_path.exists():
            return FileResponse(str(dash_path))
    raise HTTPException(status_code=404, detail="Dashboard page not found")


@app.get("/api/global/checkpoint")
async def download_global_checkpoint():
    """
    Download the global checkpoint file directly.

    This lets other Are nodes and external tools obtain the
    global model checkpoint over plain HTTP, complementing
    the IPFS distribution method.

    Returns:
        The global_checkpoint.pt file as a downloadable binary.
        Returns 404 if the checkpoint hasn't been created yet.
    """
    ensure_global_model()

    if not GLOBAL_CHECKPOINT_PATH.exists():
        raise HTTPException(status_code=404, detail="Checkpoint global aún no creado")

    return FileResponse(
        path=str(GLOBAL_CHECKPOINT_PATH),
        filename="global_checkpoint.pt",
        media_type="application/octet-stream",
        headers={
            "X-Checkpoint-Vocab-Size": str(get_global_vocab_size()),
            "X-Checkpoint-File-Size-KB": str(round(GLOBAL_CHECKPOINT_PATH.stat().st_size / 1024, 1)),
        },
    )


# ── P2P Discovery endpoints ──

class P2PRegisterRequest(BaseModel):
    node_id: str
    name: str
    host: str
    api_port: int = 80
    version: str = "0.3.0"


@app.get("/api/p2p/status")
async def p2p_network_status():
    """Get the P2P network status."""
    if not p2p_discovery:
        return {"enabled": False, "message": "P2P Discovery module not available"}
    status = p2p_discovery.get_network_status()
    status["enabled"] = True
    status["ipfs_health"] = _ipfs_health()
    return status


@app.post("/api/p2p/register")
async def p2p_register(req: P2PRegisterRequest):
    """
    Register a peer Are node.

    This is how Are nodes discover each other. When a node
    calls this endpoint, it gets registered in our local peer
    database and we share our info back.
    """
    if not p2p_discovery:
        raise HTTPException(status_code=503, detail="P2P Discovery module not available")

    # Register the peer
    registered = db.register_peer(
        node_id=req.node_id,
        name=req.name,
        host=req.host,
        api_port=req.api_port,
        metadata={"version": req.version},
    )

    if registered:
        print(f"📡 Nuevo peer registrado: {req.name}@{req.host}:{req.api_port}")

    # Return our node info so they can register us too
    return {
        "status": "registered" if registered else "already_known",
        "our_node": {
            "node_id": p2p_discovery.get_node_id(),
            "name": p2p_discovery.NODE_NAME,
            "host": p2p_discovery.NODE_HOST,
            "api_port": p2p_discovery.API_PORT,
            "version": "0.3.0",
        },
        "known_peers": len(db.get_active_peers()),
    }


@app.get("/api/p2p/peers")
async def p2p_list_peers():
    """List all known peer Are nodes."""
    if not p2p_discovery:
        return {"peers": [], "enabled": False}

    # First, try to discover peers from DHT
    dht_peers = []
    try:
        dht_peers = p2p_discovery.discover_peers_from_dht()
    except Exception:
        pass

    # Then get local peer database
    local_peers = db.get_active_peers()

    return {
        "peers": [
            {
                "node_id": p.get("node_id", p.get("id", "?"))[:12] + "...",
                "name": p.get("name", "unknown"),
                "host": p.get("host", "?"),
                "api_port": p.get("api_port", 80),
                "last_seen": p.get("last_seen"),
                "is_active": bool(p.get("is_active")),
            }
            for p in local_peers
            if p.get("node_id") != p2p_discovery.get_node_id() and p.get("host")
        ],
        "dht_discovered": len(dht_peers),
        "total_peers": len([p for p in local_peers if p.get("is_active")]),
    }


@app.post("/api/p2p/heartbeat")
async def p2p_heartbeat():
    """Receive a heartbeat from a peer."""
    # Simple acknowledgment — the peer's heartbeat confirms they're alive
    return {"status": "alive", "timestamp": time.time()}


@app.post("/api/p2p/publish")
async def p2p_publish():
    """
    Publish this node to the IPFS DHT for peer discovery.

    Returns:
        dict with publish status and any discovered peers
    """
    if not p2p_discovery:
        raise HTTPException(status_code=503, detail="P2P Discovery module not available")

    cid = p2p_discovery.publish_to_dht()
    return {
        "published": cid is not None,
        "cid": cid,
        "node_id": p2p_discovery.get_node_id(),
        "message": "Nodo publicado en IPFS DHT" if cid else "IPFS no disponible",
    }


@app.post("/api/p2p/sync-checkpoint")
async def p2p_sync_checkpoint(host: str = Query(...), port: int = Query(80)):
    """
    Sync the global checkpoint from a peer node.

    Downloads the latest checkpoint from another Are node
    to keep our global knowledge up to date.

    Args:
        host: Peer hostname or IP
        port: Peer API port (default: 80)
    """
    if not p2p_discovery:
        raise HTTPException(status_code=503, detail="P2P Discovery module not available")

    result = p2p_discovery.sync_checkpoint_from_peer(host, port)
    if result:
        return {
            "status": "synced",
            "source": f"{host}:{port}",
            "method": result,
            "message": "Checkpoint sincronizado exitosamente",
        }
    else:
        return {
            "status": "failed",
            "source": f"{host}:{port}",
            "message": "No se pudo sincronizar el checkpoint",
        }


@app.get("/api/p2p/discover-dht")
async def p2p_discover_dht():
    """
    Discover Are nodes from the IPFS DHT.

    Queries the IPFS DHT for peers advertising under the
    /are/peers/ namespace.
    """
    if not p2p_discovery:
        return {"peers": [], "enabled": False}

    peers = p2p_discovery.discover_peers_from_dht()
    return {
        "discovered": len(peers),
        "peers": peers,
    }


# ── IPFS Persistence endpoints ──

@app.post("/api/ipfs/sync")
async def ipfs_sync():
    """
    Sync all local data to IPFS.

    Publishes the global checkpoint, user checkpoints,
    and node identity to IPFS for decentralized access.
    """
    if not ipfs_persistence:
        raise HTTPException(status_code=503, detail="IPFS Persistence module not available")

    if not _ipfs_health():
        return {"status": "error", "message": "IPFS daemon no disponible"}

    try:
        ipfs_persistence.sync_all_to_ipfs()
        return {
            "status": "synced",
            "message": "Datos sincronizados a IPFS",
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.get("/api/ipfs/data")
async def ipfs_data():
    """Get a comprehensive view of all data stored on IPFS."""
    if not ipfs_persistence:
        return {"pins": [], "total_pins": 0}

    data = ipfs_persistence.get_all_ipfs_data()
    data["ipfs_healthy"] = _ipfs_health()
    return data


@app.post("/api/ipfs/publish-checkpoint/{user_id}")
async def ipfs_publish_user_checkpoint(user_id: str):
    """
    Publish a specific user's checkpoint to IPFS.

    This allows the user to restore their Are from any node
    by using their seed phrase.
    """
    if not ipfs_persistence:
        raise HTTPException(status_code=503, detail="IPFS Persistence module not available")

    if not _ipfs_health():
        return {"status": "error", "message": "IPFS daemon no disponible"}

    checkpoint_path = CHECKPOINTS_DIR / f"{user_id}.pt"
    if not checkpoint_path.exists():
        raise HTTPException(status_code=404, detail="Checkpoint de usuario no encontrado")

    cid = ipfs_persistence.publish_user_checkpoint(user_id, str(checkpoint_path))
    if cid:
        return {"status": "published", "cid": cid, "user_id": user_id[:8] + "..."}
    return {"status": "error", "message": "Error publicando checkpoint"}


@app.post("/api/ipfs/restore-user/{user_id}")
async def ipfs_restore_user(user_id: str, cid: str = Query(..., description="IPFS CID of the user checkpoint")):
    """
    Restore a user's checkpoint from IPFS.

    If you've moved to a new Are node, you can restore
    your personal Are by providing the CID of your checkpoint.
    """
    if not ipfs_persistence:
        raise HTTPException(status_code=503, detail="IPFS Persistence module not available")

    success = ipfs_persistence.restore_user_from_ipfs(user_id, cid)
    if success:
        # 🔄 Invalidate in-memory model cache so checkpoint is loaded fresh
        if user_id in _models:
            del _models[user_id]
            print(f"  🔄 Cache de modelo invalidado para usuario {user_id[:8]}")
        return {"status": "restored", "message": "Checkpoint restaurado desde IPFS"}
    return {"status": "error", "message": "Error restaurando checkpoint desde IPFS"}


@app.get("/api/ipfs/health")
async def ipfs_health_check():
    """Check IPFS daemon health and connectivity."""
    healthy = _ipfs_health()
    status = "connected" if healthy else "disconnected"
    info = {}
    if healthy:
        try:
            import requests as req
            from .ipfs_knowledge import IPFS_API_URL
            resp = req.post(f"{IPFS_API_URL}/id", timeout=5)
            if resp.status_code == 200:
                id_data = resp.json()
                info["peer_id"] = id_data.get("ID", "")[:20] + "..."
                info["agent"] = id_data.get("AgentVersion", "")
        except Exception:
            pass

    return {
        "healthy": healthy,
        "status": status,
        "info": info,
        "api_url": os.environ.get("IPFS_API_URL", "http://127.0.0.1:5001/api/v0"),
    }


@app.get("/api/background/status")
async def background_status():
    """
    Get the status of background periodic tasks.

    Shows when each task last ran and how many times it has run.
    """
    now = time.time()

    def hours_ago(ts):
        if not ts:
            return None
        return round((now - ts) / 3600, 1)

    def mins_ago(ts):
        if not ts:
            return None
        return round((now - ts) / 60, 1)

    return {
        "running": _background_status["running"],
        "p2p_publish": {
            "interval_hours": P2P_PUBLISH_INTERVAL_HOURS,
            "last_run": _background_status["last_p2p_publish"],
            "hours_since": hours_ago(_background_status["last_p2p_publish"]),
            "total_runs": _background_status["publish_count"],
        },
        "heartbeat": {
            "interval_minutes": P2P_HEARTBEAT_INTERVAL_MINUTES,
            "last_run": _background_status["last_heartbeat"],
            "minutes_since": mins_ago(_background_status["last_heartbeat"]),
            "total_runs": _background_status["heartbeat_count"],
        },
        "ipfs_sync": {
            "interval_hours": IPFS_SYNC_INTERVAL_HOURS,
            "last_run": _background_status["last_ipfs_sync"],
            "hours_since": hours_ago(_background_status["last_ipfs_sync"]),
            "total_runs": _background_status["sync_count"],
        },
    }
