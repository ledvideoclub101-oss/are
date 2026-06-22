import { useState, useRef, useEffect, useCallback } from "react";
import { motion, AnimatePresence } from "motion/react";
import { Mic, MicOff, Send, X, History, ChevronRight, Paperclip, Image, FileText, File, Sun, Moon } from "lucide-react";
import { SiriOrb } from "./SiriOrb";
import { Waveform } from "./Waveform";
import * as api from "../../api";

type OrbState = "idle" | "listening" | "thinking" | "speaking";
type Theme = "dark" | "light";

/* ── per-state palettes (dark) ───────────────────────────────────────── */
const PALETTE_DARK: Record<OrbState, {
  bg: string; glow: string; accent: string;
  accentFaint: string; accentBorder: string;
  micBg: string; micBorder: string; micColor: string;
  waveColor: string; dotColor: string; label: string;
  text: string; subtext: string; surface: string; surfaceBorder: string;
}> = {
  idle: {
    bg:           "radial-gradient(ellipse 65% 55% at 50% 42%, rgba(94,142,255,0.09) 0%, transparent 70%)",
    glow:         "rgba(94,142,255,0.18)",
    accent:       "#5e8eff",
    accentFaint:  "rgba(94,142,255,0.15)",
    accentBorder: "rgba(94,142,255,0.4)",
    micBg:        "rgba(255,255,255,0.08)",
    micBorder:    "rgba(255,255,255,0.12)",
    micColor:     "rgba(255,255,255,0.6)",
    waveColor:    "#5e8eff",
    dotColor:     "rgba(94,142,255,0.7)",
    label:        "rgba(255,255,255,0.35)",
    text:         "rgba(255,255,255,0.88)",
    subtext:      "rgba(255,255,255,0.42)",
    surface:      "rgba(255,255,255,0.06)",
    surfaceBorder:"rgba(255,255,255,0.1)",
  },
  listening: {
    bg:           "radial-gradient(ellipse 75% 65% at 50% 42%, rgba(255,78,78,0.14) 0%, transparent 70%)",
    glow:         "rgba(255,78,78,0.22)",
    accent:       "#ff4e4e",
    accentFaint:  "rgba(255,78,78,0.15)",
    accentBorder: "rgba(255,78,78,0.5)",
    micBg:        "rgba(255,78,78,0.18)",
    micBorder:    "rgba(255,78,78,0.55)",
    micColor:     "#ff6b6b",
    waveColor:    "#ff6b6b",
    dotColor:     "rgba(255,100,100,0.7)",
    label:        "rgba(255,160,160,0.7)",
    text:         "rgba(255,255,255,0.88)",
    subtext:      "rgba(255,255,255,0.42)",
    surface:      "rgba(255,255,255,0.06)",
    surfaceBorder:"rgba(255,78,78,0.35)",
  },
  thinking: {
    bg:           "radial-gradient(ellipse 70% 60% at 50% 42%, rgba(167,139,245,0.13) 0%, transparent 70%)",
    glow:         "rgba(167,139,245,0.2)",
    accent:       "#a78bf5",
    accentFaint:  "rgba(167,139,245,0.15)",
    accentBorder: "rgba(167,139,245,0.45)",
    micBg:        "rgba(255,255,255,0.08)",
    micBorder:    "rgba(167,139,245,0.3)",
    micColor:     "rgba(255,255,255,0.6)",
    waveColor:    "#a78bf5",
    dotColor:     "rgba(167,139,245,0.8)",
    label:        "rgba(200,180,255,0.6)",
    text:         "rgba(255,255,255,0.88)",
    subtext:      "rgba(255,255,255,0.42)",
    surface:      "rgba(255,255,255,0.06)",
    surfaceBorder:"rgba(167,139,245,0.35)",
  },
  speaking: {
    bg:           "radial-gradient(ellipse 70% 60% at 50% 42%, rgba(0,229,160,0.1) 0%, transparent 70%)",
    glow:         "rgba(0,229,160,0.18)",
    accent:       "#00e5a0",
    accentFaint:  "rgba(0,229,160,0.13)",
    accentBorder: "rgba(0,229,160,0.4)",
    micBg:        "rgba(255,255,255,0.08)",
    micBorder:    "rgba(0,229,160,0.25)",
    micColor:     "rgba(255,255,255,0.6)",
    waveColor:    "#00e5a0",
    dotColor:     "rgba(0,229,160,0.8)",
    label:        "rgba(0,229,160,0.6)",
    text:         "rgba(255,255,255,0.88)",
    subtext:      "rgba(255,255,255,0.42)",
    surface:      "rgba(255,255,255,0.06)",
    surfaceBorder:"rgba(0,229,160,0.3)",
  },
};

