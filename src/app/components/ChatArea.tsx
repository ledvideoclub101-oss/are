import { useState, useRef, useEffect } from "react";
import {
  Send,
  Sparkles,
  Copy,
  ThumbsUp,
  ThumbsDown,
  RotateCcw,
  Paperclip,
  Mic,
  Globe,
  Code,
  FileText,
  Zap,
  ChevronRight,
} from "lucide-react";
import { motion, AnimatePresence } from "motion/react";

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: string;
}

const INITIAL_MESSAGES: Message[] = [
  {
    id: "m1",
    role: "user",
    content: "Necesito una estrategia de marketing para lanzar mi app de meditación en España. El público objetivo son profesionales de 25-40 años con estrés laboral.",
    timestamp: "14:23",
  },
  {
    id: "m2",
    role: "assistant",
    content: `¡Excelente proyecto! Aquí tienes una estrategia de marketing enfocada para tu app de meditación:

**1. Posicionamiento diferencial**
Enfócate en el mensaje "5 minutos que cambian tu día" — los profesionales valoran el tiempo, así que resalta la eficiencia de la meditación breve sobre la duración extensa.

**2. Canales prioritarios**
- **LinkedIn Ads**: Segmenta por cargo (managers, directivos) y sector (tecnología, finanzas, consultoría). CPM más alto pero mayor intención.
- **Instagram & TikTok**: Contenido de "antes y después" de una semana practicando. Colaboraciones con creadores de productividad y bienestar.
- **Podcast sponsorships**: Shows de productividad y emprendimiento en español tienen audiencias muy alineadas.

**3. Estrategia de contenido**
Crea una serie de "Meditaciones para situaciones reales": antes de una presentación importante, después de una reunión difícil, al terminar el día. Esto genera identificación inmediata.

**4. Lanzamiento en fases**
- Semana 1-2: Beta cerrada con influencers de bienestar y productividad
- Semana 3: PR en medios especializados (expansion.com, emprendedores.es)
- Semana 4: Campaña de pago activa con los aprendizajes de las primeras semanas

¿Quieres que profundice en alguno de estos puntos o que diseñe el presupuesto para los primeros 3 meses?`,
    timestamp: "14:24",
  },
];

const QUICK_ACTIONS = [
  { icon: Code, label: "Escribir código", color: "#7c6bf0" },
  { icon: FileText, label: "Redactar texto", color: "#0ea5e9" },
  { icon: Globe, label: "Traducir", color: "#10b981" },
  { icon: Zap, label: "Resumir", color: "#f59e0b" },
];

const SUGGESTIONS = [
  "¿Cuál es el presupuesto recomendado?",
  "Dame ejemplos de copies para LinkedIn",
  "Compara con otras estrategias similares",
];

interface ChatAreaProps {
  conversationId: string;
}

