import { useState, useRef } from "react";
import { motion, AnimatePresence } from "motion/react";
import { Copy, Check, Eye, EyeOff, ArrowRight, RefreshCw, ShieldCheck, Sun, Moon, AlertTriangle, ChevronLeft } from "lucide-react";
import * as api from "../../api";

type Theme = "dark" | "light";
type Flow  = "home" | "create-length" | "create-show" | "create-confirm" | "login";

interface AuthScreenProps {
  onAuth: (userId: string, shortId: string, phrase: string) => void;
  theme: Theme;
  onToggleTheme: () => void;
}

/* ── BIP39-style wordlist (822 words, curated) ───────────────────────── */
const WORDS = [
  "ábaco","abrazo","abrir","abuelo","acción","aceite","ácido","acoso","actriz","acudir",
  "adobe","adorno","afecto","agente","agosto","agrado","ahorro","airoso","ajeno","álamo",
  "alarma","álbum","alcoba","aldea","alerta","algo","aliado","alivio","almeja","almond",
  "alpaca","altar","alteza","alumno","amargo","amigo","amparar","ancla","ancho","ángel",
  "ánimo","anoche","antena","antojo","anzuelo","apodo","árbol","arcilla","ardid","ardor",
  "arena","arista","arma","aroma","arpa","arroyo","arte","asco","asilo","asno",
  "astro","átomo","audaz","aurora","avance","avena","avestruz","avión","ayuda","azahar",
  "azúcar","azul","bailar","balcón","banco","baño","barco","barrio","barro","besar",
  "bestia","bifaz","bingo","blanco","bloque","boca","bolsa","bonito","borrar","bosque",
  "bravo","brazo","brillo","brisa","broma","bronca","brotar","bruja","buceo","bufete",
  "burla","buscar","cabal","cabeza","cacao","cadena","caído","caldo","calor","camino",
  "campo","canal","caña","caoba","capaz","careta","carga","carpa","carta","caspa",
  "catedral","caucho","cebra","celda","cena","centro","cerdo","cereza","cesto","chalet",
  "chalupa","charco","chiste","ciervo","cifra","cima","cincel","circo","cisne","ciudad",
  "claro","clavo","cliente","clima","cobrar","cobre","coche","coger","cohete","colmena",
  "colmo","colón","combo","cometa","cómodo","compra","concha","cóndor","conejo","conga",
  "copa","cordón","corona","correr","corteza","cosmos","cráneo","crecer","cripta","crisol",
  "cristal","crónica","crudo","cuadro","cuarto","cubrir","cuerno","cuerpo","cúpula","dardo",
  "debate","decir","delfín","delta","denso","deseo","deuda","diente","dieta","dinero",
  "disco","disfraz","doblar","dócil","dorado","dragón","duende","dulce","duna","dúo",
  "durazno","eclipse","edén","editor","efecto","efigie","ejemplo","elástico","elegir","elote",
  "embudo","empuje","encaje","encina","enredo","ensayo","entrar","envase","enzima","época",
  "equipo","error","esbozo","escala","esfera","eslabón","espejo","espiga","espuma","estado",
  "estilo","estrella","ético","evidencia","exacto","examen","éxito","fábula","fácil","fajín",
  "faro","favor","fénix","fiebre","fiera","finca","flecha","flor","flujo","fobia",
  "fósforo","fragua","franja","frase","fresco","frío","fruto","fuego","fuente","fuerza",
  "fulgor","gacela","galope","gamba","gancho","gaviota","gema","genio","gestión","girar",
  "globo","gnomo","golfo","goma","gorila","gota","grano","grasa","grieta","grillo",
  "gruta","guante","guardia","guía","hábil","halcón","harina","hélice","hielo","hierro",
  "hipnosis","hogar","honrar","hongo","horizonte","hueso","huevo","humor","ideal","idioma",
  "iglesia","ígneo","imán","impacto","índigo","indio","inédito","inerte","inflar","ingenio",
  "intacto","iridio","isla","jabón","jaguar","jarra","jaula","joya","jungla","karma",
  "koala","lámpara","lanza","lápiz","larva","lava","leal","lecho","légamo","lema",
  "lente","leona","libélula","libro","licor","liebre","lienzo","límite","lince","linterna",
  "llave","lluvia","lógica","loma","lucero","luna","lustre","maceta","madera","magia",
  "maleta","mango","mantra","mañana","mapa","máquina","marca","mármol","mástil","médula",
  "mejilla","melón","mente","merma","metal","método","miedo","miel","mimbre","mineral",
  "mirto","mística","molécula","molino","morado","motor","muelle","mundo","música","nativo",
  "niebla","nube","nuez","nieve","noche","nombre","novela","nudo","nuevo","oasis",
  "oblea","obra","océano","ocio","ocre","oficio","ojo","ola","oliva","olor",
  "olvido","ópera","ópalo","opción","óptimo","orbe","órbita","orden","oreja","origen",
  "oro","oso","otoño","otro","óxido","oxígeno","pabellón","pacífico","pacto","padre",
  "página","pájaro","palabra","palma","pan","panda","panorama","papel","paquete","par",
  "paraíso","parque","parte","paso","pastel","pausa","paz","pecho","pedal","pedir",
  "peine","peldaño","pelea","pelo","pena","péndulo","pensar","pequeño","pera","perder",
  "perfil","perla","perro","persona","pez","piano","pie","piedra","piel","pilar",
  "pino","pintura","pirata","placer","plan","planta","plata","playa","plaza","pluma",
  "pobre","poder","poema","policía","polvo","pompa","poner","porción","portal","pose",
  "postre","prado","precio","pregunta","premio","prensa","prever","prima","príncipe","prisa",
  "probar","profe","pronto","propio","próximo","prueba","pueblo","puente","puerta","puerto",
  "pulso","punto","puro","quedar","queja","quemar","querer","queso","quiebra","química",
  "quinto","quitar","ráfaga","rama","ramo","rango","rapidez","raro","rasgo","rastro",
  "rato","rayo","raíz","real","rebelde","receta","recibo","recreo","red","reflejo",
  "regalo","régimen","regla","reino","reír","reja","relieve","reloj","remo","rendija",
  "renovar","renta","reparar","repente","res","resto","retrato","reunión","revés","rey",
  "rezar","rico","riel","riesgo","rima","río","risa","ritmo","rito","roble",
  "roca","rodar","roder","rojo","rombo","ronda","ropa","rosa","rostro","rudo",
  "rueda","ruego","ruido","ruta","saber","sabio","sabor","sacro","saga","sal",
  "sala","saldo","salir","salón","salud","salvaje","sangre","sano","santo","sastre",
  "sátira","selva","semana","sello","senda","sentir","señal","ser","serie","sermón",
  "serpiente","siembra","siesta","siglo","signo","sílaba","silencio","silla","símbolo","simio",
  "simpatía","simple","sin","sirena","sistema","sitio","sobra","sobre","socio","soda",
  "sol","solapa","soldado","soledad","solicitud","sombra","son","sonido","sopa","soplar",
  "sorpresa","soso","sostén","sótano","suave","subir","suceso","sudor","suelo","sueño",
  "suerte","sufrir","sujeto","suma","superior","sur","surgir","suyo","tabla","tabú",
  "tacto","tajo","talón","tamaño","tambor","tangente","tanque","tapa","taquilla","tarde",
  "tarifa","tarjeta","tarta","taza","teatro","techo","tela","telar","tema","temblor",
  "tempo","tender","tener","tensión","teoría","tercio","terminar","ternura","terreno","tesis",
  "tesoro","testigo","texto","tibio","tiempo","tierra","tijera","timbre","tinta","tío",
  "típico","tirar","título","tocar","todavía","toga","tomar","tono","tonto","topar",
  "toque","torre","torso","torta","tos","toser","total","tóxico","traba","traer",
  "tragar","traje","trama","tranco","trato","trazo","trecho","tregua","tren","trenza",
  "tres","triángulo","tribu","trigo","trino","tripa","triste","triunfo","trofeo","trono",
  "tropa","trote","trozo","truco","trueno","truncar","túnel","turbo","turista","turno",
  "tuvo","uña","unidad","unir","universo","uno","urbe","usar","uso","usted",
  "útil","vacante","vacío","vagar","vago","valer","valle","valor","vals","vapor",
  "vaquero","vara","variar","varios","vaso","vecino","vector","veda","vehículo","vela",
  "veloz","vena","vencer","vender","venir","venta","venus","ver","verbo","verdad",
  "verde","verso","vestir","vez","vía","viajar","vicio","victoria","vida","video",
  "viento","vientre","vigor","vino","violín","virgen","virtud","visión","visita","vista",
  "vitral","viuda","vivir","vocal","volar","volcán","volumen","volver","voto","voz",
  "vuelo","vuelta","yacer","yate","yegua","yelmo","yema","yermo","yeso","yo",
  "zafiro","zona",
];