/* ── per-state palettes (light) ──────────────────────────────────────── */
const PALETTE_LIGHT: Record<OrbState, typeof PALETTE_DARK["idle"]> = {
  idle: {
    bg:           "radial-gradient(ellipse 65% 55% at 50% 42%, rgba(94,142,255,0.13) 0%, transparent 70%)",
    glow:         "rgba(94,142,255,0.22)",
    accent:       "#3d6fff",
    accentFaint:  "rgba(61,111,255,0.1)",
    accentBorder: "rgba(61,111,255,0.35)",
    micBg:        "rgba(0,0,0,0.05)",
    micBorder:    "rgba(0,0,0,0.12)",
    micColor:     "rgba(0,0,0,0.55)",
    waveColor:    "#3d6fff",
    dotColor:     "rgba(61,111,255,0.7)",
    label:        "rgba(0,0,0,0.35)",
    text:         "rgba(0,0,0,0.85)",
    subtext:      "rgba(0,0,0,0.4)",
    surface:      "rgba(0,0,0,0.04)",
    surfaceBorder:"rgba(0,0,0,0.1)",
  },
  listening: {
    bg:           "radial-gradient(ellipse 75% 65% at 50% 42%, rgba(220,50,50,0.1) 0%, transparent 70%)",
    glow:         "rgba(220,50,50,0.18)",
    accent:       "#d93030",
    accentFaint:  "rgba(217,48,48,0.1)",
    accentBorder: "rgba(217,48,48,0.4)",
    micBg:        "rgba(217,48,48,0.1)",
    micBorder:    "rgba(217,48,48,0.45)",
    micColor:     "#d93030",
    waveColor:    "#d93030",
    dotColor:     "rgba(217,48,48,0.7)",
    label:        "rgba(180,40,40,0.7)",
    text:         "rgba(0,0,0,0.85)",
    subtext:      "rgba(0,0,0,0.4)",
    surface:      "rgba(0,0,0,0.04)",
    surfaceBorder:"rgba(217,48,48,0.3)",
  },
  thinking: {
    bg:           "radial-gradient(ellipse 70% 60% at 50% 42%, rgba(130,80,230,0.1) 0%, transparent 70%)",
    glow:         "rgba(130,80,230,0.18)",
    accent:       "#7c3ff5",
    accentFaint:  "rgba(124,63,245,0.1)",
    accentBorder: "rgba(124,63,245,0.38)",
    micBg:        "rgba(0,0,0,0.05)",
    micBorder:    "rgba(124,63,245,0.3)",
    micColor:     "rgba(0,0,0,0.55)",
    waveColor:    "#7c3ff5",
    dotColor:     "rgba(124,63,245,0.75)",
    label:        "rgba(100,50,200,0.65)",
    text:         "rgba(0,0,0,0.85)",
    subtext:      "rgba(0,0,0,0.4)",
    surface:      "rgba(0,0,0,0.04)",
    surfaceBorder:"rgba(124,63,245,0.3)",
  },
  speaking: {
    bg:           "radial-gradient(ellipse 70% 60% at 50% 42%, rgba(0,180,120,0.1) 0%, transparent 70%)",
    glow:         "rgba(0,180,120,0.18)",
    accent:       "#00a873",
    accentFaint:  "rgba(0,168,115,0.1)",
    accentBorder: "rgba(0,168,115,0.38)",
    micBg:        "rgba(0,0,0,0.05)",
    micBorder:    "rgba(0,168,115,0.3)",
    micColor:     "rgba(0,0,0,0.55)",
    waveColor:    "#00a873",
    dotColor:     "rgba(0,168,115,0.75)",
    label:        "rgba(0,130,90,0.65)",
    text:         "rgba(0,0,0,0.85)",
    subtext:      "rgba(0,0,0,0.4)",
    surface:      "rgba(0,0,0,0.04)",
    surfaceBorder:"rgba(0,168,115,0.3)",
  },
};

