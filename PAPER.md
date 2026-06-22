# Are — Red Neuronal Recurrente que Aprende desde Cero

## Technical Whitepaper v0.5.0

> *"Cada usuario crea un Are bebé que aprende desde cero. Cada interacción es una lección. Cada palabra nueva que un usuario enseña se convierte en conocimiento de nacimiento para todos los Ares futuros."*

---

**Resumen Ejecutivo**

Are es un sistema de inteligencia artificial personal que implementa una red neuronal recurrente (RNN) extremadamente pequeña (~50K parámetros) diseñada para aprender incrementalmente de cada interacción con su usuario. A diferencia de los grandes modelos de lenguaje pre-entrenados, Are nace sin conocimiento y aprende desde cero — como un bebé. Este whitepaper documenta su arquitectura, sistema de identidad, mecanismo de aprendizaje y el novedoso sistema de checkpoint hereditario que permite que el conocimiento se propague entre múltiples instancias de Are.

---

## 1. Introducción

Los modelos de lenguaje modernos (GPT, LLaMA, Claude) son entrenados con cantidades masivas de datos y luego congelados. Are adopta un enfoque radicalmente distinto:

- **Nace sin conocimiento**: Cada instancia de Are comienza con pesos aleatorios
- **Aprende de cada interacción**: Cada mensaje que un usuario envía se usa como dato de entrenamiento
- **Es pequeño por diseño**: ~50K parámetros (vs miles de millones en modelos grandes)
- **Entrena en CPU en tiempo real**: <500ms por oración
- **Tiene personalidad única**: Determinada por una frase semilla (BIP39-style)

Este diseño permite una experiencia íntima donde el usuario literalmente *enseña* a su AI a hablar, en lugar de interactuar con un modelo pre-entrenado.

---

## 2. Arquitectura del Modelo: BebeRNN

### 2.1 Descripción General

`BebeRNN` es una red neuronal recurrente basada en GRU (Gated Recurrent Unit), implementada en PyTorch. Está diseñada para ser lo más pequeña posible mientras mantiene la capacidad de aprender secuencias de texto.

### 2.2 Especificaciones Técnicas

| Componente | Dimensión | Descripción |
|---|---|---|
| **Embedding** | vocab → 32 | Capa de incorporación de palabras |
| **GRU** | 32 → 128 | 1 capa recurrente con activación tanh |
| **LayerNorm** | 128 | Normalización para estabilidad |
| **Output** | 128 → vocab | Proyección lineal a vocabulario |
| **Total params** | ~50K | Para vocab=500, hidden=128 |

### 2.3 Arquitectura

```
Entrada: tokens → Embedding(32) → GRU(128) → LayerNorm → Linear(vocab) → logits
```

El vocabulario es dinámico y crece con el uso. Comienza con 4 tokens especiales:
- `<PAD>` (0) — padding
- `<UNK>` (1) — desconocido
- `<BOS>` (2) — inicio de oración
- `<EOS>` (3) — fin de oración

Los tokens de palabras reales se asignan desde el ID 4 en adelante.

### 2.4 Crecimiento Dinámico del Vocabulario

Cuando el modelo encuentra una palabra nueva durante la tokenización, automáticamente expande sus capas de embedding y salida:

```python
def _expand_vocab(self):
    old_vocab = self.vocab_size
    self.vocab_size += 1
    # Redimensiona embedding: copia pesos viejos, inicializa nuevos
    # Redimensiona output: copia pesos viejos, inicializa nuevos
```

Esto significa que el modelo crece orgánicamente con su vocabulario. Nunca hay un tamaño máximo fijo — el modelo se adapta a las palabras que su usuario le enseña.

---

## 3. Sistema de Identidad: Frase Semilla

### 3.1 Concepto

Cada Are tiene una identidad única determinada por una **frase semilla** (seed phrase), inspirada en el sistema BIP39 de billeteras cryptocurrency. La frase semilla es una secuencia de 6 o 12 palabras en español, seleccionadas de un wordlist de 822 palabras.

### 3.2 Flujo de Generación de Identidad

```
Frase: "mariposa azul montaña verde lago sol"
                ↓
          SHA-256 hash
                ↓
          Seed integer (8 bytes)
                ↓
    torch.manual_seed(seed_int)
                ↓
    Pesos iniciales determinísticos
                ↓
       Personalidad Única 🧠
```

### 3.3 Propiedades

- **Determinístico**: Misma frase → mismo seed → misma personalidad inicial
- **Irreversible**: Dado el seed, no se puede recuperar la frase
- **Uniforme**: Diferentes frases producen inicializaciones completamente distintas
- **Colisión-resistant**: SHA-256 garantiza que frases distintas tengan seeds distintos

### 3.4 Sistema de Autenticación

Los usuarios inician sesión con su frase semilla. El `short_id` (primeros 8 caracteres hexadecimales del hash) funciona como una dirección de billetera — un identificador público derivado de la frase.

---

## 4. Ciclo de Vida de un Are

### 4.1 Nacimiento (Creación de Usuario)

Cuando un usuario crea un nuevo Are:

```
Frase semilla → seed_int
         ↓
  reset_weights_from_seed(seed_int)  ← Personalidad única
         ↓
  Heredar vocabulario global          ← Conocimiento comunitario
         ↓
  seed_base_knowledge(epochs=5)       ← Aprende a hablar
         ↓
  Checkpoint guardado en disco
```

**Tres fuentes de identidad:**

1. **Seed** → Personalidad única (pesos aleatorios determinísticos)
2. **Checkpoint global** → Vocabulario acumulado de toda la comunidad
3. **BASE_PHRASES** → Capacidad de formar oraciones básicas

### 4.2 Aprendizaje (Interacción)

Cada mensaje que un usuario envía entrena el modelo:

```python
# Cada mensaje = 3 epochs de entrenamiento
model.train_on_text(mensaje, epochs=3, lr=0.01)
```

El modelo aprende a predecir la siguiente palabra dado el contexto. Con cada interacción:
- Aprende nuevas palabras (expande vocabulario)
- Refuerza patrones gramaticales
- Mejora su capacidad de generar respuestas coherentes

### 4.3 Generación (Respuesta)

Para responder, el modelo usa muestreo con temperatura:

```python
model.generate(
    prompt=mensaje,
    max_length=50,
    temperature=0.9,    # Controla creatividad
    top_k=35,           # Limita candidatos a los top 35
    repetition_penalty=1.2,  # Penaliza repeticiones
)
```

**Técnicas de generación:**

| Técnica | Propósito |
|---|---|
| **Penalización progresiva** | Repeticiones: 1ª vez /1.2, 2ª /1.35, 3ª /1.50... |
| **Top-k sampling** | Solo los top 35 tokens más probables |
| **Temperatura dinámica** | Ajustable según tamaño del vocabulario |
| **Mínimo de tokens** | Fuerza al menos 10 tokens antes de permitir EOS |
| **Bloqueo de UNK** | Nunca genera el token desconocido |

### 4.4 Persistencia

Después de cada interacción, el modelo se guarda en disco:

```
backend/data/checkpoints/{user_id}.pt
```

Los checkpoints contienen:
- `model_state_dict` — todos los pesos de la red
- `token_to_idx` / `idx_to_token` — mapeo de vocabulario
- `next_token_id` — próximo ID disponible
- `vocab_size`, `embed_dim`, `hidden_dim` — metadatos de arquitectura

### 4.5 Mapa de Estados del Are

Cada Are atraviesa un ciclo de vida desde su creación hasta la madurez, con métricas clave en cada etapa:

```
                    ┌──────────────────────────────────────────┐
                    │           🍼 RECIÉN NACIDO                │
                    │                                          │
                    │  [*] → PesosAleatorios                   │
                    │       → hereda vocabulario global        │
                    │       → seed_base_knowledge(5)           │
                    │       → save_checkpoint                  │
                    │       → [*]                              │
                    └────────────────┬─────────────────────────┘
                                     │
                                     │ nacimiento
                                     ▼
┌──────────────────────────────────────────────────────────────┐
│  👶 BEBÉ                                                      │
│  Vocab: 20-50 palabras   │  Interacciones: 0-20              │
│  Coherencia: baja — combina frases de BASE_PHRASES           │
└────────────────────────────┬─────────────────────────────────┘
                             │
                             │ +20 interacciones
                             ▼
┌──────────────────────────────────────────────────────────────┐
│  🧒 NIÑO                                                      │
│  Vocab: 50-100 palabras  │  Interacciones: 20-100            │
│  Coherencia: media-baja — empieza a formar oraciones         │
└────────────────────────────┬─────────────────────────────────┘
                             │
                             │ +100 interacciones
                             ▼
┌──────────────────────────────────────────────────────────────┐
│  🧑 ADOLESCENTE                                               │
│  Vocab: 100-200 palabras │  Interacciones: 100-500           │
│  Coherencia: media — mayor fluidez y contexto                │
└────────────────────────────┬─────────────────────────────────┘
                             │
                             │ +500 interacciones
                             ▼
┌──────────────────────────────────────────────────────────────┐
│  🧠 MADURO                                                    │
│  Vocab: 200+ palabras    │  Interacciones: 500+              │
│  Coherencia: alta — mantiene conversaciones con sentido      │
└────────────────────────────┬─────────────────────────────────┘
                             │
                             │ palabras nuevas aprendidas
                             ▼
              ┌─────────────────────────────┐
              │  🌍 CONTRIBUYE AL GLOBAL     │
              │  sync_user_vocab_to_global() │
              └────────────┬────────────────┘
                           │
                           └── sincronizado ──→ (vuelve a 🧠 MADURO)
```

**Estimaciones de coherencia:**

| Estado | Interacciones | Vocab | Coherencia |
|---|---|---|---|
| 👶 **Bebé** | 0-20 | 20-50 | Baja — frases de BASE_PHRASES |
| 🧒 **Niño** | 20-100 | 50-100 | Media-baja — oraciones originales |
| 🧑 **Adolescente** | 100-500 | 100-200 | Media — fluidez y contexto |
| 🧠 **Maduro** | 500+ | 200+ | Alta — conversaciones con sentido |

---

## 5. Sistema de Checkpoint Hereditario

### 5.1 El Problema

Originalmente, cada nuevo usuario creaba un Are desde cero con solo `BASE_PHRASES`. Esto significaba que:
- Si el Usuario A enseñaba la palabra "computadora" a su Are...
- Y el Usuario B creaba un nuevo Are...
- El Are del Usuario B **no sabía** la palabra "computadora"

Cada Are era un bebé aislado que no se beneficiaba del conocimiento colectivo.

### 5.2 La Solución: Checkpoint Global

Se implementó un **checkpoint global** que acumula el vocabulario de todos los usuarios:

```
┌─────────────────────────────────────────────────────┐
│                   CHECKPOINT GLOBAL                   │
│           backend/data/global/global_checkpoint.pt     │
│                                                       │
│  Vocabulario: 155+ palabras de toda la comunidad      │
│  Pesos: Entrenado en BASE_PHRASES + palabras nuevas   │
└───────────────────────────────────────────────────────┘
          ▲                            │
          │ sincroniza                 │ hereda
          │                            ▼
    ┌─────────┐                 ┌─────────────┐
    │ Usuario │                 │ Nuevo Usuario │
    │ Actual  │                 │  (bebé)       │
    │ #853b   │                 │  #abc123      │
    └─────────┘                 └─────────────┘
    Ya tiene 114 palabras       Nace con 155+ palabras
    + jala nuevas del global    + personalidad del seed
```

### 5.3 Flujo de Sincronización

**Después de cada interacción:**

```python
# 1. El usuario enseña una palabra nueva
model.train_on_text("computadora")
# 2. Se sincroniza al checkpoint global
sync_user_vocab_to_global(model)
# 3. La palabra "computadora" ahora está en el vocabulario global
```

**En la creación de nuevo usuario:**

```python
# 1. Carga el checkpoint global
# 2. Crea modelo con reset_weights_from_seed(seed_int)
# 3. Copia TODO el vocabulario global al nuevo modelo
# 4. Entrena en BASE_PHRASES
model = create_model_with_heritage(seed_int)
# El nuevo usuario ya sabe "computadora" sin que nadie le enseñe
```

**En la carga de usuario existente:**

```python
# 1. Carga el checkpoint del usuario
# 2. Jala vocabulario nuevo del global
added = pull_global_vocab(model)
# El usuario existente ahora sabe palabras que otros enseñaron
```

### 5.4 Arquitectura de Tres Capas

```
┌─────────────────────────────────────────────┐
│           CAPA GLOBAL (Comunidad)             │
│  checkpoint global — vocabulario acumulado    │
│  Todos los usuarios contribuyen y heredan     │
├─────────────────────────────────────────────┤
│         CAPA DE PERSONALIDAD (Seed)           │
│  Pesos inicializados determinísticamente      │
│  Misma frase → mismo Are                      │
├─────────────────────────────────────────────┤
│        CAPA BASE (Conocimiento Universal)      │
│  BASE_PHRASES — 75 frases en español          │
│  Saludos, identidad, colores, números, etc.   │
└─────────────────────────────────────────────┘
```

---

## 6. Aprendizaje Federado (Federated Learning)

### 6.1 Concepto

El **Checkpoint Hereditario** (sección 5) permite compartir vocabulario entre usuarios. Pero el vocabulario es solo la superficie — los **pesos** del modelo (cómo se conectan las palabras) también contienen conocimiento valioso.

**Federated Learning (FL)** lleva la colaboración un paso más allá: los usuarios no solo comparten palabras, sino también **cómo han aprendido a usarlas**, a través de diferencias de pesos (weight deltas).

### 6.2 ¿Por qué FL para Are?

| Sin FL (solo vocabulario) | Con FL (pesos compartidos) |
|---|---|
| El Usuario A enseña "computadora" → todos saben la palabra | El Usuario A enseña "computadora" → **todos mejoran su uso** de la palabra |
| Cada usuario debe aprender desde cero la gramática | El conocimiento gramatical se promedia entre todos |
| Los pesos son individuales y aislados | Los pesos globales mejoran con cada contribución |

### 6.3 Algoritmo: FedAvg (Federated Averaging)

El algoritmo es sorprendentemente simple:

```
Para cada ronda de FL:
  1. Usuarios entrenan localmente (como siempre)
  2. Cada usuario computa: delta = pesos_usuario - pesos_globales
  3. Usuario envía delta al servidor (no los datos crudos)
  4. Servidor acumula todos los deltas de la ronda
  5. Servidor promedia: delta_promedio = sum(deltas) / N
  6. pesos_globales += delta_promedio
  7. ¡Siguiente ronda!
```

**Propiedades clave:**

| Propiedad | Valor |
|---|---|
| **Privacidad** | Solo se comparten pesos, NO los datos de entrenamiento |
| **Tamaño del delta** | ~664 KB (mismo que el modelo completo, ~50K params) |
| **Frecuencia** | 1 contribución por usuario por ronda |
| **Agregación** | Automática vía endpoint o manual vía API |
| **Manejo de vocabulario** | Solo parámetros con formas coincidentes (vocab-dependent layers se alinean vía sync) |

### 6.4 Arquitectura del Sistema FL

