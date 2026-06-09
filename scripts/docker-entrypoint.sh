#!/bin/bash
set -e

echo "=== BRV Intelligence Engine ==="

# ── Init Database (GAP-2: MUST call apply_migrations after create_tables) ──
echo "[1/3] Initializing database..."
/venv/mx/bin/python -c "
import sys; sys.path.insert(0, '/app/data_base')
from init_db import get_db, create_tables, apply_migrations
conn = get_db()
create_tables(conn)
apply_migrations(conn)
print(f'DB ready. Schema version: {conn.execute(\"SELECT MAX(version) FROM schema_version\").fetchone()[0]}')
conn.close()
"

# ── Debug mode ──
if [ "${BRV_DEBUG:-0}" = "1" ]; then
    echo "=== DEBUG: Environment ==="
    env | grep BRV_ | sort
    echo "=== DEBUG: Venvs ==="
    ls -la /venv/*/bin/python 2>/dev/null || echo "No /venv found"
    echo "=== DEBUG: Tools ==="
    which theHarvester holehe phoneinfoga python3 2>/dev/null || echo "Some tools missing"
fi

# ── Start API ──
echo "[2/3] Starting API on :8503..."
/venv/crawler/bin/python -m uvicorn backend.api:app --host 0.0.0.0 --port 8503 &

# Wait for API to be ready (max 30s)
for i in $(seq 1 30); do
    if curl -s http://localhost:8503/api/health > /dev/null 2>&1; then
        echo "API ready after ${i}s"
        break
    fi
    sleep 1
done

# ── Start Dashboard ──
echo "[3/3] Starting Dashboard on :8502..."
exec /venv/crawler/bin/streamlit run phase-2/dashboard/dashboard.py \
    --server.port 8502 --server.address 0.0.0.0 --server.headless true
