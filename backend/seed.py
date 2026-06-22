"""
Seed phrase system — like a crypto wallet but for AI identity.

The seed phrase:
1. Is a mnemonic phrase (BIP39-style) in Spanish
2. Gets hashed with SHA-256 to produce a seed integer
3. The seed integer initializes the neural network weights deterministically
4. Same phrase = same initial AI "personality"
5. Different phrase = completely different AI

This means the seed phrase IS the AI's identity at birth.
"""

import hashlib
import secrets
from typing import Optional

# ── Spanish BIP39-style wordlist (822 words) ──
WORDLIST_ES = [
    "ábaco", "abrazo", "abrir", "abuelo", "acción", "aceite", "ácido", "acoso",
    "actriz", "acudir", "adobe", "adorno", "afecto", "agente", "agosto", "agrado",
    "ahorro", "airoso", "ajeno", "álamo", "alarma", "álbum", "alcoba", "aldea",
    "alerta", "algo", "aliado", "alivio", "almeja", "almond", "alpaca", "altar",
    "alteza", "alumno", "amargo", "amigo", "amparar", "ancla", "ancho", "ángel",
    "ánimo", "anoche", "antena", "antojo", "anzuelo", "apodo", "árbol", "arcilla",
    "ardid", "ardor", "arena", "arista", "arma", "aroma", "arpa", "arroyo",
    "arte", "asco", "asilo", "asno", "astro", "átomo", "audaz", "aurora",
    "avance", "avena", "avestruz", "avión", "ayuda", "azahar", "azúcar", "azul",
    "bailar", "balcón", "banco", "baño", "barco", "barrio", "arroz", "besar",
    "bestia", "bifaz", "bingo", "blanco", "bloque", "boca", "bolsa", "bonito",
    "borrar", "bosque", "bravo", "brazo", "brillo", "brisa", "broma", "bronca",
    "brotar", "bruja", "buceo", "bufete", "burla", "buscar", "cabal", "cabeza",
    "cacao", "cadena", "caído", "caldo", "calor", "camino", "campo", "canal",
    "caña", "caoba", "capaz", "careta", "carga", "carpa", "carta", "caspa",
    "catedral", "caucho", "cebra", "celda", "cena", "centro", "cerdo", "cereza",
    "cesto", "chalet", "chalupa", "charco", "chiste", "ciervo", "cifra", "cima",
    "cincel", "circo", "cisne", "ciudad", "claro", "clavo", "cliente", "clima",
    "cobrar", "cobre", "coche", "coger", "cohete", "colmena", "colmo", "colón",
    "combo", "cometa", "cómodo", "compra", "concha", "cóndor", "conejo", "conga",
    "copa", "cordón", "corona", "correr", "corteza", "cosmos", "cráneo", "crecer",
    "cripta", "crisol", "cristal", "crónica", "crudo", "cuadro", "cuarto", "cubrir",
    "cuerno", "cuerpo", "cúpula", "dardo", "debate", "decir", "delfín", "delta",
    "denso", "deseo", "deuda", "diente", "dieta", "dinero", "disco", "disfraz",
    "doblar", "dócil", "dorado", "dragón", "duende", "dulce", "duna", "dúo",
    "durazno", "eclipse", "edén", "editor", "efecto", "efigie", "ejemplo", "elástico",
    "elegir", "elote", "embudo", "empuje", "encaje", "encina", "enredo", "ensayo",
    "entrar", "envase", "enzima", "época", "equipo", "error", "esbozo", "escala",
    "esfera", "eslabón", "espejo", "espiga", "espuma", "estado", "estilo", "estrella",
    "ético", "evidencia", "exacto", "examen", "éxito", "fábula", "fácil", "fajín",
    "faro", "favor", "fénix", "fiebre", "fiera", "finca", "flecha", "flor",
    "flujo", "fobia", "fósforo", "fragua", "franja", "frase", "fresco", "frío",
    "fruto", "fuego", "fuente", "fuerza", "fulgor", "gacela", "galope", "gamba",
    "gancho", "gaviota", "gema", "genio", "gestión", "girar", "globo", "gnomo",
    "golfo", "goma", "gorila", "gota", "grano", "grasa", "grieta", "grillo",
    "gruta", "guante", "guardia", "guía", "hábil", "halcón", "harina", "hélice",
    "hielo", "hierro", "hipnosis", "hogar", "honrar", "hongo", "horizonte", "hueso",
    "huevo", "humor", "ideal", "idioma", "iglesia", "ígneo", "imán", "impacto",
    "índigo", "indio", "inédito", "inerte", "inflar", "ingenio", "intacto", "iridio",
    "isla", "jabón", "jaguar", "jarra", "jaula", "joya", "jungla", "karma",
    "koala", "lámpara", "lanza", "lápiz", "larva", "lava", "leal", "lecho",
    "légamo", "lema", "lente", "leona", "libélula", "libro", "licor", "liebre",
    "lienzo", "límite", "lince", "linterna", "llave", "lluvia", "lógica", "loma",
    "lucero", "luna", "lustre", "maceta", "madera", "magia", "maleta", "mango",
    "mantra", "mañana", "mapa", "máquina", "marca", "mármol", "mástil", "médula",
    "mejilla", "melón", "mente", "merma", "metal", "método", "miedo", "miel",
    "mimbre", "mineral", "mirto", "mística", "molécula", "molino", "morado", "motor",
    "muelle", "mundo", "música", "nativo", "niebla", "nube", "nuez", "nieve",
    "noche", "nombre", "novela", "nudo", "nuevo", "oasis", "oblea",
    "obra", "océano", "ocio", "ocre", "oficio", "ojo", "ola", "oliva",
    "olor", "olvido", "ópera", "ópalo", "opción", "óptimo", "orbe", "órbita",
    "orden", "oreja", "origen", "oro", "oso", "otoño", "otro", "óxido",
    "oxígeno", "pabellón", "pacífico", "pacto", "padre", "página", "pájaro", "palabra",
    "palma", "pan", "panda", "panorama", "papel", "paquete", "par", "paraíso",
    "parque", "parte", "paso", "pastel", "pausa", "paz", "pecho", "pedal",
    "pedir", "peine", "peldaño", "pelea", "pelo", "pena", "péndulo", "pensar",
    "pequeño", "pera", "perder", "perfil", "perla", "perro", "persona", "pez",
    "piano", "pie", "piedra", "piel", "pilar", "pino", "pintura", "pirata",
    "placer", "plan", "planta", "plata", "playa", "plaza", "pluma", "pobre",
    "poder", "poema", "policía", "polvo", "pompa", "poner", "porción", "portal",
    "pose", "postre", "prado", "precio", "pregunta", "premio", "prensa", "prever",
    "prima", "príncipe", "prisa", "probar", "profe", "pronto", "propio", "próximo",
    "prueba", "pueblo", "puente", "puerta", "puerto", "pulso", "punto", "puro",
    "quedar", "queja", "quemar", "querer", "queso", "quiebra", "química", "quinto",
    "quitar", "ráfaga", "rama", "ramo", "rango", "rapidez", "raro", "rasgo",
    "rastro", "rato", "rayo", "raíz", "real", "rebelde", "receta", "recibo",
    "recreo", "red", "reflejo", "regalo", "régimen", "regla", "reino", "reír",
    "reja", "relieve", "reloj", "remo", "rendija", "renovar", "renta", "reparar",
    "repente", "res", "resto", "retrato", "reunión", "revés", "rey", "rezar",
    "rico", "riel", "riesgo", "rima", "río", "risa", "ritmo", "rito",
    "roble", "roca", "rodar", "roder", "rojo", "rombo", "ronda", "ropa",
    "rosa", "rostro", "rudo", "rueda", "ruego", "ruido", "ruta", "saber",
    "sabio", "sabor", "sacro", "saga", "sal", "sala", "saldo", "salir",
    "salón", "salud", "salvaje", "sangre", "sano", "santo", "sastre", "sátira",
    "selva", "semana", "sello", "senda", "sentir", "señal", "ser",
    "serie", "sermón", "serpiente", "siembra", "siesta", "siglo", "signo", "sílaba",
    "silencio", "silla", "símbolo", "simio", "simpatía", "simple", "sin", "sirena",
    "sistema", "sitio", "sobra", "sobre", "socio", "soda", "sol", "solapa",
    "soldado", "soledad", "solicitud", "sombra", "son", "sonido", "sopa", "soplar",
    "sorpresa", "soso", "sostén", "sótano", "suave", "subir", "suceso", "sudor",
    "suelo", "sueño", "suerte", "sufrir", "sujeto", "suma", "superior", "sur",
    "surgir", "suyo", "tabla", "tabú", "tacto", "tajo", "talón", "tamaño",
    "tambor", "tangente", "tanque", "tapa", "taquilla", "tarde", "tarifa", "tarjeta",
    "tarta", "taza", "teatro", "techo", "tela", "telar", "tema", "temblor",
    "tempo", "tender", "tener", "tensión", "teoría", "tercio", "terminar", "ternura",
    "terreno", "tesis", "tesoro", "testigo", "texto", "tibio", "tiempo", "tierra",
    "tijera", "timbre", "tinta", "tío", "típico", "tirar", "título", "tocar",
    "todavía", "toga", "tomar", "tono", "tonto", "topar", "toque", "torre",
    "torso", "torta", "tos", "toser", "total", "tóxico", "traba", "traer",
    "tragar", "traje", "trama", "tranco", "trato", "trazo", "trecho", "tregua",
    "tren", "trenza", "tres", "triángulo", "tribu", "trigo", "trino", "tripa",
    "triste", "triunfo", "trofeo", "trono", "tropa", "trote", "trozo", "truco",
    "trueno", "truncar", "túnel", "turbo", "turista", "turno", "tuvo", "uña",
    "unidad", "unir", "universo", "uno", "urbe", "usar", "uso", "usted",
    "útil", "vacante", "vacío", "vagar", "vago", "valer", "valle", "valor",
    "vals", "vapor", "vaquero", "vara", "variar", "varios", "vaso", "vecino",
    "vector", "veda", "vehículo", "vela", "veloz", "vena", "vencer", "vender",
    "venir", "venta", "venus", "ver", "verbo", "verdad", "verde", "verso",
    "vestir", "vez", "vía", "viajar", "vicio", "victoria", "vida", "video",
    "viento", "vientre", "vigor", "vino", "violín", "virgen", "virtud", "visión",
    "visita", "vista", "vitral", "viuda", "vivir", "vocal", "volar", "volcán",
    "volumen", "volver", "voto", "voz", "vuelo", "vuelta", "yacer", "yate",
    "yegua", "yelmo", "yema", "yermo", "yeso", "yo", "zafiro", "zona",
]

