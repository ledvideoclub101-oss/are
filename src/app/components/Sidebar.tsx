import { useState } from "react";
import {
  MessageSquare,
  Plus,
  Search,
  Settings,
  Trash2,
  ChevronDown,
  Sparkles,
  Clock,
  Star,
} from "lucide-react";
import { motion, AnimatePresence } from "motion/react";

interface Conversation {
  id: string;
  title: string;
  preview: string;
  time: string;
  starred?: boolean;
}

interface SidebarProps {
  activeConversationId: string;
  onSelectConversation: (id: string) => void;
  onNewConversation: () => void;
}

const conversations: Conversation[] = [
  { id: "1", title: "Estrategia de marketing Q3", preview: "Necesito ideas para...", time: "Ahora", starred: true },
  { id: "2", title: "Análisis de código Python", preview: "Optimiza esta función...", time: "2h" },
  { id: "3", title: "Plan de viaje a Japón", preview: "Quiero ir en octubre...", time: "Ayer" },
  { id: "4", title: "Redacción de correo formal", preview: "Escríbeme un email...", time: "Ayer" },
  { id: "5", title: "Recetas veganas saludables", preview: "Dame 5 ideas de cena...", time: "Lun" },
  { id: "6", title: "Explicación de IA generativa", preview: "¿Cómo funcionan los...", time: "Dom" },
  { id: "7", title: "Contrato de arrendamiento", preview: "Revisa este contrato...", time: "Sáb" },
];

export function Sidebar({ activeConversationId, onSelectConversation, onNewConversation }: SidebarProps) {
  const [searchQuery, setSearchQuery] = useState("");
  const [showRecent, setShowRecent] = useState(true);
  const [showStarred, setShowStarred] = useState(true);

  const filtered = conversations.filter(
    (c) =>
      c.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      c.preview.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const starred = filtered.filter((c) => c.starred);
  const recent = filtered.filter((c) => !c.starred);

  return (
    <aside
      className="flex flex-col h-full"
      style={{ background: "var(--sidebar)", borderRight: "1px solid var(--sidebar-border)" }}
    >
      {/* Logo */}
      <div className="flex items-center gap-2 px-4 py-5">
        <div
          className="w-8 h-8 rounded-lg flex items-center justify-center"
          style={{ background: "linear-gradient(135deg, #7c6bf0, #a78bf5)" }}
        >
          <Sparkles size={16} color="#fff" />
        </div>
        <span style={{ color: "var(--sidebar-foreground)", letterSpacing: "-0.02em" }}>
          Aria AI
        </span>
      </div>

      {/* New chat button */}
      <div className="px-3 mb-4">
        <button
          onClick={onNewConversation}
          className="w-full flex items-center gap-2 px-3 py-2.5 rounded-lg transition-all duration-200 cursor-pointer"
          style={{
            background: "var(--primary)",
            color: "var(--primary-foreground)",
          }}
        >
          <Plus size={16} />
          <span className="text-sm">Nueva conversación</span>
        </button>
      </div>

      {/* Search */}
      <div className="px-3 mb-4">
        <div
          className="flex items-center gap-2 px-3 py-2 rounded-lg"
          style={{ background: "var(--sidebar-accent)" }}
        >
          <Search size={14} style={{ color: "var(--muted-foreground)" }} />
          <input
            type="text"
            placeholder="Buscar conversaciones..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="bg-transparent border-none outline-none w-full text-sm"
            style={{ color: "var(--sidebar-foreground)" }}
          />
        </div>
      </div>

      {/* Conversation list */}
      <div className="flex-1 overflow-y-auto px-3 space-y-1 pb-4" style={{ scrollbarWidth: "none" }}>
        {/* Starred */}
        {starred.length > 0 && (
          <div className="mb-2">
            <button
              onClick={() => setShowStarred(!showStarred)}
              className="flex items-center gap-1.5 w-full px-2 py-1 rounded cursor-pointer"
              style={{ color: "var(--muted-foreground)" }}
            >
              <Star size={11} />
              <span className="text-xs uppercase tracking-widest">Destacados</span>
              <ChevronDown
                size={11}
                className="ml-auto transition-transform"
                style={{ transform: showStarred ? "rotate(0deg)" : "rotate(-90deg)" }}
              />
            </button>
            <AnimatePresence>
              {showStarred && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: "auto" }}
                  exit={{ opacity: 0, height: 0 }}
                  className="mt-1 space-y-0.5"
                >
                  {starred.map((c) => (
                    <ConversationItem
                      key={c.id}
                      conversation={c}
                      active={c.id === activeConversationId}
                      onClick={() => onSelectConversation(c.id)}
                    />
                  ))}
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        )}

        {/* Recent */}
        {recent.length > 0 && (
          <div>
            <button
              onClick={() => setShowRecent(!showRecent)}
              className="flex items-center gap-1.5 w-full px-2 py-1 rounded cursor-pointer"
              style={{ color: "var(--muted-foreground)" }}
            >
              <Clock size={11} />
              <span className="text-xs uppercase tracking-widest">Recientes</span>
              <ChevronDown
                size={11}
                className="ml-auto transition-transform"
                style={{ transform: showRecent ? "rotate(0deg)" : "rotate(-90deg)" }}
              />
            </button>
            <AnimatePresence>
              {showRecent && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: "auto" }}
                  exit={{ opacity: 0, height: 0 }}
                  className="mt-1 space-y-0.5"
                >
                  {recent.map((c) => (
                    <ConversationItem
                      key={c.id}
                      conversation={c}
                      active={c.id === activeConversationId}
                      onClick={() => onSelectConversation(c.id)}
                    />
                  ))}
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        )}
      </div>

      {/* Bottom actions */}
      <div
        className="px-3 py-4 space-y-1"
        style={{ borderTop: "1px solid var(--sidebar-border)" }}
      >
        <button
          className="flex items-center gap-2.5 w-full px-3 py-2 rounded-lg text-sm transition-all duration-150 cursor-pointer"
          style={{ color: "var(--muted-foreground)" }}
          onMouseEnter={(e) => {
            (e.currentTarget as HTMLButtonElement).style.background = "var(--sidebar-accent)";
            (e.currentTarget as HTMLButtonElement).style.color = "var(--sidebar-foreground)";
          }}
          onMouseLeave={(e) => {
            (e.currentTarget as HTMLButtonElement).style.background = "transparent";
            (e.currentTarget as HTMLButtonElement).style.color = "var(--muted-foreground)";
          }}
        >
          <Settings size={15} />
          Configuración
        </button>

        {/* User profile */}
        <div
          className="flex items-center gap-3 px-3 py-2 rounded-lg mt-2"
          style={{ background: "var(--sidebar-accent)" }}
        >
          <div
            className="w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0"
            style={{ background: "linear-gradient(135deg, #7c6bf0, #a78bf5)" }}
          >
            <span className="text-xs text-white">AL</span>
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm truncate" style={{ color: "var(--sidebar-foreground)" }}>
              Alejandro López
            </p>
            <p className="text-xs truncate" style={{ color: "var(--muted-foreground)" }}>
              Plan Pro
            </p>
          </div>
        </div>
      </div>
    </aside>
  );
}

