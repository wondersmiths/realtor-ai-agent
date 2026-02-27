#!/usr/bin/env bash
# =============================================================================
# setup.sh - One-shot setup script for the Real Estate AI Agent
#
# What it does:
#   1. Checks prerequisites (Python 3.10+, Node.js 18+, Docker)
#   2. Clones BusinessBot if the directory is not already present
#   3. Creates a Python virtual environment and installs dependencies
#   4. Loads sample data into the JSON store
#   5. Optionally builds & starts Docker Compose services
#   6. Prints post-setup instructions
#
# Usage:
#   chmod +x setup.sh
#   ./setup.sh              # interactive (prompts for Docker start)
#   ./setup.sh --docker     # non-interactive: build & start Docker after setup
#   ./setup.sh --no-docker  # non-interactive: skip Docker entirely
# =============================================================================

set -euo pipefail

# ---- Colour helpers (degrade to plain text if terminal lacks support) --------
if command -v tput &>/dev/null && [ "$(tput colors 2>/dev/null || echo 0)" -ge 8 ]; then
    GREEN=$(tput setaf 2)
    YELLOW=$(tput setaf 3)
    RED=$(tput setaf 1)
    CYAN=$(tput setaf 6)
    BOLD=$(tput bold)
    RESET=$(tput sgr0)
else
    GREEN="" YELLOW="" RED="" CYAN="" BOLD="" RESET=""
fi

info()  { echo "${GREEN}[OK]${RESET}   $*"; }
warn()  { echo "${YELLOW}[WARN]${RESET} $*"; }
fail()  { echo "${RED}[FAIL]${RESET} $*"; }
header(){ echo ""; echo "${BOLD}${CYAN}==> $*${RESET}"; }

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"

BUSINESSBOT_REPO="https://github.com/nanobot-ai/BusinessBot.git"
VENV_DIR="$PROJECT_DIR/venv"

# ---- Parse arguments ---------------------------------------------------------
DOCKER_FLAG=""
for arg in "$@"; do
    case "$arg" in
        --docker)    DOCKER_FLAG="yes" ;;
        --no-docker) DOCKER_FLAG="no"  ;;
    esac
done

# =============================================================================
# 1. Prerequisite checks
# =============================================================================
header "Checking prerequisites"