```
                          ┌─────────────────────┐
                          │   🌍 GLOBAL MODEL    │
                          │  global_checkpoint   │
                          └──────────┬──────────┘
                                     │
         ┌───────────────────────────┼───────────────────────────┐
         │                           │                           │
         ▼                           ▼                           ▼
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│ 👤 USUARIO A     │     │ 👤 USUARIO B     │     │ 👤 USUARIO C     │
│                  │     │                  │     │                  │
│ 1. Entrena local │     │ 1. Entrena local │     │ 1. Entrena local │
│ 2. Computa delta │     │ 2. Computa delta │     │ 2. Computa delta │
│ 3. Envía delta   │     │ 3. Envía delta   │     │ 3. Envía delta   │
└────────┬─────────┘     └────────┬─────────┘     └────────┬─────────┘
         │                        │                        │
         └──────────┬─────────────┼────────────────────────┘
                    │             │
                    ▼             ▼
          ┌─────────────────────────────────┐
          │         data/federated/          │
          │           round_0/               │
          │    delta_A.pt  delta_B.pt        │
          │         delta_C.pt               │
          └─────────────────┬───────────────┘
                            │
                            ▼
          ┌─────────────────────────────────┐
          │       🔄 AGGREGATION            │
          │                                 │
          │  delta_promedio =               │
          │  (delta_A + delta_B + delta_C)  │
          │              / 3                │
          │                                 │
          │  global_weights +=              │
          │      delta_promedio             │
          └─────────────────┬───────────────┘
                            │
                            ▼
          ┌─────────────────────────────────┐
          │   🌍 GLOBAL MODEL UPDATED       │
          │   round_0 → round_1             │
          │   + publicado en IPFS            │
          └─────────────────────────────────┘
```

### 6.5 Flujo de Contribución (en cada chat)

```
👤 USUARIO                         🤖 API                          🧠 MODELO
   │                                  │                               │
   │ POST /api/chat/send             │                               │
   │────────────────────────────────►│                               │
   │                                  │                               │
   │                                  │ 1. train_on_text(mensaje)    │
   │                                  │──────────────────────────────►│
   │                                  │◄──────────────────────────────│
   │                                  │                               │
   │                                  │ 2. sync_user_vocab_to_global │
   │                                  │    → global sabe palabras    │
   │                                  │                               │
   │                                  │ 3. pull_global_vocab(model)  │
   │                                  │    → shapes coinciden        │
   │                                  │                               │
   │                                  │ 4. compute_weight_delta()    │
   │                                  │    delta = user - global     │
   │                                  │    → data/federated/round_X/ │
   │                                  │                               │
   │                                  │ 5. store_federated_delta()   │
   │                                  │    → SQLite fl_state         │
   │                                  │                               │
   │◄────────────────────────────────│                               │
   │ {response, stats, fl_round}    │                               │
```

### 6.6 Endpoints FL

| Ruta | Método | Descripción |
|---|---|---|
| `/api/global/federated/status` | GET | Round actual + deltas pendientes |
| `/api/global/federated/contribute` | POST | Enviar weight delta (body: user_id + delta_base64) |
| `/api/global/federated/aggregate` | POST | Ejecutar FedAvg manualmente |

### 6.7 Extensiones Futuras

- **Auto-agregación periódica**: Cuando se acumulen N deltas o pasen T horas, el sistema agrega automáticamente
- **Ponderación por calidad**: Deltas con menor loss tienen mayor peso en el promedio
- **Diferencial seguro (DP-SGD)**: Agregar ruido gaussiano a los deltas para privacidad diferencial
- **Nodos externos**: Dispositivos Edge que contribuyen sin compartir datos

---

## 7. Red P2P e IPFS — Infraestructura Descentralizada

### 7.1 Concepto

Are utiliza **IPFS (InterPlanetary File System)** como capa de almacenamiento descentralizado y las capacidades **P2P** de la red IPFS para el descubrimiento de nodos. Esto permite que múltiples instancias de Are colaboren y compartan conocimiento sin depender de un servidor central.

### 7.2 Arquitectura

```
┌─────────────────────────────────────────────────────────────┐
│                    RED P2P DESCENTRALIZADA                    │
│                                                               │
│  ┌─────────┐          ┌─────────┐          ┌─────────┐      │
│  │ Nodo A  │◄────────►│ Nodo B  │◄────────►│ Nodo C  │      │
│  │ Master  │ heartbeat│ Peer    │ heartbeat│ Peer    │      │
│  │ :80     │   sync   │ :8081   │   sync   │ :8082   │      │
│  └────┬────┘          └────┬────┘          └────┬────┘      │
│       │                    │                    │            │
│       └────────┬───────────┴───────────┬────────┘            │
│                │                       │                     │
│                ▼                       ▼                     │
│        ┌──────────────────────────────────────────┐          │
│        │           IPFS DHT (Kademlia)             │          │
│        │    Descubrimiento descentralizado         │          │
│        │    Almacenamiento de checkpoints         │          │
│        └──────────────────────────────────────────┘          │
└─────────────────────────────────────────────────────────────┘
```

### 7.3 Componentes

| Módulo | Archivo | Propósito |
|---|---|---|
| **P2P Discovery** | `p2p_discovery.py` | Registro entre pares, heartbeats, sync de checkpoint |
| **IPFS Knowledge** | `ipfs_knowledge.py` | Publicación/descarga del checkpoint global en IPFS |
| **IPFS Persistence** | `ipfs_persistence.py` | Backup de usuarios, conversaciones e identidad en IPFS |

### 7.4 Descubrimiento de Pares (P2P Discovery)

El módulo `p2p_discovery` implementa un sistema de descubrimiento entre nodos Are sin servidor central:

**Registro:**
- Cada nodo se registra en otros nodos vía `POST /api/p2p/register`
- Intercambio bidireccional: al registrarse con un peer, ambos nodos aprenden mutuamente
- Los peers se almacenan en SQLite local (`peers` table)

**Publicación en DHT:**
- El nodo publica su identidad en IPFS como un JSON con host, puerto, capacidades
- Se genera un CID (Content ID) que otros nodos pueden resolver
- Publicación en IPNS para permitir actualizaciones mutables

**Heartbeats:**
- Cada nodo envía heartbeats periódicos a sus peers conocidos
- Si un peer no responde, se marca como inactivo
- `heartbeat_all_peers()` se ejecuta desde el background worker

**Parámetros de configuración (env vars):**

| Variable | Default | Descripción |
|---|---|---|
| `PEER_NODE_NAME` | `are-node-{uuid}` | Nombre único del nodo en la red |
| `PEER_NODE_HOST` | `localhost` | IP/hostname público del nodo |
| `PEER_API_PORT` | `80` | Puerto de la API REST |

### 7.5 Sincronización de Checkpoint entre Pares

Los nodos pueden compartir conocimiento sin servidor central mediante el checkpoint global:

```
┌─────────────────────┐                    ┌─────────────────────┐
│     NODO MAESTRO     │                    │     NODO SECUNDARIO  │
│     checkpoint.pt    │                    │    checkpoint.pt    │
│     194 palabras     │                    │      0 palabras     │
└──────────┬──────────┘                    └──────────┬──────────┘
           │                                          │
           │    POST /api/p2p/sync-checkpoint         │
           │◄─────────────────────────────────────────│
           │                                          │
           │    1. GET /api/global/stats (stats)      │
           │─────────────────────────────────────────►│
           │    2. GET /api/global/checkpoint (.pt)   │
           │─────────────────────────────────────────►│
           │                                          │
           │    3. Guarda en data/global/             │
           │    4. Vocabulario: 0 → 194 palabras      │
```

**Estrategia de descarga (en orden):**
1. **IPFS primero** — si el peer reporta un CID, intenta `fetch_global_checkpoint(cid)`
2. **HTTP fallback** — descarga directa vía `GET /api/global/checkpoint`
3. **Restaura backup** — si todo falla, restaura el checkpoint local previo

### 7.6 Persistencia en IPFS

El módulo `ipfs_persistence` mantiene SQLite como caché local pero persiste en IPFS:

| Dato | Método | Frecuencia |
|---|---|---|
| Checkpoint global | `publish_global_checkpoint()` | En cada sync |
| Checkpoints de usuario | `publish_user_checkpoint()` | Después de cada chat |
| Conversaciones | `publish_conversation_to_ipfs()` | Después de cada chat |
| Identidad del nodo | `publish_node_identity()` | En startup |
| Restauración | `restore_user_from_ipfs()` | Bajo demanda |

### 7.7 Despliegue Multi-Nodo

El `docker-compose.yml` soporta múltiples nodos Are en paralelo:

```yaml
services:
  are-ai:        # Nodo maestro (puerto 80)
    container_name: are-ai-baby
    ports: ["80:8000"]
    volumes: ["./backend/data:/app/backend/data", "./frontend:/app/static:ro"]
    environment:
      - PEER_NODE_NAME=are-master
      - PEER_API_PORT=80

  are-ai-test:   # Nodo de prueba (puerto 8081)
    container_name: are-ai-baby-2
    ports: ["8081:8000"]
    volumes: ["./backend/data-test:/app/backend/data"]  # datos aislados
    environment:
      - PEER_NODE_NAME=are-test-node
      - PEER_API_PORT=8081
      - P2P_HEARTBEAT_INTERVAL_MINUTES=5  # intervalos más rápidos para test
```

Los nodos se registran mutuamente vía HTTP y se sincronizan vía IPFS o HTTP directo.

---

## 8. Background Worker — Tareas Periódicas Automáticas

### 8.1 Concepto

El background worker es un task asíncrono (asyncio) que arranca con la aplicación y ejecuta tareas periódicas en segundo plano para mantener el nodo activo en la red P2P y los datos sincronizados con IPFS.

### 8.2 Arquitectura

```
         ┌─────────────────────────────────────────┐
         │       Background Worker (asyncio)         │
         │                                           │
         │  while True:                              │
         │    check_p2p_publish()  ← cada 6h         │
         │    check_heartbeat()    ← cada 30min      │
         │    check_ipfs_sync()    ← cada 1h          │
         │    await asyncio.sleep(60)                 │
         └─────────────────────────────────────────┘
                      │            │            │
         ┌────────────┘            │            └────────────┐
         ▼                         ▼                         ▼
┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐
│ 📡 P2P Publish   │    │ 💓 Peer Heartbeat│    │ 📤 IPFS Sync     │
│                  │    │                  │    │                  │
│ Publica nodo     │    │ Notifica a       │    │ Sube checkpoints │
│ en IPFS/IPNS     │    │ peers que vive   │    │ conversaciones   │
│ cada N horas     │    │ cada N minutos   │    │ identidad a IPFS │
└──────────────────┘    └──────────────────┘    └──────────────────┘
```

### 8.3 Configuración

Intervalos configurables vía variables de entorno:

| Variable | Default | Descripción |
|---|---|---|
| `P2P_PUBLISH_INTERVAL_HOURS` | 6 | Publicar nodo en IPFS DHT (horas) |
| `P2P_HEARTBEAT_INTERVAL_MINUTES` | 30 | Heartbeat a peers conocidos (minutos) |
| `IPFS_SYNC_INTERVAL_HOURS` | 1 | Sincronizar datos a IPFS (horas) |

### 8.4 Monitoreo

Endpoint `GET /api/background/status` — estado en vivo del worker:

```json
{
  "running": true,
  "p2p_publish": {
    "interval_hours": 6,
    "last_run": 1782132486,
    "total_runs": 3
  },
  "heartbeat": {
    "interval_minutes": 30,
    "last_run": 1782132486,
    "total_runs": 12
  },
  "ipfs_sync": {
    "interval_hours": 1,
    "last_run": 1782132486,
    "total_runs": 6
  }
}
```

### 8.5 Tolerancia a Fallos

- Cada tarea tiene su propio try/except — si una falla, las otras continúan
- El worker se recupera automáticamente de errores y reintenta en el próximo ciclo
- `asyncio.CancelledError` se relanza para cancelación limpia
- Sleep de 60s entre chequeos (no busy-wait)

---

## 9. Dashboard Descentralizado — Monitoreo en Vivo

### 9.1 Descripción

Are incluye un dashboard web en tiempo real para monitorear el estado de la red P2P, IPFS, el background worker y las estadísticas globales del sistema.

### 9.2 Arquitectura

```
┌─────────────────────────────────────────────────────────────┐
│              DECENTRALIZED DASHBOARD (HTML)                  │
│                                                              │
│  ╔═════════════════════════════════════════════════════════╗ │
│  ║  🖥️ Nodo     │  📡 IPFS     │  🔗 Peers   │  📌 Pins  ║ │
│  ║  are-master  │  ✅ Conectado│  2 activos  │  25 pins  ║ │
│  ╚═════════════════════════════════════════════════════════╝ │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  📦 IPFS — Detalle del daemon                       │   │
│  │  • Peer ID, agente, API URL, CID del checkpoint      │   │
│  ├──────────────────────────────────────────────────────┤   │
│  │  📌 Datos Almacenados en IPFS                        │   │
│  │  • Checkpoints globales, de usuario, conversaciones  │   │
│  ├──────────────────────────────────────────────────────┤   │
│  │  🔗 Red P2P — Nodos Are conocidos                   │   │
│  │  • Nombre, Node ID, Host, Puerto, Estado, Último     │   │
│  ├──────────────────────────────────────────────────────┤   │
│  │  ⏰ Background Worker — Tareas periódicas            │   │
│  │  • P2P Publish, Heartbeat, IPFS Sync                 │   │
│  │  • Última ejecución, próxima ejecución, total        │   │
│  ├──────────────────────────────────────────────────────┤   │
│  │  📊 Estadísticas Globales                            │   │
│  │  • Usuarios, conversaciones, mensajes, vocabulario   │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

### 9.3 Funcionalidades

- **Auto-refresh**: Actualización automática cada 15 segundos
- **5 cards de resumen**: Nodo, IPFS, Peers P2P, Pins, Vocabulario
- **6 secciones detalladas**: IPFS, Datos IPFS, Red P2P, Background Worker, Estadísticas, Usuarios
- **Acciones**: Sincronizar a IPFS, Publicar en P2P, Actualizar manual
- **Fallbacks**: Cada fetch tiene `.catch()` — si una API falla, el resto sigue funcionando
- **Diseño responsive**: Funciona en desktop y móvil

### 9.4 Rutas

| Ruta | Descripción |
|---|---|
| `/decentralized-dashboard` | Dashboard principal de red descentralizada |
| `/fl-dashboard` | Dashboard de Federated Learning |

---

## 10. Conocimiento Base (BASE_PHRASES)

### 10.1 Estructura

`BASE_PHRASES` es un conjunto de ~75 frases en español que todo Are bebé recibe al nacer, organizadas por categorías:

| Categoría | Frases | Propósito |
|---|---|---|
| **Saludos** | 12 | "hola como estas", "que tal todo" |
| **Identidad combinada** | 12 | "como te llamas me llamo are" |
| **Preguntas/respuestas** | 8 | "te tengo una pregunta", "claro dime" |
| **Motivación** | 8 | "sigue adelante siempre", "nunca te rindas" |
| **Colores** | 8 | "el cielo es azul", "de que color es el cielo azul" |
| **Números** | 5 | "uno dos tres cuatro cinco", "cuenta conmigo" |
| **Animales** | 13 | "que dice el perro el perro ladra" |
| **Despedidas** | 8 | "que tengas un lindo dia", "nos vemos pronto" |

### 10.2 Frases Combinadas (Pregunta + Respuesta)

Una innovación clave es el uso de frases combinadas que enseñan al modelo a **responder preguntas**:

```
❌ Antes: "como te llamas" y "me llamo are" separados
   El modelo no conectaba la pregunta con la respuesta

✅ Ahora: "como te llamas me llamo are"
   El modelo aprende: "como te llamas → me llamo are"