/* ── types ────────────────────────────────────────────────────────────── */
interface Attachment {
  id: string; name: string;
  type: "image" | "pdf" | "file";
  size: string; preview?: string;
}
interface Message {
  id: string; role: "user" | "assistant";
  text: string; attachments?: Attachment[];
}

/* ── helpers ──────────────────────────────────────────────────────────── */
const SUGGESTIONS = [
  "Hola, soy nuevo, ¿cómo te llamas?",
  "Enséñame algo nuevo hoy",
  "Cuéntame un cuento corto",
  "¿Qué has aprendido hasta ahora?",
  "Háblame de ti",
  "¿Cómo funciona tu cerebro?",
];

function formatSize(b: number) {
  if (b < 1024) return `${b} B`;
  if (b < 1024 * 1024) return `${(b / 1024).toFixed(1)} KB`;
  return `${(b / (1024 * 1024)).toFixed(1)} MB`;
}

function fileType(f: File): Attachment["type"] {
  if (f.type.startsWith("image/")) return "image";
  if (f.type === "application/pdf") return "pdf";
  return "file";
}

function AIcon({ type, size = 14 }: { type: Attachment["type"]; size?: number }) {
  if (type === "image") return <Image size={size} />;
  if (type === "pdf")   return <FileText size={size} />;
  return <File size={size} />;
}

function useOrbSize() {
  const [size, setSize] = useState(220);
  useEffect(() => {
    const calc = () => {
      const vmin = Math.min(window.innerWidth, window.innerHeight);
      setSize(Math.max(120, Math.min(280, Math.round(vmin * 0.38))));
    };
    calc();
    window.addEventListener("resize", calc);
    return () => window.removeEventListener("resize", calc);
  }, []);
  return size;
}

/* ── component ───────────────────────────────────────────────────────── */
interface SiriInterfaceProps {
  userId: string;
  shortId: string;
  seedPhrase: string;
  initialTheme?: Theme;
  onToggleTheme?: () => void;
}