function generatePhrase(length: 6 | 12): string[] {
  const result: string[] = [];
  const pool = [...WORDS];
  for (let i = 0; i < length; i++) {
    const idx = Math.floor(Math.random() * pool.length);
    result.push(pool.splice(idx, 1)[0]);
  }
  return result;
}

const T = {
  dark: {
    bg: "#000000",
    surface: "rgba(255,255,255,0.05)",
    surfaceBorder: "rgba(255,255,255,0.09)",
    text: "rgba(255,255,255,0.88)",
    sub: "rgba(255,255,255,0.42)",
    badge: "rgba(255,255,255,0.07)",
    badgeText: "rgba(255,255,255,0.55)",
    input: "rgba(255,255,255,0.06)",
    inputBorder: "rgba(255,255,255,0.12)",
    warning: "rgba(255,180,0,0.12)",
    warningBorder: "rgba(255,180,0,0.3)",
    warningText: "rgba(255,200,60,0.9)",
    btnBg: "#3d6fff",
    btnText: "#ffffff",
    accent: "#5e8eff",
  },
  light: {
    bg: "#f0f4ff",
    surface: "rgba(0,0,0,0.03)",
    surfaceBorder: "rgba(0,0,0,0.09)",
    text: "rgba(0,0,0,0.85)",
    sub: "rgba(0,0,0,0.42)",
    badge: "rgba(0,0,0,0.06)",
    badgeText: "rgba(0,0,0,0.55)",
    input: "rgba(0,0,0,0.04)",
    inputBorder: "rgba(0,0,0,0.12)",
    warning: "rgba(180,120,0,0.08)",
    warningBorder: "rgba(180,120,0,0.25)",
    warningText: "rgba(140,90,0,0.9)",
    btnBg: "#3d6fff",
    btnText: "#ffffff",
    accent: "#3d6fff",
  },
};

