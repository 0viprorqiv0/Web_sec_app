#!/bin/sh
# Run the local sign-in comparison.
set -eu
CDPATH='' cd "$(dirname "$0")"

case "${1:-}" in
  -h|--help|help)
    cat <<'EOF'
Usage: sh start-web.sh [compare|start|status|verify|check|prepare|stop]
  compare   Start and test HTTP + HTTPS on loopback (default)
  start     Close the HTTP comparison port, start and test HTTPS only
  status    Show service health and published ports
  verify    Verify HTTPS identity and the portal login page
  check     Run the integration checks (add --compare for both ports)
  prepare   Create or validate local certificates and the demo key
  stop      Stop WebSecApp and keep its credentials
EOF
    exit 0
    ;;
esac

if [ "$#" -eq 0 ]; then
  set -- compare
fi

for python in python3 python; do
  if command -v "$python" >/dev/null 2>&1 &&
      "$python" -c 'import ssl, sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
    case "$1" in
      check)
        shift
        exec "$python" websecapp/check_lab.py "$@"
        ;;
      start|compare)
        # Let argparse handle help and unexpected arguments without running tests.
        if [ "$#" -ne 1 ]; then
          exec "$python" websecapp/lab.py "$@"
        fi
        "$python" websecapp/lab.py "$1"
        if [ "$1" = compare ]; then
          set -- --compare
        else
          set --
        fi
        echo "Running WebSecApp integration checks. Wait before signing in."
        "$python" -u websecapp/check_lab.py "$@" || {
          result=$?
          echo "WebSecApp checks failed. Inspect: sh start-web.sh status" >&2
          exit "$result"
        }
        echo "WebSecApp checks passed. Ready to sign in."
        exit 0
        ;;
      *) exec "$python" websecapp/lab.py "$@" ;;
    esac
  fi
done
echo "Python 3.11+ with SSL support is required." >&2
exit 1
