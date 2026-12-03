#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

STAMP="$(date +%F-%H%M)"

docker compose exec -T app python - "$STAMP" <<'PY'
import glob
import os
import sqlite3
import sys
import time

stamp = sys.argv[1]
src = sqlite3.connect("/data/oral_english.db")
dst = sqlite3.connect(f"/data/backup-{stamp}.db")
src.backup(dst)
dst.close()
src.close()

cutoff = time.time() - 7 * 24 * 3600
for path in glob.glob("/data/backup-*.db"):
    if os.path.getmtime(path) < cutoff:
        os.remove(path)

print(f"backup-{stamp}.db")
PY

echo "backup finished: ${STAMP}"
