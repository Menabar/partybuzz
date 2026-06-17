#!/usr/bin/env bash
set -euo pipefail

MODE="${1:--dev}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

case "$MODE" in
  -dev)
    # Load .env if present
    [ -f "$SCRIPT_DIR/.env" ] && source "$SCRIPT_DIR/.env"

    # Defaults for dev
    export SECRET_KEY="${SECRET_KEY:-dev-secret-key}"
    export REMOTE_SERVER_URL="${REMOTE_SERVER_URL:-http://localhost:8000}"

    # Create venv if missing
    if [ ! -d "$SCRIPT_DIR/cloud/venv" ]; then
      echo "[deploy] Creating virtual environment..."
      python3 -m venv "$SCRIPT_DIR/cloud/venv"
      "$SCRIPT_DIR/cloud/venv/bin/pip" install -r "$SCRIPT_DIR/cloud/requirements.txt"
    fi

    # Start Remote-Server
    echo "[deploy] Starting Remote-Server on :8000 (dev mode)"
    echo "[deploy] SECRET_KEY is set"
    echo "[deploy] Press Ctrl+C to stop"
    cd "$SCRIPT_DIR/cloud"
    ./venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
    ;;

  -prod)
    # Load .env (required for prod)
    if [ ! -f "$SCRIPT_DIR/.env" ]; then
      echo "ERROR: .env file required for prod deployment."
      echo "Copy .env.example and fill in values:"
      echo "  cp .env.example .env"
      exit 1
    fi
    source "$SCRIPT_DIR/.env"

    # Required vars
    : "${DEPLOY_HOST:?Set DEPLOY_HOST in .env (e.g. user@your-server.com)}"
    : "${DEPLOY_DIR:?Set DEPLOY_DIR in .env (e.g. /opt/partybuzz)}"
    : "${SECRET_KEY:?Set SECRET_KEY in .env}"

    echo "[deploy] Deploying to $DEPLOY_HOST:$DEPLOY_DIR"

    # Ensure remote directory exists
    ssh "$DEPLOY_HOST" "mkdir -p $DEPLOY_DIR"

    # Sync cloud/ to server
    rsync -avz --delete \
      --exclude 'venv/' \
      --exclude '__pycache__/' \
      --exclude '*.pyc' \
      --exclude 'app.db' \
      "$SCRIPT_DIR/cloud/" "$DEPLOY_HOST:$DEPLOY_DIR/"

    # Remote setup & restart
    ssh "$DEPLOY_HOST" bash -s "$DEPLOY_DIR" "$SECRET_KEY" <<'REMOTE_SCRIPT'
      DEPLOY_DIR="$1"
      SECRET_KEY="$2"
      cd "$DEPLOY_DIR"

      # Setup venv
      if [ ! -d venv ]; then
        python3 -m venv venv
      fi
      venv/bin/pip install -q -r requirements.txt

      # Write systemd unit
      sudo tee /etc/systemd/system/partybuzz.service > /dev/null <<EOF
[Unit]
Description=PartyBuzz Remote Server
After=network.target

[Service]
Type=simple
User=$(whoami)
WorkingDirectory=$DEPLOY_DIR
Environment=SECRET_KEY=$SECRET_KEY
ExecStart=$DEPLOY_DIR/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

      sudo systemctl daemon-reload
      sudo systemctl enable partybuzz
      sudo systemctl restart partybuzz
      echo "[deploy] Service restarted. Status:"
      sudo systemctl status partybuzz --no-pager -l
REMOTE_SCRIPT

    echo "[deploy] Done. Remote-Server running at $DEPLOY_HOST:8000"
    ;;

  *)
    echo "Usage: ./deploy.sh [-dev|-prod]"
    echo ""
    echo "  -dev   Start Remote-Server locally (default)"
    echo "  -prod  Deploy Remote-Server to VPS via SSH"
    exit 1
    ;;
esac