# ── English BIP39-style wordlist (822 words) ──
WORDLIST_EN = [
    "ability", "about", "absent", "absorb", "abstract", "abuse", "accept", "access",
    "accident", "account", "achieve", "acid", "acoustic", "acquire", "across", "action",
    "actor", "actress", "actual", "adapt", "add", "adjust", "admit", "adopt",
    "adult", "advance", "advice", "affair", "afford", "afraid", "agent", "agree",
    "ahead", "alarm", "album", "alert", "alien", "align", "alive", "alley",
    "allow", "almost", "alone", "along", "aloud", "alter", "always", "amaze",
    "amount", "ample", "amuse", "anchor", "angel", "anger", "angle", "animal",
    "ankle", "announce", "annual", "another", "answer", "anyone", "anyway", "apart",
    "apology", "appear", "apple", "apply", "april", "arena", "argue", "arise",
    "armor", "army", "aroma", "around", "arrange", "arrest", "arrive", "arrow",
    "article", "artist", "ashore", "aside", "asleep", "assist", "assume", "assure",
    "athlete", "atlas", "atom", "attack", "attend", "attract", "auction", "august",
    "aunt", "author", "auto", "autumn", "avenue", "average", "avoid", "awake",
    "award", "aware", "awful", "bacon", "badge", "bagel", "baker", "balance",
    "balloon", "bamboo", "banana", "banner", "barber", "barely", "bargain", "barrel",
    "basic", "basket", "battle", "beach", "beacon", "beauty", "become", "before",
    "begin", "behave", "behind", "believe", "below", "bench", "benefit", "beside",
    "better", "beyond", "bicycle", "bidding", "bigger", "billion", "binder", "biology",
    "bishop", "bitter", "blade", "blame", "blanket", "blast", "blaze", "bleed",
    "blend", "bless", "blind", "block", "blood", "bloom", "blues", "board",
    "boast", "bonus", "book", "boost", "border", "boring", "borrow", "bottle",
    "bottom", "bounce", "bowl", "brain", "branch", "brand", "brave", "bread",
    "break", "breath", "brick", "bridge", "brief", "bright", "bring", "broad",
    "broken", "bronze", "bubble", "bucket", "budget", "buffer", "build", "bullet",
    "bundle", "burden", "burger", "burst", "bushel", "button", "buyer", "cabin",
    "cable", "cactus", "cage", "cake", "camera", "campus", "cancel", "candle",
    "canvas", "canyon", "carbon", "career", "cargo", "carpet", "carry", "case",
    "castle", "casual", "catch", "cattle", "caught", "causal", "cavity", "cease",
    "census", "center", "cereal", "change", "chaos", "charge", "charm", "cheap",
    "check", "cheese", "cherry", "chest", "chicken", "chief", "child", "choice",
    "choose", "chunk", "church", "circle", "citizen", "civil", "claim", "clash",
    "class", "clause", "clay", "clean", "clerk", "clever", "click", "client",
    "cliff", "climb", "clinic", "clock", "clone", "close", "cloth", "cloud",
    "clown", "club", "clue", "coach", "coast", "cocoa", "code", "coffee",
    "coil", "collar", "colony", "column", "combat", "comedy", "commit", "common",
    "compel", "comply", "concept", "concern", "condo", "conduct", "congo", "consul",
    "contact", "contain", "contest", "context", "control", "convert", "cook",
    "copper", "copy", "coral", "corner", "corona", "correct", "cotton", "couch",
    "count", "couple", "course", "cousin", "cover", "coyote", "crack", "cradle",
    "craft", "crash", "crawl", "crazy", "cream", "credit", "creek", "crew",
    "crime", "crisis", "crisp", "critic", "crop", "cross", "crowd", "crown",
    "crucial", "cruel", "crush", "crystal", "cubic", "cult", "culture", "cupboard",
    "curious", "current", "curtain", "curve", "cushion", "custom", "cute", "cycle",
    "dad", "damage", "dance", "danger", "daring", "dark", "dash", "data",
    "date", "daughter", "dawn", "day", "deal", "debate", "debris", "decade",
    "december", "decide", "declare", "decline", "decoy", "decree", "deduct", "defeat",
    "defend", "define", "degree", "delay", "delight", "deliver", "demand", "denial",
    "dense", "deny", "depart", "depend", "depict", "deploy", "deposit", "deputy",
    "derive", "desert", "design", "desire", "desktop", "despair", "destroy", "detail",
    "detect", "develop", "device", "devote", "diagram", "dialogue", "diamond", "differ",
    "digest", "dilemma", "dinner", "diploma", "direct", "dirt", "disable", "disco",
    "discuss", "disease", "dismiss", "display", "dispute", "distant", "diverse", "divide",
    "doctor", "document", "dollar", "domain", "donate", "donkey", "donor", "double",
    "doubt", "dove", "downtown", "dragon", "drama", "drastic", "draw", "dream",
    "dress", "drift", "drink", "drive", "drop", "drum", "drunk", "dry",
    "duck", "dumb", "dune", "during", "dust", "dutch", "duty", "dwarf",
    "dynamic", "eager", "eagle", "early", "earth", "easily", "eastern", "echo",
    "ecology", "economy", "edge", "edition", "editor", "educate", "effect", "effort",
    "either", "elbow", "elder", "electric", "elegant", "element", "elephant", "elite",
    "else", "embrace", "emerge", "emotion", "employ", "empty", "enable", "endless",
    "enforce", "engage", "engine", "enjoy", "enormous", "enough", "ensure", "enter",
    "entire", "entry", "envelope", "episode", "equal", "equip", "erase", "erode",
    "error", "erupt", "escape", "essay", "estate", "evade", "evening", "evident",
    "evil", "evolve", "exact", "examine", "example", "exceed", "exchange", "excite",
    "excuse", "execute", "exercise", "exhaust", "exhibit", "exotic", "expand", "expect",
    "expense", "expert", "explain", "explore", "export", "extend", "extra", "extreme",
    "fabric", "facial", "factor", "factor", "fade", "fail", "faint", "fair",
    "faith", "false", "fame", "fancy", "fantasy", "fashion", "fatal", "fault",
    "favor", "feast", "feature", "federal", "feeble", "fellow", "female", "fence",
    "ferry", "fever", "fiber", "fiction", "field", "fifteen", "firm", "fiscal",
    "fitness", "fix", "flag", "flame", "flash", "flavor", "flee", "fleet",
    "flesh", "flex", "flick", "float", "flock", "flood", "flour", "flower",
    "fluid", "flush", "focus", "fog", "fold", "folk", "follow", "force",
    "forest", "forget", "formal", "format", "former", "fossil", "foster", "found",
    "fox", "fragile", "frame", "franchise", "frank", "fraud", "freedom", "freeze",
    "frequent", "fresh", "friend", "fringe", "frog", "frontier", "frost", "frozen",
    "fruit", "fuel", "fulfill", "full", "function", "fund", "funny", "fusion",
    "future", "gain", "galaxy", "gallery", "gamble", "gang", "gap", "garbage",
    "garden", "garlic", "gasoline", "gather", "gauge", "gaze", "gender", "general",
    "genius", "genre", "gentle", "genuine", "gesture", "ghost", "giant", "gift",
    "giggle", "ginger", "giraffe", "glacier", "glance", "glimpse", "global", "globe",
    "gloom", "glory", "glove", "glow", "glue", "goal", "golden", "good",
    "govern", "grab", "grace", "grade", "grain", "grand", "grant", "grape",
    "graph", "grasp", "grass", "gravity", "great", "green", "greet", "grief",
    "grill", "grin", "grip", "grocery", "ground", "group", "growth", "guarantee",
    "guard", "guess", "guest", "guide", "guilt", "guitar", "gun", "gym",
    "habit", "hair", "half", "hammer", "hamster", "hand", "happen", "happy",
    "harbor", "harden", "harvest", "hazard", "head", "health", "heart", "heavy",
    "hedge", "height", "hello", "helmet", "help", "hence", "herald", "herb",
    "heritage", "hero", "hidden", "high", "hike", "hill", "hint", "hippo",
    "history", "hobby", "hockey", "hold", "holiday", "hollow", "honest", "honey",
    "honor", "horizon", "horror", "horse", "host", "hotel", "hour", "hover",
    "hub", "huge", "human", "humor", "hundred", "hunger", "hunter", "hurry",
    "hurt", "husband", "hybrid", "ice", "icon", "ideal", "ignore", "illegal",
    "image", "imitate", "immense", "immune", "impact", "import", "impose", "improve",
    "impulse", "income", "indeed", "index", "indoor", "infant", "inform", "inherit",
    "initial", "inject", "injury", "inmate", "inner", "input", "inquiry", "insect",
    "insert", "inside", "insist", "insult", "insure", "intact", "intend", "intense",
    "intent", "invade", "invent", "invest", "invite", "invoice", "involve", "iron",
    "island", "isolate", "issue", "item", "ivory", "jacket", "jaguar", "jail",
    "jam", "jar", "jazz", "jeans", "jeep", "jelly", "jewel", "job",
    "join", "joke", "journal", "journey", "joy", "judge", "juice", "jump",
    "jungle", "junior", "jury", "justice", "justify", "kangaroo", "keen", "keep",
    "ketchup", "key", "kick", "kid", "kidney", "kind", "kingdom", "kiss",
    "kitchen", "kite", "kitten", "kiwi", "knee", "knife", "knock", "know",
    "label", "labor", "lace", "lack", "ladder", "lady", "lake", "lamp",
    "land", "language", "laptop", "large", "laser", "later", "laugh", "laundry",
    "lava", "lawn", "lawsuit", "layer", "lazy", "leader", "leaf", "league",
    "lean", "learn", "lecture", "legacy", "legal", "legend", "lemon", "lend",
    "length", "lesson", "letter", "level", "liable", "liberty", "library", "license",
    "life", "lift", "light", "limit", "link", "lion", "liquid", "listen",
    "little", "live", "lizard", "loan", "lobby", "local", "lock", "lodge",
    "logic", "logo", "lonely", "long", "loop", "lottery", "loud", "lounge",
    "love", "loyal", "lucky", "luggage", "lunar", "lunch", "lung", "luxury",
    "lyrics", "machine", "madam", "magazine", "magic", "maid", "mail", "main",
    "major", "maker", "malice", "mall", "mammal", "manage", "mango", "manner",
    "manor", "mantle", "manual", "maple", "marble", "march", "margin", "marine",
    "market", "marriage", "master", "match", "matter", "mature", "max", "mayor",
    "meadow", "meal", "measure", "meat", "mechanic", "media", "medley", "meeting",
    "melody", "member", "memory", "mental", "mentor", "menu", "merchant", "mercy",
    "merge", "merit", "merry", "mesh", "message", "metal", "method", "middle",
    "migrant", "mild", "mile", "milk", "mill", "mimic", "mind", "mineral",
    "minimal", "minor", "miracle", "mirror", "misery", "mission", "mistake", "mix",
    "mixture", "mobile", "model", "modify", "moment", "monitor", "monkey", "monster",
    "month", "moon", "moral", "more", "morning", "mortal", "mosquito", "mother",
    "motion", "motor", "mountain", "mouse", "mouth", "move", "movie", "mud",
    "mule", "multiply", "muscle", "museum", "music", "mutual", "mystery", "myth",
    "naive", "name", "narrow", "nation", "nature", "navy", "near", "neat",
    "neck", "need", "negative", "neglect", "neither", "nephew", "nerve", "nest",
    "network", "neutral", "never", "news", "next", "nice", "night", "noble",
    "noise", "nominee", "noodle", "normal", "north", "nose", "notable", "note",
    "notice", "notion", "novel", "now", "nuclear", "number", "nurse", "nut",
    "nylon", "object", "oblige", "obtain", "obvious", "occupy", "ocean", "october",
    "odds", "offend", "offer", "office", "often", "olive", "onion", "online",
    "only", "open", "opera", "opinion", "option", "orange", "orbit", "order",
    "organ", "origin", "ornate", "other", "outdoor", "outer", "output", "outside",
    "oval", "oven", "overlap", "owner", "oxygen", "oyster", "ozone", "pace",
    "packet", "paddle", "page", "paint", "pair", "palace", "palm", "panda",
    "panel", "panic", "panther", "paper", "parade", "parent", "parlor", "partner",
    "passage", "past", "pasta", "patch", "patient", "pattern", "pause", "pavement",
    "peace", "peak", "peanut", "peasant", "pebble", "peculiar", "pedal", "pelican",
    "penalty", "pencil", "people", "pepper", "perfect", "permit", "person", "petition",
    "phantom", "phase", "phone", "photo", "phrase", "physical", "piano", "pickle",
    "picture", "piece", "pigeon", "pillar", "pilot", "pine", "pioneer", "pipeline",
    "pirate", "pixel", "pizza", "planet", "plastic", "plateau", "player", "pleasure",
    "pledge", "plenty", "plot", "plugin", "plum", "plural", "pocket", "poetry",
    "point", "poison", "police", "policy", "polish", "pollen", "pond", "pool",
    "popular", "portal", "portion", "poster", "potato", "pottery", "poverty", "powder",
    "praise", "pray", "precise", "predict", "prefer", "prelude", "premium", "prepare",
    "preserve", "prevent", "preview", "price", "pride", "priest", "prince", "printer",
    "prison", "privacy", "private", "prize", "problem", "process", "produce", "profits",
    "program", "project", "promise", "promote", "proof", "proper", "prosper", "protect",
    "protein", "protest", "proud", "prove", "proxy", "psychic", "public", "pulse",
    "pumpkin", "punish", "pupil", "purchase", "purity", "purple", "purpose", "pursuit",
    "puzzle", "pyramid", "quality", "quantity", "quartz", "queen", "quest", "question",
    "quick", "quiet", "quit", "quote", "rabbit", "race", "radar", "radio",
    "rage", "raid", "rail", "rainbow", "rally", "ranch", "random", "range",
    "rapid", "rare", "rate", "rather", "raven", "raw", "reach", "reader",
    "ready", "real", "rebel", "receipt", "recent", "recipe", "record", "recover",
    "recruit", "red", "reduce", "reform", "region", "regret", "reject", "relate",
    "relief", "remain", "remark", "remedy", "remind", "remote", "remove", "rent",
    "repair", "repeat", "replace", "report", "request", "rescue", "resign", "resist",
    "resort", "result", "retain", "retire", "return", "reveal", "revenge", "review",
    "revolt", "reward", "rhythm", "ribbon", "ridge", "rifle", "right", "rigid",
    "ring", "riot", "ripe", "rise", "risk", "rival", "river", "roast",
    "robust", "rocket", "romance", "roof", "rookie", "room", "rose", "rotate",
    "rough", "round", "route", "royal", "rubber", "rude", "rug", "rule",
    "runway", "rural", "sad", "saddle", "safety", "sail", "sake", "salad",
    "salary", "salmon", "sample", "sandal", "sandwich", "satellite", "satisfy", "sauce",
    "save", "scale", "scan", "scare", "scatter", "scene", "schedule", "school",
    "science", "scissors", "scout", "scrap", "screen", "script", "scroll", "seal",
    "search", "season", "second", "secret", "section", "secure", "seed", "segment",
    "select", "self", "seminar", "senior", "sense", "sensor", "sentence", "series",
    "service", "session", "settle", "setup", "severe", "shade", "shadow", "shaft",
    "shake", "shallow", "shape", "share", "sharp", "shave", "shed", "shell",
    "sheriff", "shield", "shift", "shine", "ship", "shirt", "shock", "shoe",
    "shoot", "shop", "shore", "short", "shoulder", "shove", "shrimp", "shy",
    "sibling", "sick", "side", "siege", "sight", "signal", "silence", "silly",
    "silver", "similar", "simple", "since", "singer", "single", "sink", "sister",
    "situate", "six", "size", "sketch", "skill", "skull", "slab", "slave",
    "sleep", "slender", "slice", "slide", "slogan", "slow", "small", "smart",
    "smile", "smoke", "smooth", "snack", "snake", "snap", "soap", "soccer",
    "social", "sock", "soda", "soft", "solar", "soldier", "solid", "solve",
    "some", "sonic", "sort", "sound", "source", "space", "spare", "spatial",
    "speak", "special", "speed", "spell", "spend", "sphere", "spice", "spider",
    "spill", "spin", "spirit", "split", "spokes", "spoon", "sport", "spotlight",
    "spray", "spread", "spring", "square", "stable", "stadium", "staff", "stage",
    "stain", "stair", "stake", "stall", "stamp", "standard", "staple", "star",
    "stark", "start", "state", "static", "statue", "status", "steady", "steak",
    "steam", "steel", "steep", "steer", "stem", "step", "stereo", "stick",
    "stiff", "still", "stock", "stomach", "stone", "stool", "stop", "storage",
    "storm", "story", "stove", "strange", "strategy", "straw", "stream", "street",
    "stress", "stretch", "strike", "string", "strip", "stroke", "strong", "studio",
    "stuff", "style", "subject", "submit", "subtle", "success", "suffer", "sugar",
    "suggest", "suit", "summer", "summit", "sunset", "super", "supply", "support",
    "sure", "surface", "surge", "surplus", "surround", "survey", "survive", "suspect",
    "sustain", "swallow", "swamp", "swap", "swear", "sweet", "swift", "swing",
    "switch", "symbol", "symptom", "syndrom", "syrup", "system", "table", "tablet",
    "tackle", "tactic", "tag", "talent", "target", "task", "taste", "tattoo",
    "taxi", "teach", "team", "temple", "tenant", "tender", "tennis", "tension",
    "terminal", "terrace", "territory", "test", "text", "thank", "theme", "theory",
    "therapy", "thick", "thief", "thing", "think", "thirst", "thorn", "threat",
    "throne", "thunder", "ticket", "tide", "tiger", "timber", "tiny", "tissue",
    "title", "toast", "tobacco", "today", "token", "tolerate", "tomorrow", "tone",
    "tool", "topic", "tornado", "tortoise", "total", "touch", "tough", "tower",
    "toxic", "trace", "track", "trade", "trail", "train", "trait", "transfer",
    "transform", "trash", "travel", "tray", "treasure", "treaty", "tree", "trend",
    "trial", "tribe", "trick", "trigger", "trim", "trip", "trophy", "trouble",
    "truck", "trumpet", "trust", "truth", "try", "tube", "tuck", "tumor",
    "tune", "turbo", "turkey", "turn", "turtle", "tutor", "tweet", "twice",
    "twin", "twist", "type", "typical", "ugly", "umbrella", "unable", "unaware",
    "uncle", "uncover", "under", "undo", "unfair", "unfold", "unhappy", "uniform",
    "unique", "unit", "universe", "unknown", "unlock", "unusual", "update", "upgrade",
    "uphold", "upper", "upset", "urban", "urge", "usage", "useful", "useless",
    "usual", "utility", "vacant", "vacuum", "vague", "valid", "valley", "value",
    "valve", "van", "vanish", "vapor", "various", "vast", "vault", "vector",
    "vehicle", "velvet", "vendor", "venture", "venue", "verbal", "verify", "version",
    "vessel", "veteran", "viable", "vibrant", "vicious", "victim", "victory", "video",
    "view", "village", "vintage", "violin", "virtual", "virus", "visa", "visit",
    "visual", "vital", "vivid", "vocal", "void", "volcano", "volume", "vote",
    "voyage", "wage", "wagon", "waist", "wake", "wallet", "wander", "warm",
    "warn", "warrior", "wash", "waste", "watch", "water", "wave", "way",
    "wealth", "weapon", "weather", "weave", "web", "wedding", "weekend", "weird",
    "welcome", "western", "wheel", "whisper", "white", "whole", "widow", "width",
    "wifi", "wild", "will", "window", "wine", "wing", "winner", "winter",
    "wisdom", "witness", "wolf", "wonder", "wood", "wool", "work", "world",
    "worry", "worth", "wound", "wrap", "wreck", "wrist", "xerox", "yacht",
    "yard", "year", "yellow", "yield", "young", "youth", "zebra", "zone",
]