export function ChatArea({ conversationId }: ChatAreaProps) {
  const [messages, setMessages] = useState<Message[]>(INITIAL_MESSAGES);
  const [input, setInput] = useState("");
  const [isTyping, setIsTyping] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isTyping]);

  useEffect(() => {
    setMessages(INITIAL_MESSAGES);
  }, [conversationId]);

  const handleSend = () => {
    if (!input.trim()) return;

    const userMsg: Message = {
      id: Date.now().toString(),
      role: "user",
      content: input,
      timestamp: new Date().toLocaleTimeString("es", { hour: "2-digit", minute: "2-digit" }),
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setIsTyping(true);

    setTimeout(() => {
      const responses = [
        "Entendido. Basándome en lo que me comentas, te recomendaría enfocarte primero en validar el mensaje con un grupo pequeño antes de escalar el presupuesto. ¿Tienes ya algún usuario beta que haya dado feedback?",
        "Excelente pregunta. Para ese segmento específico, los canales con mejor ROI históricamente han sido LinkedIn (mayor intención de compra) y podcast de productividad. Te puedo detallar métricas esperadas si quieres.",
        "Eso tiene mucho sentido. Una estrategia orgánica primero te permitirá aprender qué mensajes resuenan antes de invertir en paid. ¿Quieres que diseñemos un calendario de contenido para los primeros 30 días?",
      ];
      const assistantMsg: Message = {
        id: (Date.now() + 1).toString(),
        role: "assistant",
        content: responses[Math.floor(Math.random() * responses.length)],
        timestamp: new Date().toLocaleTimeString("es", { hour: "2-digit", minute: "2-digit" }),
      };
      setIsTyping(false);
      setMessages((prev) => [...prev, assistantMsg]);
    }, 1800);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleCopy = (id: string, content: string) => {
    navigator.clipboard.writeText(content);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const handleSuggestion = (s: string) => {
    setInput(s);
    textareaRef.current?.focus();
  };

  return (
    <div className="flex flex-col h-full" style={{ background: "var(--background)" }}>
      {/* Header */}
      <div
        className="flex items-center justify-between px-6 py-4"
        style={{ borderBottom: "1px solid var(--border)" }}
      >
        <div>
          <h2 className="text-sm" style={{ color: "var(--foreground)" }}>
            Estrategia de marketing Q3
          </h2>
          <p className="text-xs mt-0.5" style={{ color: "var(--muted-foreground)" }}>
            {messages.length} mensajes · Hoy, 14:23
          </p>
        </div>
        <div className="flex items-center gap-2">
          {QUICK_ACTIONS.map(({ icon: Icon, label, color }) => (
            <button
              key={label}
              title={label}
              className="p-2 rounded-lg transition-all duration-150 cursor-pointer"
              style={{ color: "var(--muted-foreground)" }}
              onMouseEnter={(e) => {
                (e.currentTarget as HTMLButtonElement).style.background = "var(--secondary)";
                (e.currentTarget as HTMLButtonElement).style.color = color;
              }}
              onMouseLeave={(e) => {
                (e.currentTarget as HTMLButtonElement).style.background = "transparent";
                (e.currentTarget as HTMLButtonElement).style.color = "var(--muted-foreground)";
              }}
            >
              <Icon size={15} />
            </button>
          ))}
        </div>
      </div>

      {/* Messages */}
      <div
        className="flex-1 overflow-y-auto px-6 py-6 space-y-6"
        style={{ scrollbarWidth: "none" }}
      >
        <AnimatePresence initial={false}>
          {messages.map((msg) => (
            <motion.div
              key={msg.id}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.25, ease: "easeOut" }}
              className={`flex gap-3 ${msg.role === "user" ? "flex-row-reverse" : "flex-row"}`}
            >
              {/* Avatar */}
              <div className="flex-shrink-0 mt-1">
                {msg.role === "assistant" ? (
                  <div
                    className="w-8 h-8 rounded-lg flex items-center justify-center"
                    style={{ background: "linear-gradient(135deg, #7c6bf0, #a78bf5)" }}
                  >
                    <Sparkles size={14} color="#fff" />
                  </div>
                ) : (
                  <div
                    className="w-8 h-8 rounded-lg flex items-center justify-center"
                    style={{ background: "var(--secondary)" }}
                  >
                    <span className="text-xs" style={{ color: "var(--muted-foreground)" }}>
                      AL
                    </span>
                  </div>
                )}
              </div>

              {/* Bubble */}
              <div className={`flex flex-col gap-1 max-w-[78%] ${msg.role === "user" ? "items-end" : "items-start"}`}>
                <div
                  className="rounded-2xl px-4 py-3 text-sm leading-relaxed"
                  style={{
                    background: msg.role === "user" ? "var(--primary)" : "var(--card)",
                    color: msg.role === "user" ? "var(--primary-foreground)" : "var(--card-foreground)",
                    border: msg.role === "assistant" ? "1px solid var(--border)" : "none",
                    borderRadius: msg.role === "user" ? "16px 16px 4px 16px" : "16px 16px 16px 4px",
                  }}
                >
                  <MessageContent content={msg.content} />
                </div>

                {/* Actions */}
                <div className="flex items-center gap-1 px-1">
                  <span className="text-xs" style={{ color: "var(--muted-foreground)" }}>
                    {msg.timestamp}
                  </span>
                  {msg.role === "assistant" && (
                    <div className="flex items-center gap-1 ml-2">
                      <ActionButton
                        icon={copiedId === msg.id ? Sparkles : Copy}
                        onClick={() => handleCopy(msg.id, msg.content)}
                        title="Copiar"
                      />
                      <ActionButton icon={ThumbsUp} onClick={() => {}} title="Útil" />
                      <ActionButton icon={ThumbsDown} onClick={() => {}} title="No útil" />
                      <ActionButton icon={RotateCcw} onClick={() => {}} title="Regenerar" />
                    </div>
                  )}
                </div>
              </div>
            </motion.div>
          ))}
        </AnimatePresence>

        {/* Typing indicator */}
        <AnimatePresence>
          {isTyping && (
            <motion.div
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: 8 }}
              className="flex items-start gap-3"
            >
              <div
                className="w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0"
                style={{ background: "linear-gradient(135deg, #7c6bf0, #a78bf5)" }}
              >
                <Sparkles size={14} color="#fff" />
              </div>
              <div
                className="rounded-2xl px-4 py-3"
                style={{
                  background: "var(--card)",
                  border: "1px solid var(--border)",
                  borderRadius: "16px 16px 16px 4px",
                }}
              >
                <TypingDots />
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Suggestions */}
        {!isTyping && messages.length > 0 && messages[messages.length - 1].role === "assistant" && (
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            className="flex flex-wrap gap-2 pl-11"
          >
            {SUGGESTIONS.map((s) => (
              <button
                key={s}
                onClick={() => handleSuggestion(s)}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs transition-all duration-150 cursor-pointer"
                style={{
                  background: "var(--secondary)",
                  color: "var(--muted-foreground)",
                  border: "1px solid var(--border)",
                }}
                onMouseEnter={(e) => {
                  (e.currentTarget as HTMLButtonElement).style.borderColor = "var(--primary)";
                  (e.currentTarget as HTMLButtonElement).style.color = "var(--primary)";
                }}
                onMouseLeave={(e) => {
                  (e.currentTarget as HTMLButtonElement).style.borderColor = "var(--border)";
                  (e.currentTarget as HTMLButtonElement).style.color = "var(--muted-foreground)";
                }}
              >
                {s}
                <ChevronRight size={11} />
              </button>
            ))}
          </motion.div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* Input area */}
      <div className="px-6 pb-6">
        <div
          className="rounded-2xl p-3 transition-all duration-200"
          style={{
            background: "var(--card)",
            border: "1px solid var(--border)",
          }}
          onFocus={() => {}}
        >
          <textarea
            ref={textareaRef}
            value={input}
            onChange={(e) => {
              setInput(e.target.value);
              e.target.style.height = "auto";
              e.target.style.height = Math.min(e.target.scrollHeight, 180) + "px";
            }}
            onKeyDown={handleKeyDown}
            placeholder="Escribe un mensaje... (Shift+Enter para nueva línea)"
            rows={1}
            className="w-full bg-transparent resize-none outline-none text-sm leading-relaxed"
            style={{
              color: "var(--foreground)",
              caretColor: "var(--primary)",
              scrollbarWidth: "none",
              maxHeight: "180px",
            }}
          />
          <div className="flex items-center justify-between mt-2">
            <div className="flex items-center gap-1">
              <IconBtn icon={Paperclip} title="Adjuntar archivo" />
              <IconBtn icon={Mic} title="Entrada de voz" />
              <IconBtn icon={Globe} title="Buscar en internet" />
            </div>
            <button
              onClick={handleSend}
              disabled={!input.trim() || isTyping}
              className="flex items-center gap-2 px-4 py-2 rounded-xl text-sm transition-all duration-200 cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed"
              style={{
                background: input.trim() ? "var(--primary)" : "var(--secondary)",
                color: input.trim() ? "var(--primary-foreground)" : "var(--muted-foreground)",
              }}
            >
              <Send size={14} />
              Enviar
            </button>
          </div>
        </div>
        <p className="text-center text-xs mt-2" style={{ color: "var(--muted-foreground)" }}>
          Aria puede cometer errores. Verifica información importante.
        </p>
      </div>
    </div>
  );
}

