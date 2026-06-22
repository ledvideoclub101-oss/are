#!/usr/bin/env bash
#
# ── Are Node Installer ──
# Instala y configura un nodo Are en cualquier máquina con Docker.
#
# Uso:
#   curl -fsSL https://raw.githubusercontent.com/.../install.sh | bash
#   chmod +x install.sh && ./install.sh
#
# Flags:
#   --auto                Modo no-interactivo (usa defaults o env vars)
#   --name "mi-nodo"      Nombre del nodo (default: are-{hostname})
#   --host "1.2.3.4"      IP pública de este servidor (auto-detectada)
#   --master "5.6.7.8"    IP del nodo maestro para sync inicial
#   --master-port 80      Puerto del nodo maestro (default: 80)
#   --port 80             Puerto de este nodo (default: 80)
#   --repo "url"          URL del repositorio
#   --branch "main"       Rama del repositorio (default: main)
#   --no-sync             No sincronizar con nodo maestro
#   --help                Muestra esta ayuda
#
# Variables de entorno:
#   ARE_NODE_NAME, ARE_NODE_HOST, ARE_MASTER_HOST, ARE_MASTER_PORT, ARE_PORT
#

set -euo pipefail

# ── Config por defecto ──
REPO_URL="https://github.com/ledvideoclub101-oss/are.git"
REPO_BRANCH="main"
ARE_DIR="$HOME/are"

NODE_NAME="${ARE_NODE_NAME:-}"
NODE_HOST="${ARE_NODE_HOST:-}"
NODE_PORT="${ARE_PORT:-80}"

MASTER_HOST="${ARE_MASTER_HOST:-}"
MASTER_PORT="${ARE_MASTER_PORT:-80}"

AUTO_MODE=false
NO_SYNC=false

# Colores
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; BLUE='\033[0;34m'; NC='\033[0m'

log()  { echo -e "${GREEN}${1}${NC}"; }
warn() { echo -e "${YELLOW}${1}${NC}"; }
err()  { echo -e "${RED}${1}${NC}"; }
info() { echo -e "${BLUE}${1}${NC}"; }
sep()  { echo ""; echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"; echo ""; }

usage() {
    grep -E '^#' "$0" | grep -v '!/usr' | sed 's/^# //' | sed 's/^#//'
    exit 0
}

sanitize_name() {
    # Elimina caracteres no seguros para nombres Docker
    local name
    name=$(echo "$1" | tr '[:upper:]' '[:lower:]' | sed 's/[^a-z0-9_-]/-/g' | sed 's/^-\+//;s/-\+$//')
    [ -z "$name" ] && echo "are-node" || echo "$name"
}

detect_ip() {
    for cmd in "curl -4fsS https://api.ipify.org" \
               "curl -4fsS https://icanhazip.com" \
               "curl -4fsS https://ifconfig.me"; do
        local ip; ip=$($cmd 2>/dev/null) && echo "$ip" && return 0
    done
    echo ""
}

detect_hostname() {
    local h; h=$(hostname -s 2>/dev/null | tr '[:upper:]' '[:lower:]' | tr -d ' ')
    echo "are-${h:-node}"
}

check_prerequisites() {
    local missing=false

    for cmd in docker git curl; do
        if ! command -v "$cmd" &>/dev/null; then
            err "$cmd no está instalado."
            case "$cmd" in
                docker) info "Instálalo: curl -fsSL https://get.docker.com | bash" ;;
                git)    info "Instálalo: apt install git -y  (o yum install git)" ;;
                curl)   info "Instálalo: apt install curl -y (o yum install curl)" ;;
            esac
            missing=true
        else
            log "$cmd disponible"
        fi
    done

    if ! docker compose version &>/dev/null; then
        err "docker compose no está disponible."
        info "Actualiza Docker: https://docs.docker.com/engine/install/"
        missing=true
    fi

    if [ "$missing" = true ]; then
        err "Requisitos faltantes. Instálalos y vuelve a ejecutar."
        exit 1
    fi
}

# ── Parsear argumentos ──
while [[ $# -gt 0 ]]; do
    case "$1" in
        --auto)       AUTO_MODE=true; shift ;;
        --no-sync)    NO_SYNC=true; shift ;;
        --name)       NODE_NAME="$2"; shift 2 ;;
        --host)       NODE_HOST="$2"; shift 2 ;;
        --port)       NODE_PORT="$2"; shift 2 ;;
        --master)     MASTER_HOST="$2"; shift 2 ;;
        --master-port) MASTER_PORT="$2"; shift 2 ;;
        --repo)       REPO_URL="$2"; shift 2 ;;
        --branch)     REPO_BRANCH="$2"; shift 2 ;;
        --help|-h)    usage ;;
        *)           err "Argumento desconocido: $1"; usage ;;
    esac
done