# Map language codes to wordlists
WORDLISTS = {
    "es": WORDLIST_ES,
    "en": WORDLIST_EN,
}


def generate_phrase(length: int = 12, language: str = "es") -> list[str]:
    """
    Generate a random seed phrase.

    Args:
        length: number of words (6 for basic, 12 for secure)
        language: language code ("es" for Spanish, "en" for English)

    Returns:
        list of words forming the seed phrase
    """
    wordlist = WORDLISTS.get(language, WORDLISTS["es"])
    indices = secrets.SystemRandom().sample(range(len(wordlist)), length)
    return [wordlist[i] for i in indices]


def phrase_to_seed(phrase: str | list[str]) -> int:
    """
    Convert a seed phrase to a deterministic seed integer.

    Uses SHA-256 (like Bitcoin) to ensure:
    - Same phrase → same seed
    - Different phrase → completely different seed
    - Cannot reverse: seed → phrase

    Args:
        phrase: seed phrase as string ("word1 word2 ...") or list of words

    Returns:
        integer seed usable for torch.manual_seed()
    """
    if isinstance(phrase, list):
        phrase = " ".join(phrase)

    normalized = " ".join(phrase.strip().lower().split())
    hash_bytes = hashlib.sha256(normalized.encode("utf-8")).digest()
    # Use 8 bytes for the seed (plenty for torch)
    seed = int.from_bytes(hash_bytes[:8], byteorder="big")
    return seed


