import { Sparkles, Code, FileText, Globe, Zap, TrendingUp, MessageSquare, Brain } from "lucide-react";
import { motion } from "motion/react";

const CAPABILITIES = [
  { icon: Code, label: "Escribir código", desc: "Python, JS, SQL y más", color: "#7c6bf0" },
  { icon: FileText, label: "Redactar textos", desc: "Emails, informes, posts", color: "#0ea5e9" },
  { icon: Globe, label: "Traducir idiomas", desc: "40+ idiomas al instante", color: "#10b981" },
  { icon: Zap, label: "Resumir contenido", desc: "PDFs, artículos, reuniones", color: "#f59e0b" },
  { icon: TrendingUp, label: "Analizar datos", desc: "Insights y visualizaciones", color: "#ec4899" },
  { icon: Brain, label: "Brainstorming", desc: "Ideas y estrategias", color: "#8b5cf6" },
];

const EXAMPLE_PROMPTS = [
  "Explícame la inteligencia artificial como si tuviera 10 años",
  "Escríbeme un correo profesional para pedir un aumento de sueldo",
  "¿Cuáles son los mejores libros de productividad de 2024?",
  "Crea un plan de entrenamiento para correr 10km en 3 meses",
];

interface WelcomeScreenProps {
  onSelectPrompt: (prompt: string) => void;
}

export function WelcomeScreen({ onSelectPrompt }: WelcomeScreenProps) {
  return (
    <div
      className="flex flex-col items-center justify-center h-full px-8 py-12 overflow-y-auto"
      style={{ scrollbarWidth: "none" }}
    >
      {/* Logo & greeting */}
      <motion.div
        initial={{ opacity: 0, y: -16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, ease: "easeOut" }}
        className="text-center mb-10"
      >
        <div
          className="w-16 h-16 rounded-2xl flex items-center justify-center mx-auto mb-5"
          style={{ background: "linear-gradient(135deg, #7c6bf0, #a78bf5)" }}
        >
          <Sparkles size={28} color="#fff" />
        </div>
        <h1 className="mb-2" style={{ color: "var(--foreground)", letterSpacing: "-0.03em" }}>
          Hola, soy Aria
        </h1>
        <p style={{ color: "var(--muted-foreground)" }}>
          Tu asistente de IA personal. ¿En qué puedo ayudarte hoy?
        </p>
      </motion.div>

      {/* Capabilities grid */}
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.1, ease: "easeOut" }}
        className="grid grid-cols-3 gap-3 w-full max-w-xl mb-8"
      >
        {CAPABILITIES.map(({ icon: Icon, label, desc, color }, i) => (
          <motion.button
            key={label}
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.3, delay: 0.15 + i * 0.05 }}
            className="flex flex-col items-start gap-2 p-4 rounded-xl text-left transition-all duration-200 cursor-pointer"
            style={{
              background: "var(--card)",
              border: "1px solid var(--border)",
            }}
            onMouseEnter={(e) => {
              (e.currentTarget as HTMLButtonElement).style.borderColor = color + "55";
              (e.currentTarget as HTMLButtonElement).style.background = color + "0d";
            }}
            onMouseLeave={(e) => {
              (e.currentTarget as HTMLButtonElement).style.borderColor = "var(--border)";
              (e.currentTarget as HTMLButtonElement).style.background = "var(--card)";
            }}
          >
            <div
              className="w-8 h-8 rounded-lg flex items-center justify-center"
              style={{ background: color + "20" }}
            >
              <Icon size={16} style={{ color }} />
            </div>
            <div>
              <p className="text-sm" style={{ color: "var(--foreground)" }}>
                {label}
              </p>
              <p className="text-xs mt-0.5" style={{ color: "var(--muted-foreground)" }}>
                {desc}
              </p>
            </div>
          </motion.button>
        ))}
      </motion.div>

      {/* Example prompts */}
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.3 }}
        className="w-full max-w-xl"
      >
        <p className="text-xs mb-3 uppercase tracking-widest" style={{ color: "var(--muted-foreground)" }}>
          Prueba estos ejemplos
        </p>
        <div className="space-y-2">
          {EXAMPLE_PROMPTS.map((prompt, i) => (
            <motion.button
              key={prompt}
              initial={{ opacity: 0, x: -8 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.3, delay: 0.35 + i * 0.06 }}
              onClick={() => onSelectPrompt(prompt)}
              className="w-full flex items-center gap-3 px-4 py-3 rounded-xl text-left text-sm transition-all duration-150 cursor-pointer"
              style={{
                background: "var(--card)",
                border: "1px solid var(--border)",
                color: "var(--foreground)",
              }}
              onMouseEnter={(e) => {
                (e.currentTarget as HTMLButtonElement).style.borderColor = "var(--primary)";
                (e.currentTarget as HTMLButtonElement).style.background = "var(--secondary)";
              }}
              onMouseLeave={(e) => {
                (e.currentTarget as HTMLButtonElement).style.borderColor = "var(--border)";
                (e.currentTarget as HTMLButtonElement).style.background = "var(--card)";
              }}
            >
              <MessageSquare size={14} style={{ color: "var(--muted-foreground)", flexShrink: 0 }} />
              {prompt}
            </motion.button>
          ))}
        </div>
      </motion.div>
    </div>
  );
}