export function AuthScreen({ onAuth, theme, onToggleTheme }: AuthScreenProps) {
  const [flow, setFlow]           = useState<Flow>("home");
  const [phraseLen, setPhraseLen] = useState<6 | 12>(12);
  const [phrase, setPhrase]       = useState<string[]>([]);
  const [hidden, setHidden]       = useState(true);
  const [copied, setCopied]       = useState(false);
  const [confirmed, setConfirmed] = useState(false);
  const [inputs, setInputs]       = useState<string[]>(Array(12).fill(""));
  const [loginLen, setLoginLen]   = useState<6 | 12>(12);
  const [loginError, setLoginError] = useState("");
  const [loading, setLoading]     = useState(false);
  const inputRefs = useRef<(HTMLInputElement | null)[]>([]);
  const C = T[theme];

  const generate = (len: 6 | 12) => {
    setPhraseLen(len);
    setPhrase(generatePhrase(len));
    setHidden(true);
    setCopied(false);
    setConfirmed(false);
    setFlow("create-show");
  };

  const handleCopy = () => {
    const text = phrase.join(" ");
    // Try modern clipboard API first (works on HTTPS/localhost)
    if (navigator.clipboard?.writeText) {
      navigator.clipboard.writeText(text).then(() => {
        setCopied(true);
        setTimeout(() => setCopied(false), 2500);
      }).catch(() => fallbackCopy(text));
    } else {
      fallbackCopy(text);
    }
  };

  const fallbackCopy = (text: string) => {
    const textarea = document.createElement("textarea");
    textarea.value = text;
    textarea.style.position = "fixed";
    textarea.style.opacity = "0";
    textarea.style.pointerEvents = "none";
    document.body.appendChild(textarea);
    textarea.select();
    try {
      document.execCommand("copy");
      setCopied(true);
    } catch {
      // If all methods fail, instruct the user to copy manually
      alert("Copia la frase manualmente: selecciónala y presiona Ctrl+C (⌘C en Mac)");
    }
    document.body.removeChild(textarea);
    setTimeout(() => setCopied(false), 2500);
  };

  const handleLoginInput = (i: number, val: string) => {
    const cleaned = val.trim().toLowerCase().replace(/[^a-záéíóúüñ]/gi, "");
    const next = [...inputs];
    next[i] = cleaned;
    setInputs(next);
    setLoginError("");
    if (cleaned && i < loginLen - 1) inputRefs.current[i + 1]?.focus();
  };

  const handleLoginPaste = (e: React.ClipboardEvent) => {
    e.preventDefault();
    e.stopPropagation();
    const raw = e.clipboardData.getData("text");
    if (!raw) return;
    // Split by any whitespace (spaces, tabs, newlines), commas, or semicolons
    const words = raw.trim().split(/[\s,;]+/).filter(Boolean);
    // Accept 6, 12, or up to 24 words (in case of duplicate pastes)
    const len = words.length <= 6 ? 6 : words.length <= 12 ? 12 : 6;
    setLoginLen(len);
    const next = Array(12).fill("");
    words.slice(0, len).forEach((w, i) => { next[i] = w.toLowerCase().replace(/[^a-záéíóúüñ]/gi, ""); });
    setInputs(next);
    // Focus first empty input after paste
    requestAnimationFrame(() => {
      const firstEmpty = next.findIndex(w => !w);
      if (firstEmpty >= 0 && firstEmpty < len) inputRefs.current[firstEmpty]?.focus();
    });
  };

  const handleLoginSubmit = async () => {
    const activeWords = inputs.slice(0, loginLen).map(w => w.trim().toLowerCase());
    if (activeWords.some(w => !w)) { setLoginError("Completa todas las palabras antes de continuar."); return; }
    setLoading(true);
    try {
      const res = await api.loginUser(activeWords.join(' '));
      if (res.error) {
        setLoginError(res.error);
      } else if (res.data?.exists) {
        onAuth(res.data.user_id, res.data.short_id, activeWords.join(' '));
      } else {
        setLoginError('Frase semilla no encontrada. ¿Quieres crear una cuenta nueva?');
      }
    } catch {
      setLoginError('Error de conexión con el servidor');
    }
    setLoading(false);
  };

  const handleBack = () => {
    if (flow === "create-length") setFlow("home");
    else if (flow === "create-show") setFlow("create-length");
    else if (flow === "create-confirm") setFlow("create-show");
    else if (flow === "login") setFlow("home");
  };

  const canContinueToConfirm = confirmed;

  return (
    <motion.div
      className="relative flex flex-col items-center justify-center w-full h-full overflow-y-auto"
      animate={{ backgroundColor: C.bg }}
      transition={{ duration: 0.5 }}
      style={{ scrollbarWidth: "none", overscrollBehavior: "none" }}
    >
      {/* top bar */}
      <div className="absolute top-0 left-0 right-0 flex items-center justify-between px-5 py-5 z-10">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg flex items-center justify-center"
            style={{ background: "rgba(94,142,255,0.15)", border: "1px solid rgba(94,142,255,0.35)" }}>
            <span style={{ fontSize: 12, color: C.accent }}>✦</span>
          </div>
          <span className="text-sm" style={{ color: C.accent }}>Are</span>
        </div>
        <button onClick={onToggleTheme} title={theme === "dark" ? "Modo claro" : "Modo oscuro"}
          className="flex items-center justify-center w-8 h-8 rounded-full cursor-pointer transition-all"
          style={{ background: "rgba(94,142,255,0.1)", border: "1px solid rgba(94,142,255,0.25)", color: C.accent }}
        >
          <AnimatePresence mode="wait">
            {theme === "dark"
              ? <motion.div key="s" initial={{ rotate: -30, opacity: 0 }} animate={{ rotate: 0, opacity: 1 }} exit={{ rotate: 30, opacity: 0 }} transition={{ duration: 0.2 }}><Sun size={14} /></motion.div>
              : <motion.div key="m" initial={{ rotate: 30, opacity: 0 }} animate={{ rotate: 0, opacity: 1 }} exit={{ rotate: -30, opacity: 0 }} transition={{ duration: 0.2 }}><Moon size={14} /></motion.div>
            }
          </AnimatePresence>
        </button>
      </div>

      {/* back button */}
      <AnimatePresence>
        {flow !== "home" && (
          <motion.button initial={{ opacity: 0, x: -8 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -8 }}
            onClick={handleBack}
            className="absolute top-16 left-5 flex items-center gap-1.5 text-xs cursor-pointer transition-all"
            style={{ color: C.sub }}
          >
            <ChevronLeft size={14} /> Volver
          </motion.button>
        )}
      </AnimatePresence>

      {/* ── screens ── */}
      <div className="w-full max-w-sm px-4 sm:px-5 py-16 sm:py-20 flex flex-col items-center gap-5 sm:gap-6" style={{ paddingTop: "calc(4rem + env(safe-area-inset-top, 0px))", paddingBottom: "calc(4rem + env(safe-area-inset-bottom, 0px))" }}>
        <AnimatePresence mode="wait">

          {/* HOME */}
          {flow === "home" && (
            <motion.div key="home" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -20 }}
              transition={{ duration: 0.35 }} className="w-full flex flex-col items-center gap-6">

              <div className="flex flex-col items-center gap-3 text-center">
                <motion.div className="w-16 h-16 rounded-2xl flex items-center justify-center"
                  style={{ background: "linear-gradient(135deg, #3d6fff, #a78bf5)" }}
                  animate={{ boxShadow: ["0 0 24px rgba(94,142,255,0.3)", "0 0 40px rgba(94,142,255,0.5)", "0 0 24px rgba(94,142,255,0.3)"] }}
                  transition={{ duration: 2.5, repeat: Infinity, ease: "easeInOut" }}
                >
                  <ShieldCheck size={28} color="#fff" />
                </motion.div>
                <h1 className="text-xl" style={{ color: C.text, letterSpacing: "-0.02em" }}>Bienvenido a Are</h1>
                <p className="text-sm leading-relaxed" style={{ color: C.sub }}>
                  Tu identidad está protegida por una frase semilla. Nadie más puede acceder a tu cuenta.
                </p>
              </div>

              <div className="w-full flex flex-col gap-2.5 sm:gap-3">
                <button onClick={() => setFlow("create-length")}
                  className="w-full flex items-center justify-between px-5 py-4 rounded-2xl cursor-pointer transition-all duration-200 group"
                  style={{ background: C.btnBg, color: C.btnText }}
                  onMouseEnter={e => (e.currentTarget as HTMLButtonElement).style.opacity = "0.9"}
                  onMouseLeave={e => (e.currentTarget as HTMLButtonElement).style.opacity = "1"}
                >
                  <div className="text-left">
                    <p className="text-sm">Crear cuenta nueva</p>
                    <p className="text-xs mt-0.5 opacity-70">Genera una frase semilla segura</p>
                  </div>
                  <ArrowRight size={18} className="flex-shrink-0" />
                </button>

                <button onClick={() => { setInputs(Array(12).fill("")); setFlow("login"); }}
                  className="w-full flex items-center justify-between px-5 py-4 rounded-2xl cursor-pointer transition-all duration-200"
                  style={{ background: C.surface, border: `1px solid ${C.surfaceBorder}`, color: C.text }}
                  onMouseEnter={e => { (e.currentTarget as HTMLButtonElement).style.borderColor = "rgba(94,142,255,0.4)"; }}
                  onMouseLeave={e => { (e.currentTarget as HTMLButtonElement).style.borderColor = C.surfaceBorder; }}
                >
                  <div className="text-left">
                    <p className="text-sm">Ya tengo cuenta</p>
                    <p className="text-xs mt-0.5" style={{ color: C.sub }}>Ingresa tu frase semilla</p>
                  </div>
                  <ArrowRight size={18} className="flex-shrink-0" style={{ color: C.sub }} />
                </button>
              </div>

              <p className="text-xs text-center" style={{ color: C.sub }}>
                Are no almacena tus datos. Tu frase es tu clave.
              </p>
            </motion.div>
          )}

          {/* CREATE — choose length */}
          {flow === "create-length" && (
            <motion.div key="create-length" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -20 }}
              transition={{ duration: 0.35 }} className="w-full flex flex-col gap-5">
              <div>
                <h2 className="text-lg" style={{ color: C.text, letterSpacing: "-0.02em" }}>Elige la longitud</h2>
                <p className="text-sm mt-1" style={{ color: C.sub }}>Más palabras = más seguridad.</p>
              </div>
              <div className="flex flex-col gap-3">
                {([6, 12] as const).map(len => (
                  <button key={len} onClick={() => generate(len)}
                    className="flex items-center justify-between px-5 py-4 rounded-2xl cursor-pointer transition-all duration-200"
                    style={{ background: C.surface, border: `1px solid ${C.surfaceBorder}`, color: C.text }}
                    onMouseEnter={e => { (e.currentTarget as HTMLButtonElement).style.borderColor = C.accent; (e.currentTarget as HTMLButtonElement).style.color = C.accent; }}
                    onMouseLeave={e => { (e.currentTarget as HTMLButtonElement).style.borderColor = C.surfaceBorder; (e.currentTarget as HTMLButtonElement).style.color = C.text; }}
                  >
                    <div className="text-left">
                      <p className="text-sm">{len} palabras</p>
                      <p className="text-xs mt-0.5" style={{ color: C.sub }}>{len === 6 ? "Básico · Fácil de recordar" : "Recomendado · Máxima seguridad"}</p>
                    </div>
                    <span className="text-xs px-2 py-1 rounded-full" style={{ background: len === 12 ? "rgba(94,142,255,0.15)" : C.badge, color: len === 12 ? C.accent : C.badgeText }}>
                      {len === 12 ? "✦ Óptimo" : "Rápido"}
                    </span>
                  </button>
                ))}
              </div>
            </motion.div>
          )}

          {/* CREATE — show phrase */}
          {flow === "create-show" && (
            <motion.div key="create-show" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -20 }}
              transition={{ duration: 0.35 }} className="w-full flex flex-col gap-5">
              <div>
                <h2 className="text-lg" style={{ color: C.text, letterSpacing: "-0.02em" }}>Tu frase semilla</h2>
                <p className="text-sm mt-1" style={{ color: C.sub }}>
                  Guárdala en un lugar seguro. <strong>No la compartas con nadie.</strong>
                </p>
              </div>

              {/* warning */}
              <div className="flex items-start gap-3 px-4 py-3 rounded-xl" style={{ background: C.warning, border: `1px solid ${C.warningBorder}` }}>
                <AlertTriangle size={15} style={{ color: C.warningText, flexShrink: 0, marginTop: 1 }} />
                <p className="text-xs leading-relaxed" style={{ color: C.warningText }}>
                  Si pierdes esta frase, no podrás recuperar tu cuenta. Are no guarda copias.
                </p>
              </div>

              {/* phrase grid */}
              <div className="relative">
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                  {phrase.map((w, i) => (
                    <div key={i} className="flex items-center gap-1.5 px-3 py-2.5 rounded-xl"
                      style={{ background: C.surface, border: `1px solid ${C.surfaceBorder}` }}>
                      <span className="text-xs flex-shrink-0" style={{ color: C.sub, minWidth: 16 }}>{i + 1}.</span>
                      <span className="text-sm" style={{ color: hidden ? "transparent" : C.text, filter: hidden ? "blur(6px)" : "none", transition: "filter 0.3s, color 0.3s", userSelect: hidden ? "none" : "text" }}>
                        {w}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {/* actions */}
              <div className="flex gap-2">
                <button onClick={() => setHidden(h => !h)}
                  className="flex-1 flex items-center justify-center gap-2 py-2.5 rounded-xl cursor-pointer transition-all text-sm"
                  style={{ background: C.surface, border: `1px solid ${C.surfaceBorder}`, color: C.sub }}>
                  {hidden ? <Eye size={14} /> : <EyeOff size={14} />}
                  {hidden ? "Mostrar" : "Ocultar"}
                </button>
                <button onClick={() => generate(phraseLen)}
                  className="flex-1 flex items-center justify-center gap-2 py-2.5 rounded-xl cursor-pointer transition-all text-sm"
                  style={{ background: C.surface, border: `1px solid ${C.surfaceBorder}`, color: C.sub }}>
                  <RefreshCw size={14} /> Nueva
                </button>
                <button onClick={handleCopy}
                  className="flex-1 flex items-center justify-center gap-2 py-2.5 rounded-xl cursor-pointer transition-all text-sm"
                  style={{ background: copied ? "rgba(0,200,120,0.12)" : C.surface, border: `1px solid ${copied ? "rgba(0,200,120,0.35)" : C.surfaceBorder}`, color: copied ? "#00c878" : C.sub }}>
                  {copied ? <Check size={14} /> : <Copy size={14} />}
                  {copied ? "Copiado" : "Copiar"}
                </button>
              </div>

              {/* confirm checkbox */}
              <label className="flex items-start gap-2.5 sm:gap-3 cursor-pointer">
                <div className="relative mt-0.5 flex-shrink-0">
                  <input type="checkbox" className="sr-only" checked={confirmed} onChange={e => setConfirmed(e.target.checked)} />
                  <div className="w-5 h-5 rounded-md flex items-center justify-center transition-all"
                    style={{ background: confirmed ? C.accent : C.surface, border: `1.5px solid ${confirmed ? C.accent : C.surfaceBorder}` }}>
                    {confirmed && <Check size={11} color="#fff" strokeWidth={3} />}
                  </div>
                </div>
                <p className="text-sm leading-relaxed" style={{ color: C.sub }}>
                  He guardado mi frase semilla en un lugar seguro y entiendo que no podré recuperarla si la pierdo.
                </p>
              </label>

              <button onClick={() => setFlow("create-confirm")} disabled={!canContinueToConfirm}
                className="w-full flex items-center justify-center gap-2 py-3.5 rounded-2xl cursor-pointer transition-all text-sm disabled:opacity-35 disabled:cursor-not-allowed"
                style={{ background: C.btnBg, color: C.btnText }}>
                Continuar <ArrowRight size={15} />
              </button>
            </motion.div>
          )}

          {/* CREATE — confirm phrase */}
          {flow === "create-confirm" && (
            <ConfirmPhrase key="confirm" phrase={phrase} C={C} onSuccess={onAuth} />
          )}

          {/* LOGIN */}
          {flow === "login" && (
            <motion.div key="login" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -20 }}
              transition={{ duration: 0.35 }} className="w-full flex flex-col gap-5">
              <div>
                <h2 className="text-lg" style={{ color: C.text, letterSpacing: "-0.02em" }}>Ingresa tu frase semilla</h2>
                <p className="text-sm mt-1" style={{ color: C.sub }}>Puedes pegarla completa o escribir palabra por palabra.</p>
              </div>

              {/* length toggle */}
              <div className="flex gap-2">
                {([6, 12] as const).map(len => (
                  <button key={len} onClick={() => { setLoginLen(len); setInputs(Array(12).fill("")); setLoginError(""); }}
                    className="flex-1 py-2 rounded-xl text-sm cursor-pointer transition-all"
                    style={{ background: loginLen === len ? C.accent : C.surface, color: loginLen === len ? "#fff" : C.sub, border: `1px solid ${loginLen === len ? C.accent : C.surfaceBorder}` }}>
                    {len} palabras
                  </button>
                ))}
              </div>

              {/* word inputs */}
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                {Array.from({ length: loginLen }).map((_, i) => (
                  <div key={i} className="relative">
                    <span className="absolute left-2 top-1/2 -translate-y-1/2 text-xs" style={{ color: C.sub }}>{i + 1}.</span>
                    <input
                      ref={el => { inputRefs.current[i] = el; }}
                      value={inputs[i]}
                      onChange={e => handleLoginInput(i, e.target.value)}
                      onPaste={handleLoginPaste}
                      onKeyDown={e => {
                        if (e.key === "Backspace" && !inputs[i] && i > 0) inputRefs.current[i - 1]?.focus();
                        if (e.key === " ") { e.preventDefault(); if (i < loginLen - 1) inputRefs.current[i + 1]?.focus(); }
                      }}
                      placeholder="word"
                      className="w-full pl-6 pr-2 py-2.5 rounded-xl text-sm outline-none"
                      style={{ background: C.input, border: `1px solid ${inputs[i] ? C.accent + "55" : C.inputBorder}`, color: C.text, caretColor: C.accent }}
                      spellCheck={false}
                      autoComplete="off"
                    />
                  </div>
                ))}
              </div>

              {loginError && (
                <motion.p initial={{ opacity: 0, y: -4 }} animate={{ opacity: 1, y: 0 }} className="text-xs" style={{ color: "#ff4e4e" }}>
                  {loginError}
                </motion.p>
              )}

              <button onClick={handleLoginSubmit} disabled={loading}
                className="w-full flex items-center justify-center gap-2 py-3.5 rounded-2xl cursor-pointer transition-all text-sm disabled:opacity-50"
                style={{ background: C.btnBg, color: C.btnText }}
              >
                {loading ? 'Verificando…' : <>Acceder <ArrowRight size={15} /></>}
              </button>
            </motion.div>
          )}

        </AnimatePresence>
      </div>
    </motion.div>
  );
}