```

Esto aplica para identidad, colores y animales:
- `"de que color es el cielo azul"` — pregunta → respuesta
- `"que dice el perro el perro ladra"` — pregunta → respuesta

---

## 11. Diagrama de Arquitectura

### 11.1 Visión General del Sistema

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          USUARIO (Frontend)                                 │
│                                                                             │
│  ┌─────────────────────┐     ┌──────────────────────┐                       │
│  │  Interfaz Web       │     │  CLI / API Client    │                       │
│  │  (Vue.js SPA)       │     │  (curl, Postman,etc) │                       │
│  └──────────┬──────────┘     └──────────┬───────────┘                       │
│             │                           │                                   │
│             └──────────┬────────────────┘                                   │
│                        │ HTTP                                              │
└────────────────────────┼────────────────────────────────────────────────────┘
                         │
                         ▼
┌────────────────────────────────────────────────────────────────────────────┐
│                         🚪  FASTAPI SERVER                                   │
│                         :8000                                                │
│                                                                             │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │                      API ROUTES                                     │  │
│  │                                                                      │  │
│  │  POST /api/auth/create       ──→  Crear usuario + seed phrase         │  │
│  │  POST /api/auth/login        ──→  Login con frase semilla             │  │
│  │  POST /api/chat/send         ──→  Enviar mensaje + entrenar modelo    │  │
│  │  POST /api/conversations/new ──→  Nueva conversación                  │  │
│  │  GET  /api/global/stats      ──→  Estadísticas globales               │  │
│  │  ... (11 endpoints total)                                              │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  ┌─────────────────────┐    ┌──────────────────────┐                       │
│  │  Model Cache        │    │  CORS Middleware      │                       │
│  │  _models: dict      │    │  Static Files (dist)  │                       │
│  └─────────┬───────────┘    └──────────────────────┘                       │
└────────────┼────────────────────────────────────────────────────────────────┘
             │
    ┌────────┼──────────────────────────────────────┐
    │        │                                      │
    ▼        ▼                                      ▼
┌──────────────┐  ┌──────────────────────┐  ┌──────────────────┐
│  🧠 BebeRNN   │  │  💾 SQLite DB        │  │  🌍 Checkpoint   │
│  (Modelo)     │  │  are.db              │  │  Global          │
│              │  │                      │  │                  │
│  GRU(128)    │  │  ┌───────────────┐  │  │  155+ palabras   │
│  Embed(32)   │  │  │  users        │  │  │  664 KB          │
│  ~50K params │  │  │  conversations│  │  └──────────────────┘
│              │  │  │  messages     │  │
│  vocab:      │  │  │  checkpoints  │  │
│  dinámico    │  │  └───────────────┘  │
└──────┬───────┘  └──────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│          💾  CHECKPOINTS EN DISCO                 │
│                                                   │
│  backend/data/                                    │
│  ├── checkpoints/                                 │
│  │   ├── d8ff62f2-beb3....pt  ← Usuario #853b    │
│  │   └── {uuid}.pt            ← Otros usuarios   │
│  └── global/                                      │
│       └── global_checkpoint.pt  ← Conocimiento   │
│                                  comunitario      │
└──────────────────────────────────────────────────┘
```

### 11.2 Flujo de Datos: Chat

```
👤 USUARIO                        🤖 API                            🧠 MODELO
   │                                │                                 │
   │  POST /api/chat/send          │                                 │
   │  {message: "hola"}            │                                 │
   │──────────────────────────────►│                                 │
   │                                │                                 │
   │                                │ 1. Cargar/crear modelo         │
   │                                │    _get_or_create_model()      │
   │                                │───────────────────────────────►│
   │                                │                                 │
   │                                │ 2. Entrenar en mensaje          │
   │                                │    train_on_text("hola",        │
   │                                │      epochs=3, lr=0.01)        │
   │                                │───────────────────────────────►│
   │                                │◄───────────────────────────────│
   │                                │    {loss, accuracy, vocab}     │
   │                                │                                 │
   │                                │ 3. Generar respuesta            │
   │                                │    generate(prompt="hola",     │
   │                                │      temp=0.9, top_k=35)       │
   │                                │───────────────────────────────►│
   │                                │◄───────────────────────────────│
   │                                │    "hola como estas"           │
   │                                │                                 │
   │                                │ 4. Guardar en SQLite            │
   │                                │    messages: user + assistant  │
   │                                │──────────────────►💾           │
   │                                │                                 │
   │                                │ 5. Guardar checkpoint           │
   │                                │    _save_model()               │
   │                                │──────────────────►💾           │
   │                                │                                 │
   │                                │ 6. Sincronizar a global         │
   │                                │    sync_user_vocab_to_global() │
   │                                │──────────────────►🌍           │
   │                                │                                 │
   │◄──────────────────────────────│                                 │
   │  {response: "hola como        │                                 │
   │   estas", loss: 0.5,          │                                 │
   │   accuracy: 72.3%}            │                                 │
```

### 11.3 Flujo de Datos: Creación de Usuario

```
👤 USUARIO                   🤖 API                        🌍 GLOBAL        🧠 MODELO
   │                           │                             │                │
   │ POST /api/auth/create     │                             │                │
   │──────────────────────────►│                             │                │
   │                           │                             │                │
   │                           │ 1. Generar frase semilla    │                │
   │                           │    generate_phrase(12)      │                │
   │                           │    → "mariposa azul ..."    │                │
   │                           │                             │                │
   │                           │ 2. phrase_to_seed()         │                │
   │                           │    SHA-256 → seed_int       │                │
   │                           │                             │                │
   │                           │ 3. Crear modelo con         │                │
   │                           │    herencia global          │                │
   │                           │────────────────────────────►│                │
   │                           │◄────────────────────────────│                │
   │                           │    Vocab: 155+ palabras     │                │
   │                           │                             │                │
   │                           │ 4. reset_weights_from_seed  │                │
   │                           │─────────────────────────────►               │
   │                           │                             │                │
   │                           │ 5. seed_base_knowledge(5)   │                │
   │                           │─────────────────────────────►               │
   │                           │                             │                │
   │                           │ 6. Guardar checkpoint       │                │
   │                           │─────────────────────────────►💾             │
   │                           │                             │                │
   │◄──────────────────────────│                             │                │
   │ {user_id, short_id,       │                             │                │
   │  phrase, seed}            │                             │                │
```

### 11.4 Diagrama de Capas

```
┌────────────────────────────────────────────────────────────┐
│                     🧑 USUARIO                              │
│  Frase semilla → Identidad única                           │
└──────────────────────────┬─────────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────────┐
│              🌐  CAPA DE RED (API REST)                     │
│                                                             │
│  ┌─────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │ Auth    │  │ Chat     │  │ Stats    │  │ Global   │   │
│  │ Routes  │  │ Routes   │  │ Routes   │  │ Routes   │   │
│  └────┬────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘   │
│       │            │             │             │          │
│       └────────────┼─────────────┼─────────────┘          │
│                    ▼             ▼                         │
│              ┌──────────┐  ┌──────────┐                   │
│              │ CORS     │  │ Static   │                   │
│              │ Middleware│  │ Files    │                   │
│              └──────────┘  └──────────┘                   │
└──────────────────────────┬─────────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────────┐
│              🧠  CAPA DE MODELO (BebeRNN)                   │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Tokenización: texto → IDs                           │  │
│  │  Vocabulario dinámico: crece con cada palabra nueva  │  │
│  └──────────────────────┬───────────────────────────────┘  │
│                         │                                   │
│  ┌──────────────────────▼───────────────────────────────┐  │
│  │  Forward Pass:                                        │  │
│  │  tokens → Embed(32) → GRU(128) → LayerNorm → Linear  │  │
│  └──────────────────────┬───────────────────────────────┘  │
│                         │                                   │
│  ┌──────────────────────▼───────────────────────────────┐  │
│  │  Entrenamiento: AdamW, lr=0.01, 3 epochs             │  │
│  │  Loss: CrossEntropy                                  │  │
│  └──────────────────────────────────────────────────────┘  │
└──────────────────────────┬─────────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────────┐
│             💾  CAPA DE PERSISTENCIA                        │
│                                                             │
│  ┌─────────────────────┐  ┌────────────────────────────┐   │
│  │  SQLite (are.db)    │  │  Checkpoints (.pt)         │   │
│  │                     │  │                            │   │
│  │  • users            │  │  • {user_id}.pt            │   │
│  │  • conversations    │  │  • global_checkpoint.pt    │   │
│  │  • messages         │  │                            │   │
│  │  • model_checkpoints│  │                            │   │
│  └─────────────────────┘  └────────────────────────────┘   │
└────────────────────────────────────────────────────────────┘
```