def phrase_to_identity(phrase: str | list[str]) -> dict:
    """
    Get the full identity derived from a seed phrase.

    Returns:
        dict with:
        - phrase: the normalized phrase string
        - seed: the deterministic seed integer
        - short_id: first 8 hex chars of the SHA-256 (like a wallet address)
        - word_count: number of words in the phrase
    """
    if isinstance(phrase, list):
        phrase_str = " ".join(phrase)
    else:
        phrase_str = phrase

    normalized = " ".join(phrase_str.strip().lower().split())
    seed = phrase_to_seed(normalized)
    full_hash = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    words = normalized.split()

    return {
        "phrase": normalized,
        "seed": seed,
        "short_id": full_hash[:8],
        "word_count": len(words),
    }


def validate_phrase(phrase: str | list[str], language: str = "es") -> tuple[bool, str]:
    """
    Validate that a seed phrase only contains words from the wordlist.

    Args:
        phrase: seed phrase as string or list of words
        language: language code ("es" for Spanish, "en" for English)

    Returns:
        (is_valid, error_message)
    """
    if isinstance(phrase, str):
        words = phrase.strip().lower().split()
    else:
        words = [w.lower() for w in phrase]

    wordlist = WORDLISTS.get(language, WORDLISTS["es"])
    word_set = set(wordlist)
    # Pre-compute unified set across all languages for fallback check
    all_words = set().union(*[set(wl) for wl in WORDLISTS.values()])
    for w in words:
        if w not in word_set and w not in all_words:
            return False, f"'{w}' no está en el wordlist"

    if len(words) not in (6, 12):
        return False, f"Número de palabras inválido: {len(words)}. Debe ser 6 o 12."

    return True, ""