# ═══════════════════════════════════════════════
# BIENVENIDA
# ═══════════════════════════════════════════════
clear
echo -e "${BLUE}"
echo "╔══════════════════════════════════════════════╗"
echo "║       Are Node Installer v1.0                ║"
echo "║   Red Neuronal Recurrente Descentralizada    ║"
echo "╚══════════════════════════════════════════════╝"
echo -e "${NC}"
sep

# ── Paso 1: Requisitos ──
echo "Requisitos..."
check_prerequisites
sep

# ── Paso 2: Configuración ──
echo "Configuracion del nodo"
echo ""

# IP
if [ -z "$NODE_HOST" ]; then
    DETECTED_IP=$(detect_ip)
    if [ -n "$DETECTED_IP" ]; then
        if [ "$AUTO_MODE" = true ]; then
            NODE_HOST="$DETECTED_IP"
            log "IP detectada: $NODE_HOST"
        else
            read -r -p "IP publica de este servidor [$DETECTED_IP]: " input
            NODE_HOST="${input:-$DETECTED_IP}"
        fi
    else
        [ "$AUTO_MODE" = true ] && { err "Usa --host para especificar la IP"; exit 1; }
        read -r -p "IP publica de este servidor: " NODE_HOST
        while [ -z "$NODE_HOST" ]; do err "La IP es obligatoria"; read -r -p "IP publica: " NODE_HOST; done
    fi
fi

# Nombre
DEFAULT_NAME=$(detect_hostname)
if [ -z "$NODE_NAME" ]; then
    if [ "$AUTO_MODE" = true ]; then
        NODE_NAME="$DEFAULT_NAME"
    else
        read -r -p "Nombre de este nodo [$DEFAULT_NAME]: " input
        NODE_NAME="${input:-$DEFAULT_NAME}"
    fi
fi
NODE_NAME=$(sanitize_name "$NODE_NAME")
log "Nombre del nodo: $NODE_NAME"

# Puerto
if [ "$AUTO_MODE" = false ]; then
    read -r -p "Puerto de este nodo [$NODE_PORT]: " input
    NODE_PORT="${input:-$NODE_PORT}"
fi

# Maestro (opcional)
if [ -z "$MASTER_HOST" ] && [ "$NO_SYNC" = false ] && [ "$AUTO_MODE" = false ]; then
    read -r -p "IP del nodo maestro (para sincronizar) [vacío si no hay]: " input
    MASTER_HOST="${input:-}"
    [ -n "$MASTER_HOST" ] && read -r -p "Puerto del maestro [$MASTER_PORT]: " input && MASTER_PORT="${input:-$MASTER_PORT}"
fi

CONTAINER_NAME="are-$(sanitize_name "$NODE_NAME")"
sep

# ── Paso 3: Clonar repositorio ──
echo "Preparando proyecto..."

if [ -d "$ARE_DIR" ]; then
    warn "El directorio $ARE_DIR ya existe."
    if [ "$AUTO_MODE" = false ]; then
        read -r -p "Sobrescribir? (borra datos locales) [s/N]: " confirm
        if [ "$confirm" = "s" ] || [ "$confirm" = "S" ]; then
            info "Borrando y clonando..."
            rm -rf "$ARE_DIR"
            git clone --depth 1 --branch "$REPO_BRANCH" "$REPO_URL" "$ARE_DIR"
        fi
    fi
else
    info "Clonando repositorio..."
    git clone --depth 1 --branch "$REPO_BRANCH" "$REPO_URL" "$ARE_DIR"
    log "Repositorio clonado"
fi

cd "$ARE_DIR"

# Frontend build
if [ -f "package.json" ]; then
    info "Construyendo frontend..."
    if npm install --silent && npm run build --silent 2>/dev/null && [ -d "dist" ]; then
        log "Frontend construido"
    else
        warn "Frontend no disponible (solo API)"
    fi
fi

# ── Paso 4: docker-compose.yml ──
echo "Generando docker-compose.yml..."
mkdir -p backend/data frontend

cat > docker-compose.yml << YAML
services:
  are-ai:
    build: .
    container_name: ${CONTAINER_NAME}
    ports:
      - "${NODE_PORT}:8000"
    volumes:
      - ./backend/data:/app/backend/data
    extra_hosts:
      - "host.docker.internal:host-gateway"
    environment:
      - PEER_NODE_NAME=${NODE_NAME}
      - PEER_NODE_HOST=${NODE_HOST}
      - PEER_API_PORT=${NODE_PORT}
      - IPFS_API_URL=http://host.docker.internal:5001/api/v0
      - P2P_PUBLISH_INTERVAL_HOURS=6
      - P2P_HEARTBEAT_INTERVAL_MINUTES=30
      - IPFS_SYNC_INTERVAL_HOURS=1
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/health"]
      interval: 30s
      timeout: 10s
      retries: 3