### 11.5 Arquitectura del Checkpoint Hereditario

```
                           TIEMPO ▶

┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐
│ Usuario  │   │ Usuario  │   │ Usuario  │   │ Usuario  │
│ A        │   │ B        │   │ C        │   │ D        │
│ #853b    │   │ (nuevo)  │   │ (nuevo)  │   │ (nuevo)  │
│ 114 vocab│   │ 155+vocab│   │ 155+vocab│   │ 155+vocab│
└─────┬────┘   └──────────┘   └──────────┘   └──────────┘
      │             │              │              │
      │ enseña      │ hereda       │ hereda       │ hereda
      │ "pelota"    │              │              │
      ▼             ▼              ▼              ▼
┌──────────────────────────────────────────────────────────┐
│               🌍 CHECKPOINT GLOBAL                         │
│                                                           │
│  t₀: 154 palabras (BASE_PHRASES)                         │
│  t₁: +1 palabra  → 155 palabras ("computadora")         │
│  t₂: +1 palabra  → 156 palabras ("pelota")               │
│  t₃: +N palabras → ...                                   │
│                                                           │
│  🔄 Crecimiento acumulativo e irreversible                │
└──────────────────────────────────────────────────────────┘
```

---

## 12. API REST

### 12.1 Endpoints

| Ruta | Método | Descripción |
|---|---|---|
| `/api/health` | GET | Health check |
| `/api/auth/create` | POST | Crear usuario con frase semilla |
| `/api/auth/login` | POST | Iniciar sesión con frase |
| `/api/conversations/new` | POST | Nueva conversación |
| `/api/conversations/{user_id}` | GET | Listar conversaciones |
| `/api/conversation/{id}/messages` | GET | Obtener mensajes |
| `/api/chat/send` | POST | Enviar mensaje y entrenar |
| `/api/stats/{user_id}` | GET | Estadísticas del usuario |
| `/api/global/stats` | GET | Estadísticas globales |
| `/api/global/checkpoint` | GET | Descargar checkpoint global |
| `/api/global/federated/status` | GET | Estado de FL |
| `/api/global/federated/contribute` | POST | Contribuir delta FL |
| `/api/global/federated/aggregate` | POST | Ejecutar FedAvg |
| `/api/model/export/{user_id}` | POST | Exportar checkpoint |
| `/api/model/generate-phrase` | POST | Generar frase semilla |
| `/api/p2p/status` | GET | Estado de la red P2P |
| `/api/p2p/register` | POST | Registrar un peer Are |
| `/api/p2p/peers` | GET | Listar peers conocidos |
| `/api/p2p/heartbeat` | POST | Heartbeat de peer |
| `/api/p2p/publish` | POST | Publicar nodo en IPFS DHT |
| `/api/p2p/sync-checkpoint` | POST | Sincronizar checkpoint desde peer |
| `/api/p2p/discover-dht` | GET | Descubrir peers via IPFS DHT |
| `/api/ipfs/health` | GET | Estado del daemon IPFS |
| `/api/ipfs/sync` | POST | Sincronizar datos a IPFS |
| `/api/ipfs/data` | GET | Datos almacenados en IPFS |
| `/api/ipfs/publish-checkpoint/{user_id}` | POST | Publicar checkpoint de usuario en IPFS |
| `/api/ipfs/restore-user/{user_id}` | POST | Restaurar usuario desde IPFS |
| `/api/background/status` | GET | Estado del background worker |
| `/fl-dashboard` | GET | Dashboard de Federated Learning |
| `/decentralized-dashboard` | GET | Dashboard de red descentralizada |

---

## 13. Persistencia y Almacenamiento

### 13.1 Estructura de Archivos

```
Are/
├── backend/
│   ├── api.py                 ← FastAPI REST API (auth, chat, stats, P2P, IPFS)
│   ├── model.py               ← BebeRNN + BASE_PHRASES
│   ├── seed.py                ← Frases semilla BIP39
│   ├── database.py            ← SQLite operations
│   ├── global_knowledge.py    ← Checkpoint hereditario + Federated Learning
│   ├── p2p_discovery.py       ← P2P Discovery: registro, heartbeats, sync
│   ├── ipfs_persistence.py    ← Persistencia descentralizada en IPFS
│   ├── ipfs_knowledge.py      ← Publicación/descarga de checkpoint en IPFS
│   └── data/
│       ├── are.db             ← SQLite database
│       ├── checkpoints/
│       │   └── {user_id}.pt   ← Checkpoints por usuario
│       ├── global/
│       │   └── global_checkpoint.pt  ← Checkpoint global
│       ├── ipfs/
│       │   └── latest_cid.json       ← Último CID publicado
│       └── federated/
│           └── round_0/              ← Weight deltas de FL
├── frontend/
│   ├── decentralized-dashboard.html  ← Dashboard P2P/IPFS
│   └── fl-dashboard.html             ← Dashboard Federated Learning
docker-compose.yml              ← Multi-nodo (master + test)
PAPER.md                        ← Este documento
PAPER.html                      ← Versión HTML con diagramas Mermaid
```

### 13.2 Base de Datos SQLite

Tablas:
- **users**: id, seed_phrase, seed_hash, short_id, total_interactions, vocab_size
- **conversations**: id, user_id, title, timestamps
- **messages**: id, conversation_id, role, content, training_loss, training_accuracy
- **model_checkpoints**: user_id, path, vocab_size, interactions
- **peers**: node_id, name, host, api_port, node_ipfs_id, last_seen, is_active, metadata
- **ipfs_pins**: cid, pin_type, reference, size_bytes, pinned_at, metadata
- **federated_deltas**: id, user_id, round_num, delta_path, contributed_at
- **fl_state**: current_round, pending_count, last_aggregated_at, auto_min_deltas, auto_max_hours

---

## 14. Generación de Respuestas

### 14.1 Parámetros de Generación

| Parámetro | Default | Efecto |
|---|---|---|
| `max_length` | 50 | Longitud máxima de respuesta |
| `temperature` | 0.9 | Controla creatividad (mayor = más aleatorio) |
| `top_k` | 35 | Solo considera los top K candidatos |
| `repetition_penalty` | 1.2 | Penaliza palabras ya usadas |
| `min_eos_threshold` | 10 | Mínimo de tokens antes de terminar |

### 14.2 Penalización Progresiva

En lugar de penalizar uniformemente todas las palabras repetidas, la penalización crece con cada uso:

| Veces usada | Penalización | Efecto |
|---|---|---|
| 1ª vez | / 1.2 | Penalización suave (permite reuso natural) |
| 2ª vez | / 1.35 | Penalización notable |
| 3ª vez | / 1.50 | Penalización fuerte |
| 4ª vez | / 1.65 | Casi imposible de repetir |

### 14.3 Fallback

Si la respuesta generada es demasiado corta (< 3 caracteres), se reintenta con parámetros más creativos:
- `max_length=70`, `temperature=1.1`, `top_k=50`

---

## 15. Métricas y Seguimiento

### 15.1 Estadísticas por Usuario

