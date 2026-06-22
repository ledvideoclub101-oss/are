/**
 * API service for the Are AI Baby.
 * Connects the frontend to the FastAPI backend.
 */

// Use relative URLs (empty string) so API calls go to the same host serving the frontend.
// For development, override with VITE_API_URL=http://localhost:8000
const API_BASE = import.meta.env.VITE_API_URL || "";

interface ApiResponse<T> {
  data?: T;
  error?: string;
}

async function request<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<ApiResponse<T>> {
  try {
    const res = await fetch(`${API_BASE}${endpoint}`, {
      headers: {
        "Content-Type": "application/json",
        ...options.headers,
      },
      ...options,
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: "Error desconocido" }));
      return { error: err.detail || `Error ${res.status}` };
    }

    const data = await res.json();
    return { data };
  } catch (err) {
    return { error: err instanceof Error ? err.message : "Error de conexión" };
  }
}

// ── Auth API ──

export interface CreateUserResult {
  user_id: string;
  phrase: string;
  short_id: string;
  seed: number;
}

export interface LoginResult {
  user_id: string;
  short_id: string;
  exists: boolean;
}

export async function createUser(phrase?: string, phraseLength: number = 12) {
  return request<CreateUserResult>("/api/auth/create", {
    method: "POST",
    body: JSON.stringify({ phrase, phrase_length: phraseLength }),
  });
}

export async function loginUser(phrase: string) {
  return request<LoginResult>("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ phrase }),
  });
}

// ── Phrase API ──

export interface GeneratePhraseResult {
  phrase: string;
  short_id: string;
  seed: number;
  word_count: number;
}

export async function generatePhrase(length: number = 12) {
  return request<GeneratePhraseResult>(
    `/api/model/generate-phrase?length=${length}`
  );
}

// ── Conversation API ──

export interface Conversation {
  id: string;
  user_id: string;
  title: string;
  created_at: number;
  updated_at: number;
  preview?: string;
}

export interface Message {
  id: string;
  conversation_id: string;
  role: "user" | "assistant";
  content: string;
  created_at: number;
  training_loss?: number;
  training_accuracy?: number;
}

export async function createConversation(userId: string, title: string = "Nueva conversación") {
  return request<{ conversation_id: string; title: string }>("/api/conversations/new", {
    method: "POST",
    body: JSON.stringify({ user_id: userId, title }),
  });
}

export async function listConversations(userId: string) {
  return request<{ conversations: Conversation[] }>(
    `/api/conversations/${userId}`
  );
}

export async function getMessages(conversationId: string) {
  return request<{ messages: Message[] }>(
    `/api/conversation/${conversationId}/messages`
  );
}

// ── Chat API ──

export interface ChatResult {
  message_id: string;
  response: string;
  training_loss: number;
  training_accuracy: number;
  vocab_size: number;
  total_interactions: number;
}

export async function sendMessage(
  userId: string,
  conversationId: string,
  message: string
) {
  return request<ChatResult>("/api/chat/send", {
    method: "POST",
    body: JSON.stringify({
      user_id: userId,
      conversation_id: conversationId,
      message,
    }),
  });
}

// ── Stats API ──

export interface StatsResult {
  vocab_size: number;
  total_params: number;
  total_interactions: number;
  total_conversations: number;
  total_messages: number;
}

export async function getStats(userId: string) {
  return request<StatsResult>(`/api/stats/${userId}`);
}

export async function getGlobalStats() {
  return request<{
    total_users: number;
    total_conversations: number;
    total_messages: number;
  }>("/api/global-stats");
}
