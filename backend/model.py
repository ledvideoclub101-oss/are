"""
BebeRNN — Tiny Recurrent Neural Network that learns from scratch.
The "brain" of the baby AI. Starts with random weights and learns
from each user interaction. Small enough to train on CPU in real-time.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Optional
from collections import Counter


# ── Base Spanish phrases to seed newborn models ──
BASE_PHRASES_ES = [
    # ── Saludos ──
    "hola como estas",
    "bien gracias y tu",
    "muy bien gracias",
    "que tal todo",
    "todo bien por aqui",
    "me alegro mucho",
    "un gusto conocerte",
    "igualmente mucho gusto",
    "encantada de conocerte",
    "que cuentas hoy",
    "nada nuevo por aqui",
    "cuentame algo interesante",
    # ── Identidad combinada (pregunta + respuesta) ──
    # Estas frases enseñan al modelo a responder preguntas sobre sí mismo
    "como te llamas me llamo are",
    "quien eres soy are tu asistente personal",
    "que eres soy un asistente personal",
    "cual es tu nombre soy are",
    "me llamo are",
    "soy are",
    "soy are tu asistente personal",
    "me llamo are y soy tu asistente",
    "soy un asistente personal",
    "soy tu asistente personal are",
    "puedo ayudarte con lo que necesites",
    "soy are un asistente inteligente",
    # ── Preguntas y respuestas ──
    "te tengo una pregunta",
    "claro dime tu pregunta",
    "no entiendo muy bien",
    "puedes repetir por favor",
    "claro que si",
    "por supuesto",
    "que bonito mensaje",
    "me gusta mucho eso",
    # ── Motivación ──
    "sigue adelante siempre",
    "nunca te rindas",
    "cada dia se aprende algo nuevo",
    "el conocimiento es poder",
    "la practica hace al maestro",
    "poco a poco voy aprendiendo",
    "gracias por enseñarme",
    "es un placer aprender contigo",
    # ── Colores ──
    "el cielo es azul",
    "el sol es amarillo",
    "la hierba es verde",
    "la nieve es blanca",
    "las rosas son rojas",
    "el mar es azul",
    "de que color es el cielo azul",
    "de que color es el sol amarillo",
    # ── Números ──
    "uno dos tres cuatro cinco",
    "seis siete ocho nueve diez",
    "sabes contar uno dos tres",
    "cuenta conmigo uno dos tres",
    "aprende a contar del uno al diez",
    # ── Animales (combinadas: pregunta + respuesta) ──
    "que dice el perro el perro ladra",
    "que dice el gato el gato maulla",
    "que dice la vaca la vaca dice mu",
    "que hace el pajaro el pajaro canta",
    "el perro ladra",
    "el gato maulla",
    "el pajaro canta",
    "el pez nada en el agua",
    "el caballo corre rapido",
    "la vaca dice mu",
    "el leon es el rey de la selva",
    "el elefante es muy grande",
    "el delfin nada en el mar",
    # ── Despedidas ──
    "que tengas un lindo dia",
    "hasta luego fue un placer",
    "nos vemos pronto",
    "cuidate mucho",
    "que te vaya bien",
    "estoy aqui para ayudarte",
    "preguntame lo que quieras",
    "vamos a aprender juntos",
]

# ── Base English phrases ──
BASE_PHRASES_EN = [
    # ── Greetings ──
    "hello how are you",
    "fine thank you",
    "how is it going",
    "nice to meet you",
    "pleasure to meet you",
    "whats up",
    "good morning",
    "good evening",
    "how are you doing",
    "long time no see",
    "great to see you",
    "tell me something interesting",
    # ── Identity (question + answer) ──
    "what is your name my name is are",
    "who are you i am are your personal assistant",
    "what are you i am a personal assistant",
    "my name is are",
    "i am are",
    "i am are your personal assistant",
    "i am a personal assistant",
    "i can help you with anything you need",
    "i am an intelligent assistant",
    "please tell me about yourself",
    "i am here to learn and help",
    # ── Questions ──
    "i have a question for you",
    "sure go ahead",
    "i do not understand",
    "can you repeat that please",
    "of course",
    "that is a great question",
    "i like that very much",
    "can you help me with this",
    # ── Motivation ──
    "keep going never give up",
    "never give up",
    "every day you learn something new",
    "knowledge is power",
    "practice makes perfect",
    "little by little i am learning",
    "thank you for teaching me",
    "it is a pleasure to learn with you",
    # ── Colors ──
    "the sky is blue",
    "the sun is yellow",
    "the grass is green",
    "the snow is white",
    "roses are red",
    "what color is the sky blue",
    "what color is the sun yellow",
    # ── Numbers ──
    "one two three four five",
    "six seven eight nine ten",
    "can you count one two three",
    "count with me one two three",
    "learn to count from one to ten",
    # ── Animals (question + answer) ──
    "what does the dog say the dog barks",
    "what does the cat say the cat meows",
    "what does the cow say the cow says moo",
    "what does the bird say the bird sings",
    "the dog barks",
    "the cat meows",
    "the bird sings",
    "the fish swims in the water",
    "the horse runs fast",
    "the cow says moo",
    "the lion is the king of the jungle",
    "the elephant is very big",
    "the dolphin swims in the sea",
    # ── Farewells ──
    "have a nice day",
    "see you later it was a pleasure",
    "see you soon",
    "take care",
    "goodbye for now",
    "i am here to help you",
    "ask me anything you want",
    "lets learn together",
]

BASE_PHRASES = {
    "es": BASE_PHRASES_ES,
    "en": BASE_PHRASES_EN,
}


class BebeRNN(nn.Module):
    """
    A tiny GRU-based recurrent network.

    Architecture (very small on purpose):
      - Embedding:  vocab_size → embed_dim (32)
      - GRU:        embed_dim → hidden_dim (128)
      - Output:     hidden_dim → vocab_size

    Total parameters: ~50K for vocab=500, hidden=128
    Trains on CPU in <500ms per sentence.
    """

    def __init__(
        self,
        vocab_size: int = 500,
        embed_dim: int = 32,
        hidden_dim: int = 128,
        num_layers: int = 1,
        dropout: float = 0.1,
    ):
        super().__init__()
        self.vocab_size = vocab_size
        self.embed_dim = embed_dim
        self.hidden_dim = hidden_dim

        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=0)
        self.gru = nn.GRU(
            input_size=embed_dim,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0.0,
        )
        self.layer_norm = nn.LayerNorm(hidden_dim)
        self.output = nn.Linear(hidden_dim, vocab_size)

        self._init_weights()
        self.token_to_idx: dict[str, int] = {"<PAD>": 0, "<UNK>": 1, "<BOS>": 2, "<EOS>": 3}
        self.idx_to_token: dict[int, str] = {v: k for k, v in self.token_to_idx.items()}
        self.next_token_id = 4  # Start assigning new tokens from 4

    def _init_weights(self):
        """Initialize weights with a small uniform distribution."""
        for name, param in self.named_parameters():
            if "weight" in name:
                nn.init.uniform_(param, -0.05, 0.05)
            elif "bias" in name:
                nn.init.zeros_(param)

    def reset_weights_from_seed(self, seed: int):
        """Reset ALL weights deterministically from a seed.
        This is what makes the seed phrase create a unique AI personality."""
        torch.manual_seed(seed)
        # Ensure deterministic initialization
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False
        self._init_weights()

    def forward(self, x: torch.Tensor, hidden: Optional[torch.Tensor] = None) -> tuple[torch.Tensor, torch.Tensor]:
        """
        Args:
            x: (batch, seq_len) token indices
            hidden: optional initial hidden state
        Returns:
            logits: (batch, seq_len, vocab_size)
            hidden: (1, batch, hidden_dim)
        """
        emb = self.embedding(x)  # (B, S, E)
        gru_out, hidden = self.gru(emb, hidden)  # (B, S, H), (1, B, H)
        gru_out = self.layer_norm(gru_out)
        logits = self.output(gru_out)  # (B, S, V)
        return logits, hidden

    def tokenize(self, text: str) -> list[int]:
        """Convert text to token indices, adding tokens to vocabulary as needed."""
        if not text or not text.strip():
            return [self.token_to_idx["<BOS>"], self.token_to_idx["<EOS>"]]

        # Simple whitespace + punctuation tokenization
        words = []
        current = ""
        for char in text.lower().strip():
            if char.isalnum() or char in "áéíóúüñ":
                current += char
            else:
                if current:
                    words.append(current)
                    current = ""
                if char.strip():  # punctuation
                    words.append(char)
        if current:
            words.append(current)

        tokens = [self.token_to_idx["<BOS>"]]
        for word in words:
            if word not in self.token_to_idx:
                # Add new word to vocabulary
                idx = self.next_token_id
                self.token_to_idx[word] = idx
                self.idx_to_token[idx] = word
                self.next_token_id += 1
                # Expand embedding and output layers
                self._expand_vocab()
            tokens.append(self.token_to_idx[word])
        tokens.append(self.token_to_idx["<EOS>"])
        return tokens

    def detokenize(self, tokens: list[int]) -> str:
        """Convert token indices back to text."""
        words = []
        for t in tokens:
            if t in self.idx_to_token:
                w = self.idx_to_token[t]
                if w in ("<PAD>", "<UNK>", "<BOS>", "<EOS>"):
                    continue
                words.append(w)
        # Simple spacing heuristic
        text = ""
        for i, w in enumerate(words):
            if i > 0 and w not in ".,;:!?¡¿)-" and words[i-1] not in "(-":
                text += " "
            text += w
        return text

    def _expand_vocab(self):
        """Expand the embedding and output layers when new tokens are added."""
        old_vocab = self.vocab_size
        self.vocab_size = max(self.next_token_id + 1, old_vocab + 1)

        # Expand embedding
        old_embed = self.embedding
        self.embedding = nn.Embedding(self.vocab_size, self.embed_dim, padding_idx=0)
        self.embedding.weight.data[:old_vocab] = old_embed.weight.data
        nn.init.uniform_(self.embedding.weight.data[old_vocab:], -0.05, 0.05)

        # Expand output
        old_output = self.output
        self.output = nn.Linear(self.hidden_dim, self.vocab_size)
        self.output.weight.data[:old_vocab] = old_output.weight.data
        self.output.bias.data[:old_vocab] = old_output.bias.data
        nn.init.uniform_(self.output.weight.data[old_vocab:], -0.05, 0.05)
        nn.init.zeros_(self.output.bias.data[old_vocab:])

    def vocabulary_size(self) -> int:
        """Return the current vocabulary size (excluding special tokens)."""
        return max(0, self.next_token_id - 4)

    def seed_base_knowledge(self, epochs: int = 2, language: str = "es"):
        """
        Pre-train the model on common phrases so it has
        a basic vocabulary and sentence structure from birth.

        This turns a "newborn" that only outputs gibberish into
        a "toddler" that can form simple responses.

        Args:
            epochs: number of training epochs
            language: language code ("es"=Spanish, "en"=English)
        """
        self.train()
        phrases = BASE_PHRASES.get(language, BASE_PHRASES["es"])
        # Tokenize all base phrases to build initial vocabulary
        all_tokens = []
        for phrase in phrases:
            tokens = self.tokenize(phrase)
            if len(tokens) >= 3:
                all_tokens.append(tokens)

        if not all_tokens:
            return

        optimizer = torch.optim.AdamW(self.parameters(), lr=0.005, weight_decay=1e-5)

        for epoch in range(epochs):
            total_loss = 0.0
            for tokens in all_tokens:
                x = torch.tensor([tokens[:-1]], dtype=torch.long)
                y = torch.tensor([tokens[1:]], dtype=torch.long)

                optimizer.zero_grad()
                logits, _ = self(x)
                loss = F.cross_entropy(
                    logits.reshape(-1, self.vocab_size),
                    y.reshape(-1),
                    ignore_index=self.token_to_idx["<PAD>"],
                )
                loss.backward()
                torch.nn.utils.clip_grad_norm_(self.parameters(), max_norm=1.0)
                optimizer.step()
                total_loss += loss.item()

    def ensure_base_knowledge(self, epochs: int = 2, language: str = "es") -> bool:
        """
        Check if the model has base vocabulary and re-seed if missing.

        This is a safeguard for models whose checkpoint got corrupted
        or was saved before seed_base_knowledge() was introduced.

        Args:
            epochs: number of training epochs
            language: language code ("es"=Spanish, "en"=English)

        Returns:
            True if base knowledge was added (model was missing it)
        """
        current_vocab = self.vocabulary_size()
        if current_vocab >= 20:
            return False  # Already has adequate vocabulary

        print(f"🧠 Base knowledge missing (vocab={current_vocab}). Re-seeding with {language}...")
        self.seed_base_knowledge(epochs=epochs, language=language)
        print(f"   Vocab after re-seed: {self.vocabulary_size()}")
        return True

    def generate(
        self,
        prompt: str = "",
        max_length: int = 50,
        temperature: float = 0.9,
        top_k: int = 35,
        repetition_penalty: float = 1.2,
    ) -> str:
        """
        Generate text from a prompt with improved sampling.

        Improvements over basic generation:
        - Filters out UNK tokens
        - Progressive repetition penalty: tokens used multiple times get
          progressively stronger penalties, avoiding loops like "hola hola hola"
        - Frequency penalty: additional suppression for overused tokens
        - Dynamic temperature based on vocabulary size
        - Guarantees minimum response length (10 tokens before EOS)
        - Higher top-k for more diverse candidates

        The quality improves as the model trains more.
        With base seeding, the model can form simple sentences from the start.
        After ~100 interactions, output starts making more sense.
        After ~1000 interactions, output is fairly coherent.
        """
        self.eval()
        with torch.no_grad():
            # Tokenize prompt
            if prompt:
                input_tokens = self.tokenize(prompt)
            else:
                input_tokens = [self.token_to_idx["<BOS>"]]

            generated = input_tokens.copy()
            hidden = None

            # Dynamic temperature: smaller vocab = more randomness needed
            vocab_size = self.vocabulary_size()
            if vocab_size < 20:
                temp = temperature * 1.5
            elif vocab_size < 50:
                temp = temperature * 1.2
            else:
                temp = temperature

            for step in range(max_length):
                x = torch.tensor([[generated[-1]]], dtype=torch.long)
                logits, hidden = self(x, hidden)
                logits = logits[0, -1, :]

                # 🔇 Always block the UNK token (index 1)
                logits[1] = float("-inf")

                # 🔁 Progressive repetition penalty
                # Tokens used multiple times get progressively stronger suppression.
                # This prevents loops like "hola hola hola" while allowing natural reuse.
                token_counts = Counter(generated)
                for t in set(generated):
                    if t >= 4:  # Don't penalize special tokens
                        count = token_counts[t]
                        if count == 1:
                            # First use: mild penalty
                            logits[t] = logits[t] / repetition_penalty
                        else:
                            # Repeated use: progressive penalty grows with count
                            # count=2 → /1.35, count=3 → /1.50, count=4 → /1.65, ...
                            progressive_penalty = repetition_penalty + 0.15 * (count - 1)
                            logits[t] = logits[t] / progressive_penalty

                # Temperature scaling
                logits = logits / temp

                # Top-k filtering: keep only the top K candidates
                if logits.size(0) > top_k:
                    values, _ = torch.topk(logits, top_k)
                    logits[logits < values[-1]] = float("-inf")

                # Sample
                probs = F.softmax(logits, dim=-1)
                next_token = torch.multinomial(probs, 1).item()

                if next_token == self.token_to_idx["<EOS>"] and len(generated) > 10:
                    break
                elif next_token == self.token_to_idx["<EOS>"]:
                    # Too short! Force another token
                    probs[next_token] = 0
                    if probs.sum() > 0:
                        probs = probs / probs.sum()
                        next_token = torch.multinomial(probs, 1).item()
                    else:
                        break

                generated.append(next_token)

        return self.detokenize(generated)

    def train_on_text(
        self,
        text: str,
        epochs: int = 3,
        lr: float = 0.01,
    ) -> dict:
        """
        Train the model on a single text input.
        This is "online learning" — the model learns incrementally.

        Args:
            text: input text to learn from
            epochs: number of training epochs
            lr: learning rate

        Returns:
            dict with training stats
        """
        self.train()
        tokens = self.tokenize(text)
        if len(tokens) < 3:
            return {"loss": 0.0, "tokens": 0, "vocab_size": self.vocabulary_size()}

        x = torch.tensor([tokens[:-1]], dtype=torch.long)
        y = torch.tensor([tokens[1:]], dtype=torch.long)

        optimizer = torch.optim.AdamW(self.parameters(), lr=lr, weight_decay=1e-5)

        total_loss = 0.0
        for epoch in range(epochs):
            optimizer.zero_grad()
            logits, _ = self(x)
            loss = F.cross_entropy(
                logits.reshape(-1, self.vocab_size),
                y.reshape(-1),
                ignore_index=self.token_to_idx["<PAD>"],
            )
            loss.backward()
            torch.nn.utils.clip_grad_norm_(self.parameters(), max_norm=1.0)
            optimizer.step()
            total_loss += loss.item()

        avg_loss = total_loss / epochs
        # Rough accuracy: how often does the model predict the correct next token?
        with torch.no_grad():
            self.eval()
            logits, _ = self(x)
            preds = logits.argmax(dim=-1)
            correct = (preds == y).sum().item()
            total = y.numel()
            accuracy = correct / total if total > 0 else 0

        return {
            "loss": round(avg_loss, 4),
            "tokens": len(tokens),
            "vocab_size": self.vocabulary_size(),
            "accuracy": round(accuracy * 100, 1),
        }

    def get_stats(self) -> dict:
        """Get learning statistics."""
        return {
            "vocab_size": self.vocabulary_size(),
            "total_params": sum(p.numel() for p in self.parameters()),
            "hidden_dim": self.hidden_dim,
            "embed_dim": self.embed_dim,
        }

    def export_to_onnx(self, path: str = "bebe_rnn.onnx"):
        """
        Export the model to ONNX format for inference outside PyTorch.

        NOTE: ONNX requires a fixed graph size. The exported model will
        have the CURRENT vocabulary size frozen. It cannot learn new
        words after export (no _expand_vocab support).

        Args:
            path: output path for the .onnx file

        Returns:
            dict with export info (path, vocab_size, total_params)
        """
        self.eval()

        # Create dummy input with fixed batch=1, seq_len=16
        dummy_input = torch.randint(0, max(4, min(self.vocab_size - 1, 100)), (1, 16), dtype=torch.long)

        # Create dummy hidden state (1, 1, hidden_dim) instead of None
        # so ONNX tracer has a concrete hidden shape
        dummy_hidden = torch.zeros(1, 1, self.hidden_dim)

        # Export with dynamic batch size only (sequence dim is fixed at 16)
        # For variable-length inference, inputs should be padded/truncated to 16.
        torch.onnx.export(
            self,
            (dummy_input, dummy_hidden),
            path,
            input_names=["input_ids", "hidden"],
            output_names=["logits", "hidden_out"],
            dynamic_axes={
                "input_ids": {0: "batch"},
                "logits": {0: "batch"},
                "hidden_out": {0: "num_layers", 2: "batch"},
            },
            opset_version=17,
            verbose=False,
        )

        return {
            "path": path,
            "vocab_size": self.vocab_size,
            "total_params": self.get_stats()["total_params"],
        }

    def save_checkpoint(self, path: str):
        """Save model checkpoint to disk."""
        checkpoint = {
            "model_state_dict": self.state_dict(),
            "token_to_idx": self.token_to_idx,
            "idx_to_token": {str(k): v for k, v in self.idx_to_token.items()},
            "next_token_id": self.next_token_id,
            "vocab_size": self.vocab_size,
            "embed_dim": self.embed_dim,
            "hidden_dim": self.hidden_dim,
        }
        torch.save(checkpoint, path)

    def load_checkpoint(self, path: str):
        """Load model checkpoint from disk, handling vocabulary size changes."""
        checkpoint = torch.load(path, map_location="cpu")
        ckpt_vocab = checkpoint["vocab_size"]

        # If checkpoint has a different vocab size, resize the model to match
        if ckpt_vocab != self.vocab_size:
            old_vocab = self.vocab_size
            self.vocab_size = ckpt_vocab

            # Resize embedding
            old_embed = self.embedding
            self.embedding = nn.Embedding(self.vocab_size, self.embed_dim, padding_idx=0)
            min_vocab = min(old_vocab, ckpt_vocab)
            self.embedding.weight.data[:min_vocab] = old_embed.weight.data[:min_vocab]

            # Resize output
            old_output = self.output
            self.output = nn.Linear(self.hidden_dim, self.vocab_size)
            self.output.weight.data[:min_vocab] = old_output.weight.data[:min_vocab]
            self.output.bias.data[:min_vocab] = old_output.bias.data[:min_vocab]

        # Now load state dict (should match)
        self.load_state_dict(checkpoint["model_state_dict"], strict=False)
        self.token_to_idx = checkpoint["token_to_idx"]
        self.idx_to_token = {int(k): v for k, v in checkpoint["idx_to_token"].items()}
        self.next_token_id = checkpoint["next_token_id"]
        self.vocab_size = ckpt_vocab
        return self