function ConversationItem({
  conversation,
  active,
  onClick,
}: {
  conversation: Conversation;
  active: boolean;
  onClick: () => void;
}) {
  const [hovered, setHovered] = useState(false);

  return (
    <button
      onClick={onClick}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      className="w-full flex items-start gap-2 px-3 py-2.5 rounded-lg text-left transition-all duration-150 cursor-pointer group relative"
      style={{
        background: active
          ? "var(--sidebar-accent)"
          : hovered
          ? "rgba(255,255,255,0.04)"
          : "transparent",
      }}
    >
      {active && (
        <div
          className="absolute left-0 top-1/2 -translate-y-1/2 w-0.5 h-4 rounded-full"
          style={{ background: "var(--primary)" }}
        />
      )}
      <MessageSquare
        size={14}
        className="mt-0.5 flex-shrink-0"
        style={{ color: active ? "var(--primary)" : "var(--muted-foreground)" }}
      />
      <div className="flex-1 min-w-0">
        <p
          className="text-sm truncate"
          style={{ color: active ? "var(--sidebar-foreground)" : "var(--sidebar-foreground)", opacity: active ? 1 : 0.75 }}
        >
          {conversation.title}
        </p>
        <p className="text-xs truncate mt-0.5" style={{ color: "var(--muted-foreground)" }}>
          {conversation.time} · {conversation.preview}
        </p>
      </div>
      {hovered && (
        <Trash2
          size={13}
          className="flex-shrink-0 mt-0.5 opacity-0 group-hover:opacity-100 transition-opacity"
          style={{ color: "var(--muted-foreground)" }}
        />
      )}
    </button>
  );
}