YAML

log "docker-compose.yml generado"

# ── Paso 5: Construir y arrancar ──
echo "Construyendo imagen Docker..."
docker compose build 2>&1 | tail -5 || { err "Error en build"; exit 1; }

info "Arrancando contenedor..."
docker compose up -d

info "Esperando health check..."
for i in $(seq 1 30); do
    sleep 2
    if curl -sf "http://localhost:${NODE_PORT}/api/health" >/dev/null 2>&1; then
        log "Contenedor listo tras $((i * 2))s"
        break
    fi
    [ "$i" -eq 30 ] && warn "Timeout. Revisa: docker logs ${CONTAINER_NAME}"
done
sep

# ── Paso 6: Registrar y sincronizar ──
if [ -n "$MASTER_HOST" ] && [ "$NO_SYNC" = false ]; then
    echo "Conectando con maestro ${MASTER_HOST}:${MASTER_PORT}..."

    # Registrar este nodo en el maestro
    REG=$(curl -sf -X POST "http://${MASTER_HOST}:${MASTER_PORT}/api/p2p/register" \
        -H "Content-Type: application/json" \
        -d "{\"node_id\":\"${CONTAINER_NAME}\",\"name\":\"${NODE_NAME}\",\"host\":\"${NODE_HOST}\",\"api_port\":${NODE_PORT}}" 2>&1 || echo "")

    [ -n "$REG" ] && log "Registrado en maestro" || warn "No se pudo registrar en maestro"

    # Registrar maestro en este nodo
    curl -sf -X POST "http://localhost:${NODE_PORT}/api/p2p/register" \
        -H "Content-Type: application/json" \
        -d "{\"node_id\":\"master-${MASTER_HOST}\",\"name\":\"are-master\",\"host\":\"${MASTER_HOST}\",\"api_port\":${MASTER_PORT}}" \
        >/dev/null 2>&1 && log "Maestro registrado en este nodo"

    # Sincronizar checkpoint
    sleep 3
    SYNC=$(curl -sf -X POST "http://localhost:${NODE_PORT}/api/p2p/sync-checkpoint?host=${MASTER_HOST}&port=${MASTER_PORT}" 2>&1 || echo "")
    echo "$SYNC" | grep -q "synced" && log "Checkpoint sincronizado" || warn "Checkpoint no disponible (se usan BASE_PHRASES)"
else
    info "Sin nodo maestro. El nodo usara BASE_PHRASES."
    echo "  Para sincronizar despues:"
    echo "  curl -X POST 'http://localhost:${NODE_PORT}/api/p2p/sync-checkpoint?host=IP_DEL_MAESTRO&port=80'"
fi
sep

# ── Paso 7: Verificación ──
echo "Verificando instalacion..."
sleep 2

echo -n "  Health check:       "
echo "$(curl -s -o /dev/null -w 'HTTP %{http_code}' "http://localhost:${NODE_PORT}/api/health" 2>/dev/null)"

echo -n "  Vocabulario global: "
V=$(curl -sf "http://localhost:${NODE_PORT}/api/global/stats" 2>/dev/null | python3 -c "import sys,json; print(json.load(sys.stdin).get('checkpoint',{}).get('vocab_size','?'))" 2>/dev/null || echo "?")
echo "$V palabras"

echo -n "  Peers conocidos:    "
P=$(curl -sf "http://localhost:${NODE_PORT}/api/p2p/peers" 2>/dev/null | python3 -c "import sys,json; print(json.load(sys.stdin).get('total_peers',0))" 2>/dev/null || echo "0")
echo "$P"

echo -n "  Background worker:  "
B=$(curl -sf "http://localhost:${NODE_PORT}/api/background/status" 2>/dev/null | python3 -c "import sys,json; print(json.load(sys.stdin).get('running',False))" 2>/dev/null || echo "?")
echo "$B"

sep

# ── Resumen ──
echo -e "${GREEN}"
echo "╔══════════════════════════════════════════════╗"
echo "║       NODO ARE INSTALADO                     ║"
echo "╚══════════════════════════════════════════════╝"
echo -e "${NC}"
echo "  ${NODE_NAME}"
echo "  http://${NODE_HOST}:${NODE_PORT}"
echo ""
echo "  Comandos:"
echo "      docker logs ${CONTAINER_NAME} -f"
echo "      docker compose down"
echo "      docker compose up -d --build"
echo ""
echo "  Dashboards:"
echo "      http://${NODE_HOST}:${NODE_PORT}/decentralized-dashboard"
echo "      http://${NODE_HOST}:${NODE_PORT}/fl-dashboard"
echo ""
[ -n "$MASTER_HOST" ] && echo "  Conectado a: ${MASTER_HOST}:${MASTER_PORT}"
echo ""
