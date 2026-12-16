#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LAB_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
CA_CERT="${LAB_DIR}/certs/out/ca.crt"
RAW_DIR="${LAB_DIR}/pentest-results/raw"

if [[ -f "${LAB_DIR}/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "${LAB_DIR}/.env"
  set +a
fi

NGINX_BASELINE_PORT="${NGINX_BASELINE_PORT:-8443}"
APACHE_BASELINE_PORT="${APACHE_BASELINE_PORT:-8444}"
NGINX_HARDENED_PORT="${NGINX_HARDENED_PORT:-9443}"
APACHE_HARDENED_PORT="${APACHE_HARDENED_PORT:-9444}"

MODE="full"
TARGET="all"
IP_OVERRIDE=""

usage() {
  cat <<'EOF'
Usage: run-testssl.sh [--fast | --full] [--target <all|nginx-baseline|apache-baseline|nginx-hardened|apache-hardened>] [--ip <addr>]

Options:
  --fast     Run quick ~30s scan per target (-p -P -U -h) for live defense demo.
  --full     Run full assessment scan (-p -S -P -E -U -h) [default].
  --target   Scan a single target or all targets [default: all].
  --ip       Optional IP override passed as --ip=<addr> (e.g., 127.0.0.1 in WSL2).
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --fast)
      MODE="fast"
      shift
      ;;
    --full)
      MODE="full"
      shift
      ;;
    --target)
      if [[ $# -lt 2 ]]; then
        echo "Error: --target requires a value." >&2
        exit 1
      fi
      TARGET="$2"
      shift 2
      ;;
    --ip)
      if [[ $# -lt 2 ]]; then
        echo "Error: --ip requires an address." >&2
        exit 1
      fi
      IP_OVERRIDE="$2"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Error: Unknown argument: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

find_testssl() {
  if [[ -n "${TESTSSL_BIN:-}" ]] && [[ -x "${TESTSSL_BIN}" ]]; then
    echo "${TESTSSL_BIN}"
    return 0
  fi
  if command -v testssl.sh >/dev/null 2>&1; then
    command -v testssl.sh
    return 0
  fi
  if command -v testssl >/dev/null 2>&1; then
    command -v testssl
    return 0
  fi
  if [[ -x "${HOME}/testssl.sh/testssl.sh" ]]; then
    echo "${HOME}/testssl.sh/testssl.sh"
    return 0
  fi
  return 1
}

if ! TESTSSL_CMD="$(find_testssl)"; then
  echo "Error: testssl.sh not found. Install via 'sudo apt install testssl.sh' or clone to ~/testssl.sh, or set TESTSSL_BIN." >&2
  exit 1
fi

if [[ ! -f "$CA_CERT" ]]; then
  echo "Error: CA certificate not found at '${CA_CERT}'. Run '${LAB_DIR}/certs/gen-certs.sh' first." >&2
  exit 1
fi

mkdir -p "$RAW_DIR"

if [[ "$MODE" == "fast" ]]; then
  SCAN_FLAGS=(-p -P -U -h)
else
  SCAN_FLAGS=(-p -S -P -E -U -h)
fi

EXTRA_FLAGS=(--add-ca "$CA_CERT" --overwrite)
if [[ -n "$IP_OVERRIDE" ]]; then
  EXTRA_FLAGS+=(--ip="$IP_OVERRIDE")
fi

run_scan() {
  local name="$1"
  local port="$2"
  local prefix="${RAW_DIR}/${name}-${MODE}"
  local url="https://localhost:${port}"

  echo "=== Scanning ${name} (${url}) [${MODE}] ==="
  rm -f "${prefix}.log" "${prefix}.json" "${prefix}.csv" "${prefix}.html"
  local rc=0
  # Never use invalid --sni or --servername flags; target https://localhost:<port> directly.
  "$TESTSSL_CMD" "${SCAN_FLAGS[@]}" "${EXTRA_FLAGS[@]}" -oA "$prefix" "$url" || rc=$?
  if [[ ! -s "${prefix}.json" ]]; then
    echo "Error: scan for ${name} (${url}) failed (exit ${rc}); no output written to ${prefix}.json." >&2
    exit 1
  fi
  echo "Saved outputs with prefix: ${prefix}.{log,json,csv,html} (testssl exit ${rc})"
}

case "$TARGET" in
  all)
    run_scan "nginx-baseline" "$NGINX_BASELINE_PORT"
    run_scan "apache-baseline" "$APACHE_BASELINE_PORT"
    run_scan "nginx-hardened" "$NGINX_HARDENED_PORT"
    run_scan "apache-hardened" "$APACHE_HARDENED_PORT"
    ;;
  nginx-baseline)
    run_scan "nginx-baseline" "$NGINX_BASELINE_PORT"
    ;;
  apache-baseline)
    run_scan "apache-baseline" "$APACHE_BASELINE_PORT"
    ;;
  nginx-hardened)
    run_scan "nginx-hardened" "$NGINX_HARDENED_PORT"
    ;;
  apache-hardened)
    run_scan "apache-hardened" "$APACHE_HARDENED_PORT"
    ;;
  *)
    echo "Error: Invalid target '${TARGET}'." >&2
    usage >&2
    exit 1
    ;;
esac
