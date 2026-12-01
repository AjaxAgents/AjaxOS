#!/usr/bin/env bash
# Start AjaxOS on Mac/Linux: creates a private Python environment the first time, then runs the server.
set -e
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
if [ ! -d .venv ]; then
  echo "First run: setting up (about a minute)..."
  "$PY" -m venv .venv
  ./.venv/bin/pip install --quiet --upgrade pip
  ./.venv/bin/pip install --quiet -r requirements.txt
fi
exec ./.venv/bin/python -m ajaxos "$@"