Endpoint `GET /api/stats/{user_id}` retorna:
- `vocab_size` — palabras que ha aprendido
- `total_params` — parámetros del modelo
- `total_interactions` — mensajes enviados
- `total_conversations` — conversaciones
- `total_messages` — mensajes totales

### 15.2 Estadísticas Globales

Endpoint `GET /api/global/stats` retorna:
- Estado del checkpoint (vocabulario, tamaño, palabras)
- Total de usuarios, conversaciones, mensajes
- Lista de usuarios con sus estadísticas
- Tamaño y CID del checkpoint en IPFS

---

## 16. Limitaciones y Trabajo Futuro

### 16.1 Limitaciones Actuales

1. **Modelo pequeño**: ~50K parámetros limita la complejidad de oraciones
2. **Aprendizaje lento**: Se necesitan ~1000 interacciones para coherencia básica
3. **Sin memoria a largo plazo**: Solo aprende del contexto inmediato
4. **Tokenización simple**: Separación por espacios, sin subword tokenization

### 16.2 Próximos Pasos

<ul>
    <li><input type="checkbox" checked disabled> <strong>Federated Learning</strong> — Nodos que periódicamente envían actualizaciones al modelo central</li>
    <li><input type="checkbox" checked disabled> <strong>IPFS Integration</strong> — Almacenamiento descentralizado en IPFS</li>
    <li><input type="checkbox" checked disabled> <strong>P2P Discovery</strong> — Descubrimiento descentralizado de nodos Are</li>
    <li><input type="checkbox" checked disabled> <strong>Background Worker</strong> — Tareas periódicas automáticas</li>
    <li><input type="checkbox" checked disabled> <strong>Decentralized Dashboard</strong> — Monitoreo en vivo de la red P2P/IPFS</li>
    <li><input type="checkbox" checked disabled> <strong>Multi-node Deployment</strong> — Múltiples nodos Are colaborando (docker-compose)</li>
    <li><input type="checkbox" checked disabled> <strong>Exportación a ONNX</strong> — Inferencia sin PyTorch (torch.onnx.export)</li>
    <li><input type="checkbox" checked disabled> <strong>Web UI</strong> — Interfaz SiriInterface + AuthScreen conectada a la API real</li>
    <li><input type="checkbox" checked disabled> <strong>Importación/Exportación</strong> — Compartir Ares entre nodos</li>
    <li><input type="checkbox" checked disabled> <strong>Múltiples idiomas</strong> — Frases base en inglés + wordlist EN + parámetro language</li>
</ul>

---

## 17. Referencias

- **BIP39**: Mnemonic code for generating deterministic keys. Bitcoin Improvement Proposal 39.
- **GRU**: Cho et al., "Learning Phrase Representations using RNN Encoder-Decoder for Statistical Machine Translation", 2014.
- **AdamW**: Loshchilov & Hutter, "Decoupled Weight Decay Regularization", 2017.
- **SHA-256**: NIST FIPS PUB 180-4, "Secure Hash Standard", 2015.
- **IPFS**: Benet, "IPFS — Content Addressed, Versioned, P2P File System", 2014.

---

## Apéndice A: Lista Completa de BASE_PHRASES

```
Saludos:
  "hola como estas"
  "bien gracias y tu"
  "muy bien gracias"
  "que tal todo"
  "todo bien por aqui"
  "me alegro mucho"
  "un gusto conocerte"
  "igualmente mucho gusto"
  "encantada de conocerte"
  "que cuentas hoy"
  "nada nuevo por aqui"
  "cuentame algo interesante"

Identidad Combinada:
  "como te llamas me llamo are"
  "quien eres soy are tu asistente personal"
  "que eres soy un asistente personal"
  "cual es tu nombre soy are"
  "me llamo are"
  "soy are"
  "soy are tu asistente personal"
  "me llamo are y soy tu asistente"
  "soy un asistente personal"
  "soy tu asistente personal are"
  "puedo ayudarte con lo que necesites"
  "soy are un asistente inteligente"

Preguntas y Respuestas:
  "te tengo una pregunta"
  "claro dime tu pregunta"
  "no entiendo muy bien"
  "puedes repetir por favor"
  "claro que si"
  "por supuesto"
  "que bonito mensaje"
  "me gusta mucho eso"

Motivación:
  "sigue adelante siempre"
  "nunca te rindas"
  "cada dia se aprende algo nuevo"
  "el conocimiento es poder"
  "la practica hace al maestro"
  "poco a poco voy aprendiendo"
  "gracias por enseñarme"
  "es un placer aprender contigo"

Colores:
  "el cielo es azul"
  "el sol es amarillo"
  "la hierba es verde"
  "la nieve es blanca"
  "las rosas son rojas"
  "el mar es azul"
  "de que color es el cielo azul"
  "de que color es el sol amarillo"

Números:
  "uno dos tres cuatro cinco"
  "seis siete ocho nueve diez"
  "sabes contar uno dos tres"
  "cuenta conmigo uno dos tres"
  "aprende a contar del uno al diez"

Animales:
  "que dice el perro el perro ladra"
  "que dice el gato el gato maulla"
  "que dice la vaca la vaca dice mu"
  "que hace el pajaro el pajaro canta"
  "el perro ladra"
  "el gato maulla"
  "el pajaro canta"
  "el pez nada en el agua"
  "el caballo corre rapido"
  "la vaca dice mu"
  "el leon es el rey de la selva"
  "el elefante es muy grande"
  "el delfin nada en el mar"

Despedidas:
  "que tengas un lindo dia"
  "hasta luego fue un placer"
  "nos vemos pronto"
  "cuidate mucho"
  "que te vaya bien"
  "estoy aqui para ayudarte"
  "preguntame lo que quieras"
  "vamos a aprender juntos"
```

## Apéndice B: Wordlist de Frases Semilla

822 palabras del español cuidadosamente seleccionadas para ser fáciles de memorizar y sin ambigüedades (ver `Are/backend/seed.py` para la lista completa).

---

*Este paper se actualiza automáticamente con cada cambio significativo en el proyecto.*

---

## Changelog

Todas las versiones significativas de Are y cambios a este documento se registran aquí.

### 2026-06-22 — v0.5.0 — Exportación ONNX + Multi-idioma + Import/Export

**Exportación a ONNX para inferencia sin PyTorch, soporte multi-idioma, y transferencia de Ares entre nodos.**

#### Agregado
- `export_to_onnx()` — exportación de BebeRNN a formato ONNX con dimensión de secuencia fija (16 tokens)
  - Endpoint `POST /api/model/export-onnx/{user_id}` — descarga del archivo .onnx
  - Headers HTTP con metadata del modelo: vocab size y parámetros
- `BASE_PHRASES_EN` — 75 frases base en inglés (saludos, identidad, colores, números, animales, despedidas)
- `WORDLIST_EN` — wordlist de 822 palabras en inglés BIP39-style para frases semilla
- Parámetro `language` en cadena completa:
  - `POST /api/model/generate-phrase?language=en` — generar frases en inglés
  - `POST /api/auth/create` — campo `language` para seedear modelo en el idioma del usuario
  - Almacenamiento en DB: columna `users.language` con migración automática
- Endpoint `POST /api/model/import` — importar checkpoint de usuario (body raw .pt)
  - Validación: verifica que el archivo sea un checkpoint PyTorch válido
  - Cache invalidation: borra modelo en memoria para que se cargue fresco
- Dependencias Python: `onnx>=1.16.0`, `onnxscript>=0.1.0`

#### Modificado
- `seed.py`: `WORDLIST` → `WORDLIST_ES`, agregado `WORDLIST_EN`, `WORDLISTS` dict, `language` en `generate_phrase()`/`validate_phrase()`
- `model.py`: `BASE_PHRASES` de lista a dict `{"es": [...], "en": [...]}`, `seed_base_knowledge(language)`
- `global_knowledge.py`: `create_model_with_heritage(seed_int, language)`
- `ensure_base_knowledge(language)` — ahora acepta idioma para re-seed
- `validate_phrase()` — pre-computa wordset unificado para mejor performance

