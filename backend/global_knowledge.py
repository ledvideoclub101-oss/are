"""
Global Knowledge — Checkpoint Hereditario.

Cada usuario tiene su propio Are (su "nodo") con personalidad única basada
en su seed phrase. Pero cuando un usuario aprende una palabra nueva, esa
palabra se sincroniza con un **checkpoint global**. Todos los bebés nuevos
nacen con todo el vocabulario que la comunidad ha aprendido.

Flujo:
1. 🧠 Usuario enseña "computadora" → su modelo aprende la palabra
2. 🌍 La palabra se sincroniza al checkpoint global
3. 👶 Nuevo usuario nace → hereda TODAS las palabras del checkpoint global
4. 🔄 Usuarios existentes → pueden "jalar" vocabulario nuevo global
"""

import os
import time
import torch
from pathlib import Path
from typing import Optional
from .model import BebeRNN, BASE_PHRASES
from . import database as db


GLOBAL_CHECKPOINT_DIR = Path(__file__).parent / "data" / "global"
GLOBAL_CHECKPOINT_PATH = GLOBAL_CHECKPOINT_DIR / "global_checkpoint.pt"

# ── Federated Learning deltas directory ──
FL_DELTAS_DIR = Path(__file__).parent / "data" / "federated"
try:
    FL_DELTAS_DIR.mkdir(parents=True, exist_ok=True)
except Exception:
    pass

# ── Auto-aggregation thresholds ──
# Trigger FedAvg automatically when either condition is met:
#   • MIN_DELTAS: enough contributions have accumulated
#   • MAX_HOURS: enough time has passed since last aggregation
FL_AUTO_MIN_DELTAS = int(os.environ.get("FL_AUTO_MIN_DELTAS", "5"))
FL_AUTO_MAX_HOURS = int(os.environ.get("FL_AUTO_MAX_HOURS", "24"))

# ── IPFS publishing (optional, graceful degradation if unavailable) ──
try:
    from .ipfs_knowledge import publish_global_checkpoint
except ImportError:
    def publish_global_checkpoint():
        return None


def _overlapping_state_dict(user_model: BebeRNN, global_model: BebeRNN) -> set[str]:
    """
    Returns the set of state_dict key names that have the same tensor shape
    in both models. This handles the case where vocab sizes differ.
    """
    user_sd = user_model.state_dict()
    global_sd = global_model.state_dict()
    overlap = set()
    for key in user_sd:
        if key in global_sd and user_sd[key].shape == global_sd[key].shape:
            overlap.add(key)
    return overlap


def compute_weight_delta(user_model: BebeRNN, round_num: int) -> Optional[str]:
    """
    Compute weight delta: user_weights - global_weights.
    Only computes for overlapping parameters (vocab-dependent layers may differ).

    The delta is saved to disk as a .pt file and the path is returned.

    Args:
        user_model: the user's personal BebeRNN after training
        round_num: current FL round

    Returns:
        Path to the saved delta file, or None if error
    """
    try:
        global_model = get_global_model()
        user_sd = user_model.state_dict()
        global_sd = global_model.state_dict()

        overlapping = _overlapping_state_dict(user_model, global_model)
        if not overlapping:
            return None

        delta = {}
        for key in overlapping:
            delta[key] = user_sd[key] - global_sd[key]

        # Save delta to disk
        round_dir = FL_DELTAS_DIR / f"round_{round_num}"
        round_dir.mkdir(parents=True, exist_ok=True)

        # Use a timestamp to avoid filename collisions
        ts = int(time.time() * 1000)
        delta_path = round_dir / f"delta_{ts}.pt"
        torch.save(delta, str(delta_path))

        return str(delta_path)

    except Exception as e:
        print(f"⚠️  Error computing weight delta: {e}")
        return None