function MessageContent({ content }: { content: string }) {
  const parts = content.split(/(\*\*.*?\*\*)/g);
  return (
    <span>
      {parts.map((part, i) => {
        if (part.startsWith("**") && part.endsWith("**")) {
          return (
            <strong key={i} className="font-semibold">
              {part.slice(2, -2)}
            </strong>
          );
        }
        return <span key={i}>{part}</span>;
      })}
    </span>
  );
}

function TypingDots() {
  return (
    <div className="flex items-center gap-1 h-5">
      {[0, 1, 2].map((i) => (
        <motion.div
          key={i}
          className="w-1.5 h-1.5 rounded-full"
          style={{ background: "var(--muted-foreground)" }}
          animate={{ opacity: [0.3, 1, 0.3], scale: [0.8, 1, 0.8] }}
          transition={{ duration: 1, repeat: Infinity, delay: i * 0.2 }}
        />
      ))}
    </div>
  );
}

function ActionButton({
  icon: Icon,
  onClick,
  title,
}: {
  icon: React.ElementType;
  onClick: () => void;
  title: string;
}) {
  return (
    <button
      onClick={onClick}
      title={title}
      className="p-1 rounded transition-all duration-100 cursor-pointer"
      style={{ color: "var(--muted-foreground)" }}
      onMouseEnter={(e) => {
        (e.currentTarget as HTMLButtonElement).style.color = "var(--foreground)";
      }}
      onMouseLeave={(e) => {
        (e.currentTarget as HTMLButtonElement).style.color = "var(--muted-foreground)";
      }}
    >
      <Icon size={13} />
    </button>
  );
}

function IconBtn({ icon: Icon, title }: { icon: React.ElementType; title: string }) {
  return (
    <button
      title={title}
      className="p-2 rounded-lg transition-all duration-150 cursor-pointer"
      style={{ color: "var(--muted-foreground)" }}
      onMouseEnter={(e) => {
        (e.currentTarget as HTMLButtonElement).style.background = "var(--secondary)";
        (e.currentTarget as HTMLButtonElement).style.color = "var(--foreground)";
      }}
      onMouseLeave={(e) => {
        (e.currentTarget as HTMLButtonElement).style.background = "transparent";
        (e.currentTarget as HTMLButtonElement).style.color = "var(--muted-foreground)";
      }}
    >
      <Icon size={16} />
    </button>
  );
}