### 2026-06-22 — v0.4.0 — Red P2P Descentralizada

**Infraestructura P2P, IPFS, background worker y dashboard descentralizado.**

#### Agregado
- `p2p_discovery.py` — módulo completo de descubrimiento descentralizado de nodos Are
  - Registro bidireccional entre pares vía HTTP
  - Publicación en IPFS DHT / IPNS para descubrimiento autónomo
  - Heartbeats periódicos para detectar nodos caídos
  - Sincronización de checkpoint global entre pares
- `ipfs_persistence.py` — persistencia descentralizada en IPFS
  - Publicación automática de checkpoints de usuario, conversaciones e identidad del nodo
  - Restauración de usuarios desde IPFS por CID
  - Vista completa de datos almacenados en IPFS
- `ipfs_knowledge.py` — publicación/descarga del checkpoint global en IPFS
  - Subida del modelo a IPFS con integridad SHA-256
  - Descarga desde IPFS por CID para reconstrucción en cualquier nodo
  - Cache de último CID publicado
- Background worker asíncrono (`_background_p2p_worker()`) con 3 tareas periódicas:
  - 📡 P2P Publish cada 6h — publica nodo en IPFS/IPNS
  - 💓 Peer Heartbeat cada 30min — notifica a peers que sigue vivo
  - 📤 IPFS Sync cada 1h — sincroniza datos a IPFS
  - Configurable via env vars: `P2P_PUBLISH_INTERVAL_HOURS`, `P2P_HEARTBEAT_INTERVAL_MINUTES`, `IPFS_SYNC_INTERVAL_HOURS`
- `decentralized-dashboard.html` — dashboard web para monitoreo en vivo
  - 5 cards de resumen: Nodo, IPFS, Peers P2P, Pins, Vocabulario
  - 6 secciones detalladas con auto-refresh cada 15s
  - Acciones: Sincronizar a IPFS, Publicar en P2P
  - Sección de Background Worker con próximas ejecuciones programadas
- Soporte multi-nodo en `docker-compose.yml` (2 servicios: master + test)
- Endpoints P2P: 7 nuevas rutas (`/api/p2p/*`)
- Endpoints IPFS: 5 nuevas rutas (`/api/ipfs/*`)
- Endpoint: `GET /api/background/status` para monitoreo del worker
- Rutas de dashboard: `/decentralized-dashboard`, `/fl-dashboard`

#### Modificado
- `api.py` — nuevas rutas P2P/IPFS/background + startup del background worker como asyncio task
- `docker-compose.yml` — dos servicios Are con configuraciones independientes
- `database.py` — nuevas tablas `peers` e `ipfs_pins`

#### Corregido
- `sync_checkpoint_from_peer()` — bug de descarga: ahora guarda en `data/global/` (no `data/ipfs/`)
  - Flujo simplificado: IPFS → HTTP → backup (sin código duplicado)
  - Verificación post-descarga (tamaño > 1KB)
  - Backup automático del checkpoint local antes de sobrescribir

### 2026-06-21 — v0.3.0 — Aprendizaje Federado

**Weight deltas y Federated Averaging entre usuarios.**

#### Agregado
- `federated_deltas` / `fl_state` — tablas SQLite para Federated Learning
- `compute_weight_delta()` — delta = user_weights - global_weights (solo params coincidentes)
- `apply_aggregated_delta()` — FedAvg: promedia todos los deltas de la ronda y aplica al global
- Endpoints FL: `GET /api/global/federated/status`, `POST /api/global/federated/contribute`, `POST /api/global/federated/aggregate`
- `chat()` ahora contribuye automáticamente weight deltas después de cada entrenamiento
- `GET /api/global/checkpoint` — descarga directa del checkpoint global
- Soporte para nodos externos vía base64 en `/api/global/federated/contribute`

#### Modificado
- `global_knowledge.py` — nuevas funciones FL con graceful degradation
- `database.py` — nuevas tablas `federated_deltas` y `fl_state`
- `api.py` — nuevos endpoints + auto-contribución FL en flujo de chat

---

### 2026-06-21 — v0.2.0 — Checkpoint Hereditario

**Nuevo sistema de herencia de conocimiento entre usuarios.**

#### Agregado
- `global_knowledge.py` — nuevo módulo para gestión de checkpoint global
- `create_model_with_heritage()` — nuevos usuarios heredan vocabulario global 
- `sync_user_vocab_to_global()` — sincronización de nuevas palabras al checkpoint global
- `pull_global_vocab()` — usuarios existentes jalan vocabulario nuevo al cargar
- `get_global_stats_detailed()` — estadísticas detalladas del checkpoint global
- Endpoint `GET /api/global/stats` — reemplaza al viejo `/api/global-stats`
- `PAPER.md` — whitepaper técnico del proyecto

#### Modificado
- `api.py:_get_or_create_model()` — nuevos usuarios usan `create_model_with_heritage`
- `api.py:chat()` — después de cada interacción sincroniza nuevas palabras al global
- `api.py:_get_or_create_model()` — usuarios existentes jalan vocabulario global al cargar

#### Eliminado
- Endpoint `/api/global-stats` (reemplazado por `/api/global/stats`)

---

### 2026-06-20 — v0.1.5 — Conocimiento Base Expandido

**Se agregaron 19 nuevas frases a BASE_PHRASES en 3 categorías.**

#### Agregado
- Categoría **Colores** (8 frases, 2 combinadas Q&A)
- Categoría **Números** (5 frases)
- Categoría **Animales** (13 frases, 4 combinadas Q&A)
- Frases combinadas de animales: "que dice el perro el perro ladra"
- Vocabulario de BASE_PHRASES: 154 palabras únicas en ~75 frases (+50 palabras por herencia)

---

### 2026-06-20 — v0.1.4 — Identidad y Frases Combinadas

**Los bebés Are ahora nacen sabiendo su nombre y propósito.**

#### Agregado
- Frases de identidad combinadas (pregunta + respuesta):
  - `"como te llamas me llamo are"`
  - `"quien eres soy are tu asistente personal"`
  - `"que eres soy un asistente personal"`
  - `"cual es tu nombre soy are"`
- 8 nuevas frases de identidad y propósito

#### Modificado
- `seed_base_knowledge()` epochs: 2 → 5 (mejor internalización)
- Tu Are `#853b5773` re-sembrado con nuevas frases

---

### 2026-06-19 — v0.1.3 — Generación Mejorada

**Respuestas más largas y menos repetitivas.**

#### Modificado
- `max_length`: 40 → 50
- `top_k`: 20 → 35
- `temperature`: 0.8 → 0.9
- `repetition_penalty`: 1.3 → 1.2
- Min EOS threshold: 8 → 10
- Penalización progresiva de repeticiones (lineal creciente)
- Import de `Counter` movido al tope del archivo
- Fallback en api.py con parámetros más creativos

---

### 2026-06-18 — v0.1.2 — Primer Release

**Versión inicial del proyecto Are.**

#### Agregado
- `BebeRNN` — red neuronal recurrente GRU de ~50K parámetros
- Sistema de frases semilla BIP39 (822 palabras en español)
- `BASE_PHRASES` — 38 frases base en español
- `seed_base_knowledge()` — pre-entrenamiento en frases base
- API REST con FastAPI (10 endpoints)
- Base de datos SQLite (usuarios, conversaciones, mensajes)
- Sistema de checkpoints por usuario
- Entrenamiento online (cada mensaje = 3 epochs)
- Generación con top-k, temperatura y penalización de repeticiones
- Frontend estático (Vue.js)
- Docker Compose para despliegue

---

> **Are** — *Inteligencia artificial que aprende desde cero, como un bebé.*
> Documentación actualizada: Junio 2026