export function SiriInterface({ userId, shortId, seedPhrase, initialTheme = "dark", onToggleTheme }: SiriInterfaceProps) {
  const [orbState, setOrbState]       = useState<OrbState>("idle");
  const [theme, setTheme]             = useState<Theme>(initialTheme);
  const [messages, setMessages]       = useState<Message[]>([]);
  const [input, setInput]             = useState("");
  const [showInput, setShowInput]     = useState(false);
  const [showHistory, setShowHistory] = useState(false);
  const [currentText, setCurrentText] = useState("");
  const [displayedText, setDisplayedText] = useState("");
  const [attachments, setAttachments] = useState<Attachment[]>([]);
  const [isDragging, setIsDragging]   = useState(false);
  const [conversationId, setConversationId] = useState<string>("");
  const [stats, setStats]             = useState<{ vocab_size: number; total_interactions: number; total_conversations: number } | null>(null);
  const inputRef  = useRef<HTMLInputElement>(null);
  const fileRef   = useRef<HTMLInputElement>(null);
  const typingRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const orbSize   = useOrbSize();

  const PALETTES = theme === "dark" ? PALETTE_DARK : PALETTE_LIGHT;
  const P = PALETTES[orbState];
  const bg = theme === "dark" ? "#000000" : "#f0f4ff";

  // Create initial conversation on mount
  useEffect(() => {
    const init = async () => {
      try {
        // Try to load existing conversations first
        const convs = await api.listConversations(userId);
        if (convs.data?.conversations?.length) {
          const latest = convs.data.conversations[0];
          setConversationId(latest.id);
          // Load messages
          const msgs = await api.getMessages(latest.id);
          if (msgs.data?.messages) {
            setMessages(msgs.data.messages.map(m => ({
              id: m.id,
              role: m.role,
              text: m.content,
            })));
            if (msgs.data.messages.length > 0) {
              const lastMsg = msgs.data.messages[msgs.data.messages.length - 1];
              if (lastMsg.role === 'assistant') {
                setCurrentText(lastMsg.content);
                setDisplayedText(lastMsg.content);
              }
            }
          }
        } else {
          const conv = await api.createConversation(userId, 'Nueva conversación');
          if (conv.data?.conversation_id) {
            setConversationId(conv.data.conversation_id);
          }
        }
        // Load stats
        const statsRes = await api.getStats(userId);
        if (statsRes.data) {
          setStats(statsRes.data);
        }
      } catch (err) {
        console.error('Failed to initialize:', err);
      }
    };
    init();
  }, [userId]);

  const processFiles = useCallback((files: FileList | File[]) => {
    Array.from(files).forEach((file) => {
      const att: Attachment = { id: Date.now() + Math.random().toString(), name: file.name, type: fileType(file), size: formatSize(file.size) };
      if (att.type === "image") {
        const reader = new FileReader();
        reader.onload = (e) => setAttachments(prev => prev.map(a => a.id === att.id ? { ...a, preview: e.target?.result as string } : a));
        reader.readAsDataURL(file);
      }
      setAttachments(prev => [...prev, att]);
      setShowInput(true);
    });
  }, []);

  const typeText = (text: string, onDone?: () => void) => {
    setDisplayedText("");
    let i = 0;
    const tick = () => {
      setDisplayedText(text.slice(0, i + 1));
      i++;
      if (i < text.length) typingRef.current = setTimeout(tick, 15);
      else {
        setOrbState("idle");
        onDone?.();
      }
    };
    typingRef.current = setTimeout(tick, 60);
  };

  const handleSend = async (text: string, atts?: Attachment[]) => {
    const finalText = text.trim();
    const finalAtts = atts ?? attachments;
    if (!finalText && finalAtts.length === 0) return;

    // Add user message
    const userMsg: Message = {
      id: Date.now().toString(), role: "user",
      text: finalText || `${finalAtts.length} archivo(s) enviado(s)`,
      attachments: finalAtts.length > 0 ? finalAtts : undefined,
    };
    setMessages(prev => [...prev, userMsg]);
    setCurrentText(finalText || `${finalAtts.length} archivo(s) enviado(s)`);
    setDisplayedText(""); setInput(""); setAttachments([]); setShowInput(false);
    setOrbState("thinking");

    // If no conversation, create one
    let convId = conversationId;
    if (!convId) {
      try {
        const conv = await api.createConversation(userId, finalText.slice(0, 40) || 'Nueva conversación');
        if (conv.data?.conversation_id) {
          convId = conv.data.conversation_id;
          setConversationId(convId);
        }
      } catch {}
    }

    if (!convId) {
      setOrbState("idle");
      return;
    }

    try {
      const res = await api.sendMessage(userId, convId, finalText || '(archivo)');

      if (res.data) {
        const assistantMsg: Message = {
          id: res.data.message_id,
          role: "assistant",
          text: res.data.response,
        };
        setMessages(prev => [...prev, assistantMsg]);
        setOrbState("speaking");
        typeText(res.data.response, () => {
          // Refresh stats after response
          api.getStats(userId).then(s => {
            if (s.data) setStats(s.data);
          });
        });
      } else if (res.error) {
        const errMsg = `Error: ${res.error}`;
        setMessages(prev => [...prev, {
          id: (Date.now() + 1).toString(),
          role: "assistant",
          text: errMsg,
        }]);
        setOrbState("idle");
        typeText(errMsg);
      }
    } catch (err) {
      const errMsg = "Error de conexión con el servidor";
      setMessages(prev => [...prev, {
        id: (Date.now() + 1).toString(), role: "assistant", text: errMsg,
      }]);
      setOrbState("idle");
      typeText(errMsg);
    }
  };

  const handleMicToggle = () => {
    if (orbState === "listening") {
      setOrbState("idle");
      setTimeout(() => handleSend("¿Cómo está el tiempo hoy?"), 300);
    } else if (orbState === "idle") {
      setOrbState("listening");
      setCurrentText(""); setDisplayedText("");
    }
  };

  useEffect(() => () => { if (typingRef.current) clearTimeout(typingRef.current); }, []);

  const statusLabel: Record<OrbState, string> = {
    idle: "Toca para hablar", listening: "Escuchando…", thinking: "Pensando…", speaking: "",
  };

  return (
    <motion.div
      className="relative flex flex-col items-center justify-center w-full h-full overflow-hidden"
      animate={{ backgroundColor: bg }}
      transition={{ duration: 0.6, ease: "easeInOut" }}
      onDrop={(e) => { e.preventDefault(); setIsDragging(false); if (e.dataTransfer.files?.length) processFiles(e.dataTransfer.files); }}
      onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
      onDragLeave={() => setIsDragging(false)}
      style={{ overscrollBehavior: "none" }}
    >
      <input ref={fileRef} type="file" multiple className="hidden"
        accept="image/*,.pdf,.doc,.docx,.txt,.csv,.xlsx,.pptx"
        onChange={(e) => { if (e.target.files?.length) { processFiles(e.target.files); e.target.value = ""; } }}
      />

      {/* drag overlay */}
      <AnimatePresence>
        {isDragging && (
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            className="absolute inset-0 z-50 flex flex-col items-center justify-center pointer-events-none"
            style={{ background: theme === "dark" ? "rgba(0,0,0,0.88)" : "rgba(240,244,255,0.9)", border: `2px dashed ${P.accent}66`, backdropFilter: "blur(8px)" }}
          >
            <Paperclip size={36} style={{ color: P.accent, marginBottom: 12 }} />
            <p className="text-base sm:text-lg" style={{ color: P.text }}>Suelta los archivos aquí</p>
            <p className="text-xs sm:text-sm mt-2" style={{ color: P.subtext }}>Imágenes, PDFs, documentos…</p>
          </motion.div>
        )}
      </AnimatePresence>

      {/* ambient bg */}
      <motion.div className="absolute inset-0 pointer-events-none"
        animate={{ background: P.bg }} transition={{ duration: 0.8, ease: "easeInOut" }} />

      {/* glow under orb */}
      <motion.div className="absolute pointer-events-none rounded-full"
        animate={{ background: P.glow, opacity: [0.5, 0.85, 0.5] }}
        transition={{ background: { duration: 0.8 }, opacity: { duration: 2.5, repeat: Infinity, ease: "easeInOut" } }}
        style={{ width: orbSize * 1.5, height: orbSize * 1.5, filter: `blur(${orbSize * 0.4}px)`, top: "50%", left: "50%", transform: "translate(-50%, -62%)" }}
      />

      {/* ── top bar ── */}
      <div className="absolute top-0 left-0 right-0 flex items-center justify-between px-4 sm:px-6 py-4 sm:py-5 z-10">
        <motion.div className="flex items-center gap-2" initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }}>
          <motion.div className="w-7 h-7 rounded-lg flex items-center justify-center"
            animate={{ background: P.accentFaint, borderColor: P.accentBorder }}
            transition={{ duration: 0.7 }}
            style={{ border: "1px solid", backdropFilter: "blur(12px)" }}
          >
            <span style={{ fontSize: 12, color: P.accent }}>✦</span>
          </motion.div>
          <motion.span className="text-sm" animate={{ color: P.accent }} transition={{ duration: 0.7 }}>Are</motion.span>
        </motion.div>

        <div className="flex items-center gap-2">
          {/* theme toggle */}
          <motion.button
            onClick={() => { setTheme(t => t === "dark" ? "light" : "dark"); onToggleTheme?.(); }}
            whileTap={{ scale: 0.88 }}
            animate={{ background: P.accentFaint, borderColor: P.accentBorder, color: P.accent }}
            transition={{ duration: 0.5 }}
            className="flex items-center justify-center w-8 h-8 rounded-full cursor-pointer"
            style={{ border: "1px solid", backdropFilter: "blur(12px)" }}
            title={theme === "dark" ? "Modo claro" : "Modo oscuro"}
          >
            <AnimatePresence mode="wait">
              {theme === "dark" ? (
                <motion.div key="sun" initial={{ rotate: -30, opacity: 0 }} animate={{ rotate: 0, opacity: 1 }} exit={{ rotate: 30, opacity: 0 }} transition={{ duration: 0.25 }}>
                  <Sun size={14} />
                </motion.div>
              ) : (
                <motion.div key="moon" initial={{ rotate: 30, opacity: 0 }} animate={{ rotate: 0, opacity: 1 }} exit={{ rotate: -30, opacity: 0 }} transition={{ duration: 0.25 }}>
                  <Moon size={14} />
                </motion.div>
              )}
            </AnimatePresence>
          </motion.button>

          {/* history */}
          <button onClick={() => setShowHistory(!showHistory)}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs cursor-pointer"
            style={{ background: P.surface, color: P.subtext, backdropFilter: "blur(12px)", border: `1px solid ${P.surfaceBorder}` }}
          >
            <History size={12} /> Historial
          </button>
        </div>
      </div>

      {/* ── history panel ── */}
      <AnimatePresence>
        {showHistory && (
          <motion.div initial={{ opacity: 0, x: 40 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: 40 }}
            className="absolute top-14 sm:top-16 right-3 sm:right-4 w-72 sm:w-80 rounded-2xl overflow-hidden z-20"
            style={{
              background: theme === "dark" ? "rgba(12,12,20,0.94)" : "rgba(245,248,255,0.96)",
              border: `1px solid ${P.surfaceBorder}`,
              backdropFilter: "blur(24px)",
            }}
          >
            <div className="px-4 py-3 flex items-center justify-between" style={{ borderBottom: `1px solid ${P.surfaceBorder}` }}>
              <p className="text-sm" style={{ color: P.text }}>Conversación</p>
              <button onClick={() => setShowHistory(false)} className="cursor-pointer" style={{ color: P.subtext }}><X size={14} /></button>
            </div>
            <div className="max-h-64 sm:max-h-72 overflow-y-auto" style={{ scrollbarWidth: "none" }}>
              {messages.length === 0
                ? <p className="px-4 py-6 text-sm text-center" style={{ color: P.subtext }}>Aún no hay mensajes</p>
                : messages.map(msg => (
                  <div key={msg.id} className="px-4 py-3" style={{ borderBottom: `1px solid ${P.surfaceBorder}` }}>
                    <p className="text-xs mb-1" style={{ color: msg.role === "user" ? P.accent : P.subtext }}>
                      {msg.role === "user" ? "Tú" : "Are"}
                    </p>
                    {msg.attachments && (
                      <div className="flex flex-wrap gap-1.5 mb-2">
                        {msg.attachments.map(a => (
                          <div key={a.id} className="flex items-center gap-1 px-2 py-1 rounded-lg"
                            style={{ background: P.accentFaint, border: `1px solid ${P.accentBorder}` }}>
                            {a.preview ? <img src={a.preview} alt={a.name} className="w-4 h-4 rounded object-cover" /> : <AIcon type={a.type} size={11} />}
                            <span className="text-xs truncate max-w-[80px]" style={{ color: P.subtext }}>{a.name}</span>
                          </div>
                        ))}
                      </div>
                    )}
                    <p className="text-sm leading-relaxed" style={{ color: P.text }}>{msg.text}</p>
                  </div>
                ))
              }
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* ── main content ── */}
      <div className="flex flex-col items-center z-10 w-full px-4 sm:px-6 gap-4 sm:gap-6" style={{ maxWidth: "min(520px, 100%)" }}>

        <AnimatePresence mode="wait">
          {currentText && (
            <motion.p key={currentText} initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }}
              className="text-center text-sm sm:text-base px-4" style={{ color: P.subtext }}>
              {currentText}
            </motion.p>
          )}
        </AnimatePresence>

        {/* orb */}
        <div className="cursor-pointer select-none" onClick={() => { if (orbState === "idle" || orbState === "listening") handleMicToggle(); }}>
          <SiriOrb state={orbState} size={orbSize} />
        </div>

        {/* waveform */}
        <div style={{ height: 40, width: "100%" }}>
          <AnimatePresence>
            {(orbState === "listening" || orbState === "speaking") && (
              <motion.div initial={{ opacity: 0, scaleX: 0.5 }} animate={{ opacity: 1, scaleX: 1 }} exit={{ opacity: 0, scaleX: 0.5 }}>
                <Waveform active={true} color={P.waveColor} />
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        {/* status / response */}
        <div className="min-h-[3.5rem] flex items-center justify-center text-center px-2 w-full">
          <AnimatePresence mode="wait">
            {orbState !== "speaking" && orbState !== "thinking" && (
              <motion.p key="status" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
                className="text-sm sm:text-base" style={{ color: P.label }}>
                {statusLabel[orbState]}
              </motion.p>
            )}
            {orbState === "thinking" && (
              <motion.div key="thinking" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="flex items-center gap-2">
                {[0, 1, 2].map(i => (
                  <motion.div key={i} className="w-1.5 h-1.5 rounded-full" style={{ background: P.dotColor }}
                    animate={{ opacity: [0.3, 1, 0.3], scale: [0.8, 1.2, 0.8] }}
                    transition={{ duration: 0.9, repeat: Infinity, delay: i * 0.2 }} />
                ))}
              </motion.div>
            )}
            {orbState === "speaking" && displayedText && (
              <motion.p key="response" initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }}
                className="text-sm sm:text-base leading-relaxed text-center"
                style={{ color: P.text, whiteSpace: "pre-line" }}>
                {displayedText}
                <motion.span animate={{ opacity: [1, 0] }} transition={{ duration: 0.55, repeat: Infinity }} style={{ color: P.accent }}>|</motion.span>
              </motion.p>
            )}
          </AnimatePresence>
        </div>

        {/* controls */}
        <div className="flex items-center gap-3 flex-wrap justify-center">
          <motion.button onClick={() => fileRef.current?.click()} whileTap={{ scale: 0.9 }}
            animate={{ background: P.accentFaint, borderColor: P.accentBorder, color: P.accent }}
            transition={{ duration: 0.6 }}
            className="flex items-center justify-center w-12 h-12 rounded-full cursor-pointer"
            style={{ border: "1px solid", backdropFilter: "blur(12px)" }}
            title="Subir archivo o imagen"
          >
            <Paperclip size={16} />
          </motion.button>

          <motion.button onClick={handleMicToggle} whileTap={{ scale: 0.9 }}
            animate={{ background: P.micBg, borderColor: P.micBorder, color: P.micColor }}
            transition={{ duration: 0.6 }}
            className="flex items-center justify-center rounded-full cursor-pointer"
            style={{ width: "3.25rem", height: "3.25rem", border: "1px solid", backdropFilter: "blur(12px)" }}
          >
            {orbState === "listening" ? <MicOff size={20} /> : <Mic size={20} />}
          </motion.button>

          <motion.button
            onClick={() => { setShowInput(p => !p); if (!showInput) setTimeout(() => inputRef.current?.focus(), 100); }}
            whileTap={{ scale: 0.9 }}
            animate={{
              background: showInput ? P.accentFaint : P.surface,
              borderColor: showInput ? P.accentBorder : P.surfaceBorder,
              color: showInput ? P.accent : P.subtext,
            }}
            transition={{ duration: 0.5 }}
            className="flex items-center gap-2 px-4 py-3 rounded-full cursor-pointer"
            style={{ border: "1px solid", backdropFilter: "blur(12px)" }}
          >
            <Send size={14} />
            <span className="text-sm">Escribir</span>
          </motion.button>
        </div>

        {/* attachment previews */}
        <AnimatePresence>
          {attachments.length > 0 && (
            <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 8 }}
              className="flex flex-wrap gap-2 justify-center w-full">
              {attachments.map(a => (
                <motion.div key={a.id} initial={{ opacity: 0, scale: 0.85 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0, scale: 0.85 }}
                  className="relative flex items-center gap-2 rounded-xl overflow-hidden"
                  style={{ background: P.surface, border: `1px solid ${P.accentBorder}`, backdropFilter: "blur(16px)", padding: a.preview ? 0 : "7px 12px" }}>
                  {a.preview ? (
                    <>
                      <img src={a.preview} alt={a.name} className="w-14 h-14 sm:w-16 sm:h-16 object-cover" />
                      <div className="pr-3 py-1">
                        <p className="text-xs truncate max-w-[80px]" style={{ color: P.text }}>{a.name}</p>
                        <p className="text-xs" style={{ color: P.subtext }}>{a.size}</p>
                      </div>
                    </>
                  ) : (
                    <>
                      <div className="w-8 h-8 rounded-lg flex items-center justify-center" style={{ background: P.accentFaint, color: P.accent }}>
                        <AIcon type={a.type} size={15} />
                      </div>
                      <div>
                        <p className="text-xs truncate max-w-[100px] sm:max-w-[130px]" style={{ color: P.text }}>{a.name}</p>
                        <p className="text-xs" style={{ color: P.subtext }}>{a.size}</p>
                      </div>
                    </>
                  )}
                  <button onClick={() => setAttachments(prev => prev.filter(x => x.id !== a.id))}
                    className="absolute top-1 right-1 w-5 h-5 rounded-full flex items-center justify-center cursor-pointer"
                    style={{ background: theme === "dark" ? "rgba(0,0,0,0.65)" : "rgba(255,255,255,0.8)", color: P.subtext }}>
                    <X size={10} />
                  </button>
                </motion.div>
              ))}
            </motion.div>
          )}
        </AnimatePresence>

        {/* text input */}
        <AnimatePresence>
          {showInput && (
            <motion.div initial={{ opacity: 0, y: 16, scale: 0.96 }} animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: 16, scale: 0.96 }}
              transition={{ type: "spring", stiffness: 300, damping: 28 }} className="w-full">
              <motion.div className="flex items-center gap-3 px-4 py-3 rounded-2xl"
                animate={{ background: P.surface, borderColor: P.accentBorder }}
                transition={{ duration: 0.6 }}
                style={{ border: "1px solid", backdropFilter: "blur(20px)" }}
              >
                <button onClick={() => fileRef.current?.click()} className="flex-shrink-0 cursor-pointer" style={{ color: P.subtext }}>
                  <Paperclip size={16} />
                </button>
                <input ref={inputRef} value={input}
                  onChange={e => setInput(e.target.value)}
                  onKeyDown={e => { if (e.key === "Enter") handleSend(input); if (e.key === "Escape") setShowInput(false); }}
                  placeholder="Escribe algo o adjunta un archivo…"
                  className="flex-1 bg-transparent outline-none text-sm min-w-0"
                  style={{ color: P.text, caretColor: P.accent }}
                />
                <motion.button onClick={() => handleSend(input)}
                  disabled={!input.trim() && attachments.length === 0}
                  animate={{ background: P.accent }}
                  transition={{ duration: 0.6 }}
                  className="flex items-center justify-center w-8 h-8 rounded-full cursor-pointer disabled:opacity-30 flex-shrink-0"
                  style={{ color: "#fff" }}
                >
                  <ChevronRight size={16} />
                </motion.button>
              </motion.div>
              <p className="text-center text-xs mt-2" style={{ color: P.subtext }}>
                Arrastra archivos a cualquier parte · Enter para enviar
              </p>
            </motion.div>
          )}
        </AnimatePresence>

        {/* suggestions */}
        <AnimatePresence>
          {orbState === "idle" && messages.length === 0 && !showInput && attachments.length === 0 && (
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}
              className="flex flex-wrap justify-center gap-2 w-full">
              {SUGGESTIONS.map((s, i) => (
                <motion.button key={s} initial={{ opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1 }}
                  transition={{ delay: i * 0.05 }} onClick={() => handleSend(s)}
                  className="px-3 py-1.5 rounded-full text-xs cursor-pointer transition-all duration-200"
                  style={{ background: P.surface, border: `1px solid ${P.surfaceBorder}`, color: P.subtext, backdropFilter: "blur(12px)" }}
                  onMouseEnter={e => {
                    const el = e.currentTarget as HTMLButtonElement;
                    el.style.background = P.accentFaint;
                    el.style.borderColor = P.accentBorder;
                    el.style.color = P.accent;
                  }}
                  onMouseLeave={e => {
                    const el = e.currentTarget as HTMLButtonElement;
                    el.style.background = P.surface;
                    el.style.borderColor = P.surfaceBorder;
                    el.style.color = P.subtext;
                  }}
                >
                  {s}
                </motion.button>
              ))}
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* bottom stats bar */}
      <div className="absolute bottom-0 left-0 right-0 flex items-center justify-center px-4 py-2 sm:py-3 z-10"
        style={{ background: `linear-gradient(transparent, ${theme === 'dark' ? 'rgba(0,0,0,0.6)' : 'rgba(240,244,255,0.6)'})`, paddingBottom: "calc(0.75rem + env(safe-area-inset-bottom, 0px))" }}
      >
        <div className="flex items-center gap-3 sm:gap-4 text-xs" style={{ color: P.subtext }}>
          <motion.span animate={{ color: P.label }} transition={{ duration: 0.7 }}>
            Are · IA Bebé
          </motion.span>
          {stats && (
            <>
              <span className="hidden sm:inline">·</span>
              <span className="hidden sm:inline">🧠 {stats.vocab_size} palabras</span>
              <span className="hidden sm:inline">·</span>
              <span>💬 {stats.total_interactions} interacciones</span>
            </>
          )}
          <span className="hidden md:inline">·</span>
          <span className="hidden md:inline" style={{ opacity: 0.5, fontFamily: 'monospace' }}>#{shortId}</span>
        </div>
      </div>
    </motion.div>
  );
}
