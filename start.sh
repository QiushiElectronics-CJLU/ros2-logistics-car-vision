#!/bin/bash
# Start the real C1 scanner and the complete existing vision flow.
WS=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd) || exit 2
if [ ! -f "$WS/scripts/entrypoint.py" ] && [ -f "$WS/appli/scripts/entrypoint.py" ]; then WS="$WS/appli"; fi
exec python3 "$WS/scripts/entrypoint.py" normal "$@"