def apply_aggregated_delta() -> int:
    """
    Federated Averaging (FedAvg): aggregate all pending weight deltas
    and apply the average to the global model.

    Steps:
    1. Get all pending delta paths for the current round
    2. Average them element-wise
    3. Apply the averaged delta to the global model
    4. Save the updated global checkpoint
    5. Advance to next FL round

    Returns:
        Number of deltas aggregated, or 0 if none pending
    """
    fl_state = db.get_fl_state()
    round_num = fl_state["current_round"]
    delta_paths = db.get_pending_delta_paths(round_num)

    if not delta_paths:
        return 0

    try:
        # Load global model
        global_model = get_global_model()
        global_sd = global_model.state_dict()

        # Compute the sum of all deltas
        delta_sum = {}
        num_deltas = 0

        for path_str in delta_paths:
            d_path = Path(path_str)
            if not d_path.exists():
                continue
            try:
                delta = torch.load(str(d_path), map_location="cpu")
                for key, tensor in delta.items():
                    if key in global_sd:
                        if key not in delta_sum:
                            delta_sum[key] = tensor.clone()
                        else:
                            delta_sum[key] += tensor
                num_deltas += 1
            except Exception as e:
                print(f"⚠️  Error loading delta {d_path.name}: {e}")

        if num_deltas == 0:
            # Clean up empty round
            db.clear_round_deltas(round_num)
            return 0

        # Average the deltas (divide sum by N)
        avg_delta = {}
        for key in delta_sum:
            avg_delta[key] = delta_sum[key] / num_deltas

        # Apply to global model weights
        with torch.no_grad():
            for key in avg_delta:
                if key in global_sd:
                    global_sd[key] += avg_delta[key]

        global_model.load_state_dict(global_sd, strict=False)
        global_model.save_checkpoint(str(GLOBAL_CHECKPOINT_PATH))

        # Publish updated checkpoint to IPFS
        cid = publish_global_checkpoint()
        if cid:
            print(f"   🌐 Checkpoint actualizado publicado en IPFS: {cid[:12]}...")

        # Clean up delta files
        for path_str in delta_paths:
            try:
                Path(path_str).unlink(missing_ok=True)
            except Exception:
                pass

        # Clear round and advance
        db.clear_round_deltas(round_num)

        print(f"🧬 Federated Averaging complete: {num_deltas} deltas → round {round_num + 1}")
        return num_deltas

    except Exception as e:
        print(f"⚠️  Error in federated aggregation: {e}")
        return 0


def get_fl_status() -> dict:
    """Get current Federated Learning status."""
    fl_state = db.get_fl_state()
    now = time.time()
    last_agg = fl_state.get("last_aggregated_at")
    hours_since = (now - last_agg) / 3600 if last_agg else None
    return {
        "current_round": fl_state["current_round"],
        "pending_deltas": fl_state["pending_count"],
        "last_aggregated_at": last_agg,
        "hours_since_last_aggregation": round(hours_since, 1) if hours_since is not None else None,
        "auto_min_deltas": FL_AUTO_MIN_DELTAS,
        "auto_max_hours": FL_AUTO_MAX_HOURS,
    }


def check_and_auto_aggregate() -> bool:
    """
    Check if auto-aggregation conditions are met and aggregate if so.

    Two triggers (OR):
    1. Pending deltas >= FL_AUTO_MIN_DELTAS
    2. Hours since last aggregation >= FL_AUTO_MAX_HOURS

    Returns:
        True if aggregation was triggered, False otherwise
    """
    fl_state = db.get_fl_state()
    pending = fl_state["pending_count"]
    last_agg = fl_state.get("last_aggregated_at")

    # Trigger 1: enough contributions accumulated
    if pending >= FL_AUTO_MIN_DELTAS:
        print(f"⚡ Auto-aggregating: {pending} >= {FL_AUTO_MIN_DELTAS} deltas")
        n = apply_aggregated_delta()
        if n > 0:
            return True
        return False

    # Trigger 2: enough time passed since last aggregation
    if last_agg is not None:
        hours_since = (time.time() - last_agg) / 3600
        if hours_since >= FL_AUTO_MAX_HOURS and pending > 0:
            print(f"⏰ Auto-aggregating: {hours_since:.1f}h >= {FL_AUTO_MAX_HOURS}h ({pending} deltas)")
            n = apply_aggregated_delta()
            if n > 0:
                return True
    elif pending > 0:
        # Never aggregated but have pending deltas — trigger
        print(f"⚡ Auto-aggregating: first aggregation ({pending} deltas)")
        n = apply_aggregated_delta()
        if n > 0:
            return True

    return False


def ensure_global_model():
    """Create the global model on first run if it doesn't exist."""
    if not GLOBAL_CHECKPOINT_PATH.exists():
        GLOBAL_CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)
        model = BebeRNN()
        model.seed_base_knowledge(epochs=5)
        model.save_checkpoint(str(GLOBAL_CHECKPOINT_PATH))
        print(f"🌍 Checkpoint global creado: {GLOBAL_CHECKPOINT_PATH}")
        print(f"   Vocabulario inicial: {model.vocabulary_size()} palabras")


def get_global_model() -> BebeRNN:
    """Load (or create) the global model checkpoint."""
    ensure_global_model()
    model = BebeRNN()
    model.load_checkpoint(str(GLOBAL_CHECKPOINT_PATH))
    return model


def get_global_vocab_size() -> int:
    """Get the vocabulary size of the global model."""
    return get_global_model().vocabulary_size()