# -- Python 3.10+ -------------------------------------------------------------
PYTHON_CMD=""
for candidate in python3.12 python3.11 python3.10 python3 python; do
    if command -v "$candidate" &>/dev/null; then
        ver=$("$candidate" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")' 2>/dev/null || echo "0.0")
        major=${ver%%.*}
        minor=${ver#*.}
        if [ "$major" -ge 3 ] && [ "$minor" -ge 10 ]; then
            PYTHON_CMD="$candidate"
            break
        fi
    fi
done

if [ -z "$PYTHON_CMD" ]; then
    fail "Python 3.10+ is required but not found."
    echo "  Install it from https://www.python.org/downloads/ and try again."
    exit 1
fi
info "Python: $($PYTHON_CMD --version) ($PYTHON_CMD)"

# -- Node.js 18+ --------------------------------------------------------------
NODE_OK=false
if command -v node &>/dev/null; then
    NODE_VER=$(node -v | sed 's/^v//')
    NODE_MAJOR=${NODE_VER%%.*}
    if [ "$NODE_MAJOR" -ge 18 ]; then
        NODE_OK=true
        info "Node.js: v${NODE_VER}"
    fi
fi
if [ "$NODE_OK" = false ]; then
    warn "Node.js 18+ is required for the dashboard but was not found."
    echo "  Install it from https://nodejs.org/ (the backend will still work)."
fi

# -- Docker (optional) --------------------------------------------------------
DOCKER_OK=false
if command -v docker &>/dev/null; then
    DOCKER_VER=$(docker --version 2>/dev/null || echo "unknown")
    info "Docker: $DOCKER_VER"
    DOCKER_OK=true
else
    warn "Docker is not installed (optional, needed for containerised deployment)."
fi

COMPOSE_OK=false
if command -v docker &>/dev/null && docker compose version &>/dev/null 2>&1; then
    info "Docker Compose: $(docker compose version --short 2>/dev/null || echo "available")"
    COMPOSE_OK=true
elif command -v docker-compose &>/dev/null; then
    info "Docker Compose (standalone): $(docker-compose --version 2>/dev/null)"
    COMPOSE_OK=true
else
    warn "Docker Compose not found. You can still run services manually."
fi

# =============================================================================
# 2. Clone BusinessBot (if not present)
# =============================================================================
header "BusinessBot framework"

if [ -d "$PROJECT_DIR/BusinessBot/.git" ] || [ -f "$PROJECT_DIR/BusinessBot/nanobot/__init__.py" ]; then
    info "BusinessBot already present - skipping clone."
else
    if command -v git &>/dev/null; then
        echo "  Cloning BusinessBot from $BUSINESSBOT_REPO ..."
        git clone --depth 1 "$BUSINESSBOT_REPO" "$PROJECT_DIR/BusinessBot"
        info "BusinessBot cloned successfully."
    else
        fail "git is not installed and BusinessBot is not present."
        echo "  Install git or manually place the BusinessBot repo at $PROJECT_DIR/BusinessBot/."
        exit 1
    fi
fi

# =============================================================================
# 3. Python virtual environment & dependencies
# =============================================================================
header "Python environment"

if [ ! -d "$VENV_DIR" ]; then
    echo "  Creating virtual environment at $VENV_DIR ..."
    "$PYTHON_CMD" -m venv "$VENV_DIR"
    info "Virtual environment created."
else
    info "Virtual environment already exists."
fi

# Activate the venv for this script's duration
# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

echo "  Upgrading pip..."
pip install --quiet --upgrade pip

echo "  Installing Python dependencies from requirements.txt ..."
pip install --quiet -r "$PROJECT_DIR/requirements.txt"
info "Python dependencies installed."

# =============================================================================
# 4. Load sample data
# =============================================================================
header "Sample data"

echo "  Loading sample data into JSON store..."
"$PYTHON_CMD" -c "
import sys
sys.path.insert(0, '$PROJECT_DIR')
from realtor.load_sample_data import load_sample_data
load_sample_data(force=False)
"
info "Sample data loaded."

# =============================================================================
# 5. Environment file
# =============================================================================
header "Environment configuration"

if [ -f "$PROJECT_DIR/.env" ]; then
    info ".env file already exists."
    echo "  Review and update it with your real API keys before running."
else
    if [ -f "$PROJECT_DIR/.env.example" ]; then
        cp "$PROJECT_DIR/.env.example" "$PROJECT_DIR/.env"
        warn "Created .env from .env.example. Please fill in your API keys."
    else
        warn "No .env file found. Create one based on the project documentation."
    fi
fi

# =============================================================================
# 6. Optionally start Docker Compose
# =============================================================================
header "Docker deployment (optional)"

if [ "$DOCKER_OK" = true ] && [ "$COMPOSE_OK" = true ]; then
    if [ "$DOCKER_FLAG" = "yes" ]; then
        START_DOCKER=true
    elif [ "$DOCKER_FLAG" = "no" ]; then
        START_DOCKER=false
    else
        echo "  Would you like to build and start Docker services now? (y/N)"
        read -r answer
        case "$answer" in
            [yY]|[yY][eE][sS]) START_DOCKER=true ;;
            *) START_DOCKER=false ;;
        esac
    fi

    if [ "$START_DOCKER" = true ]; then
        echo "  Building and starting Docker services..."
        if docker compose version &>/dev/null 2>&1; then
            docker compose -f "$PROJECT_DIR/docker/docker-compose.override.yml" up --build -d
        else
            docker-compose -f "$PROJECT_DIR/docker/docker-compose.override.yml" up --build -d
        fi
        info "Docker services started."
    else
        info "Skipping Docker start."
    fi
else
    info "Docker/Compose not available. Skipping container deployment."
fi

# =============================================================================
# 7. Summary & next steps
# =============================================================================
header "Setup complete!"

cat <<EOF

${BOLD}Project structure:${RESET}
  $PROJECT_DIR/
    BusinessBot/      - Core agent framework
    realtor/          - Real estate tools, data, and API
    dashboard/        - Frontend dashboard (Node.js)
    docker/           - Dockerfile and Compose config
    config.json       - Agent configuration
    .env              - Environment variables (API keys, etc.)

${BOLD}Quick start (local development):${RESET}

  1. Activate the virtual environment:
     ${CYAN}source $VENV_DIR/bin/activate${RESET}

  2. Start the API server:
     ${CYAN}python -m uvicorn realtor.api:app --host 0.0.0.0 --port 18080 --reload${RESET}

  3. Access the API:
     ${CYAN}http://localhost:18080/docs${RESET}          (Swagger UI)
     ${CYAN}http://localhost:18080/api/data/leads${RESET} (Leads endpoint)

${BOLD}Quick start (Docker):${RESET}

  ${CYAN}docker compose -f docker/docker-compose.override.yml up --build${RESET}

  Then access:
     Backend:   http://localhost:18080
     Dashboard: http://localhost:3000

${BOLD}WebSocket dashboard feed:${RESET}
  ${CYAN}ws://localhost:18080/ws/dashboard${RESET}

${BOLD}Important:${RESET}
  - Update .env with your real ANTHROPIC_API_KEY before using the agent.
  - Review config.json to enable/disable channels (SMS, email, WhatsApp).

EOF