/* ── Confirm phrase sub-screen ───────────────────────────────────────── */
function ConfirmPhrase({ phrase, C, onSuccess }: { phrase: string[]; C: typeof T["dark"]; onSuccess: (userId: string, shortId: string, phrase: string) => void }) {
  const positions = useRef<number[]>(
    [...Array(phrase.length).keys()].sort(() => Math.random() - 0.5).slice(0, Math.min(4, phrase.length))
  ).current;

  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [error, setError]     = useState("");
  const [success, setSuccess] = useState(false);
  const [loading, setLoading] = useState(false);

  const handleCheck = async () => {
    const wrong = positions.find(i => (answers[i] ?? "").trim().toLowerCase() !== phrase[i].toLowerCase());
    if (wrong !== undefined) { setError(`La palabra ${wrong + 1} no es correcta. Inténtalo de nuevo.`); return; }
    setLoading(true);
    try {
      const res = await api.createUser(phrase.join(' '));
      if (res.error) {
        setError(res.error);
      } else if (res.data) {
        setSuccess(true);
        setTimeout(() => onSuccess(res.data.user_id, res.data.short_id, phrase.join(' ')), 700);
      }
    } catch {
      setError('Error al crear la cuenta. Verifica la conexión con el servidor.');
    }
    setLoading(false);
  };

  return (
    <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -20 }}
      transition={{ duration: 0.35 }} className="w-full flex flex-col gap-5">
      <div>
        <h2 className="text-lg" style={{ color: C.text, letterSpacing: "-0.02em" }}>Confirma tu frase</h2>
        <p className="text-sm mt-1" style={{ color: C.sub }}>Escribe las palabras que faltan para verificar que la guardaste correctamente.</p>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
        {phrase.map((word, i) => {
          const isBlank = positions.includes(i);
          return isBlank ? (
            <div key={i} className="relative">
              <span className="absolute left-2 top-1/2 -translate-y-1/2 text-xs z-10" style={{ color: C.sub }}>{i + 1}.</span>
              <input
                value={answers[i] ?? ""}
                onChange={e => { setAnswers(a => ({ ...a, [i]: e.target.value })); setError(""); }}
                placeholder="···"
                className="w-full pl-6 pr-2 py-2.5 rounded-xl text-sm outline-none"
                style={{
                  background: success ? "rgba(0,200,120,0.1)" : C.input,
                  border: `1px solid ${error && (answers[i] ?? "").trim().toLowerCase() !== word.toLowerCase() ? "#ff4e4e66" : answers[i] ? C.accent + "55" : C.inputBorder}`,
                  color: C.text, caretColor: C.accent,
                }}
                spellCheck={false} autoComplete="off"
              />
            </div>
          ) : (
            <div key={i} className="flex items-center gap-1.5 px-3 py-2.5 rounded-xl"
              style={{ background: C.surface, border: `1px solid ${C.surfaceBorder}` }}>
              <span className="text-xs flex-shrink-0" style={{ color: C.sub }}>{i + 1}.</span>
              <span className="text-sm truncate" style={{ color: C.text }}>{word}</span>
            </div>
          );
        })}
      </div>

      {error && (
        <motion.p initial={{ opacity: 0, y: -4 }} animate={{ opacity: 1, y: 0 }} className="text-xs" style={{ color: "#ff4e4e" }}>{error}</motion.p>
      )}              <button onClick={handleCheck}
        disabled={positions.some(i => !answers[i]?.trim()) || success || loading}
        className="w-full flex items-center justify-center gap-2 py-3.5 rounded-2xl cursor-pointer transition-all text-sm disabled:opacity-35 disabled:cursor-not-allowed"
        style={{ background: success ? "#00c878" : C.btnBg, color: "#fff" }}>
        {loading ? 'Creando cuenta…' : success ? <><Check size={15} /> ¡Verificado!</> : <>Verificar <ArrowRight size={15} /></>}
      </button>
    </motion.div>
  );
}