def sync_user_vocab_to_global(user_model: BebeRNN) -> int:
    """
    Add any new words from a user's model to the global model.

    This is how knowledge propagates across the network — when any user
    teaches their Are a new word, ALL future Ares will know it too.

    Args:
        user_model: the user's personal BebeRNN model

    Returns:
        number of new words added to the global model
    """
    global_model = get_global_model()

    # Find new words this user knows but global doesn't
    user_words = set(user_model.token_to_idx.keys())
    global_words = set(global_model.token_to_idx.keys())
    # Only sync actual vocabulary words (idx >= 4), not special tokens
    new_words = {
        word for word in user_words - global_words
        if user_model.token_to_idx[word] >= 4
    }

    if not new_words:
        return 0  # Nada nuevo que sincronizar

    added = 0
    for word in sorted(new_words):
        if word not in global_model.token_to_idx:
            new_idx = global_model.next_token_id
            global_model.token_to_idx[word] = new_idx
            global_model.idx_to_token[new_idx] = word
            global_model.next_token_id += 1
            global_model._expand_vocab()
            added += 1

    # Give the global model a light training pass on new words
    # so it learns basic context for each one
    if added > 0:
        for word in sorted(new_words):
            global_model.train_on_text(word, epochs=1, lr=0.005)

    global_model.save_checkpoint(str(GLOBAL_CHECKPOINT_PATH))

    # 🌍 Publish to IPFS (distributed checkpoint)
    if added > 0:
        cid = publish_global_checkpoint()
        if cid:
            print(f"   🌐 Publicado en IPFS: {cid[:12]}...")

    return added


def pull_global_vocab(user_model: BebeRNN) -> int:
    """
    Pull new global vocabulary into an existing user's model.

    This lets existing users benefit from words other users have taught
    their Ares, without losing their personal weights.

    Args:
        user_model: the user's personal BebeRNN model

    Returns:
        number of new words added to the user's model
    """
    global_model = get_global_model()

    global_words = set(global_model.token_to_idx.keys())
    user_words = set(user_model.token_to_idx.keys())
    missing = {
        word for word in global_words - user_words
        if global_model.token_to_idx[word] >= 4
    }

    if not missing:
        return 0

    added = 0
    for word in sorted(missing):
        if word not in user_model.token_to_idx:
            new_idx = user_model.next_token_id
            user_model.token_to_idx[word] = new_idx
            user_model.idx_to_token[new_idx] = word
            user_model.next_token_id += 1
            user_model._expand_vocab()
            added += 1

    return added


def create_model_with_heritage(seed_int: int, language: str = "es") -> BebeRNN:
    """
    Create a new user model that inherits global knowledge.

    Filosofía:
    - La **personalidad** viene del seed (inicialización aleatoria única)
    - El **vocabulario** viene del checkpoint global (palabras que la comunidad ha enseñado)
    - La **capacidad de hablar** viene de BASE_PHRASES (entrenamiento en frases base)

    Así cada Are bebé es único pero nace sabiendo todo lo que la comunidad ha aprendido.

    Args:
        seed_int: deterministic seed from the user's phrase
        language: language code ("es"=Spanish, "en"=English) for base phrases

    Returns:
        BebeRNN model with global vocabulary + seed personality + base knowledge
    """
    ensure_global_model()
    global_model = get_global_model()

    # 1. Create fresh model from seed (unique personality)
    model = BebeRNN()
    model.reset_weights_from_seed(seed_int)

    # 2. Inherit ALL vocabulary from the global model
    #    This gives the newborn access to every word the community has taught
    for word, idx in global_model.token_to_idx.items():
        if idx >= 4:  # Skip special tokens (<PAD>, <UNK>, <BOS>, <EOS>)
            if word not in model.token_to_idx:
                new_idx = model.next_token_id
                model.token_to_idx[word] = new_idx
                model.idx_to_token[new_idx] = word
                model.next_token_id += 1
                model._expand_vocab()

    # 3. Seed base knowledge — teaches speaking fundamentals
    #    Uses the user's language preference for base phrases
    #    More epochs (5) so identity and purpose are well internalized
    model.seed_base_knowledge(epochs=5, language=language)

    return model


def get_global_stats_detailed() -> dict:
    """
    Get detailed stats about the global checkpoint.

    Returns:
        dict with:
        - vocab_size: total vocabulary size
        - vocab_words: sorted list of all words
        - file_size_kb: checkpoint file size in KB
        - exists: whether the checkpoint exists
    """
    if not GLOBAL_CHECKPOINT_PATH.exists():
        return {
            "exists": False,
            "vocab_size": 0,
            "vocab_words": [],
            "file_size_kb": 0,
        }

    try:
        model = get_global_model()
        words = sorted([
            w for w, idx in model.token_to_idx.items()
            if idx >= 4
        ])
        file_size_kb = GLOBAL_CHECKPOINT_PATH.stat().st_size / 1024

        return {
            "exists": True,
            "vocab_size": len(words),
            "vocab_words": words,
            "file_size_kb": round(file_size_kb, 1),
        }
    except Exception as e:
        return {
            "exists": True,
            "error": str(e),
            "vocab_size": 0,
            "vocab_words": [],
            "file_size_kb": 0,
        }
