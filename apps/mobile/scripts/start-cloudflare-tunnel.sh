#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
if ss -ltn | grep -qE ':8081[[:space:]]'; then
  echo "Port 8081 is in use. Stop the previous Expo server first." >&2
  exit 1
fi
cloudflared_bin="$(command -v cloudflared || true)"
if [[ -z "$cloudflared_bin" ]]; then
  cloudflared_bin="$HOME/.local/bin/cloudflared"
  if [[ ! -x "$cloudflared_bin" ]]; then
    mkdir -p "$(dirname "$cloudflared_bin")"
    curl -fLsS --retry 2 -o "$cloudflared_bin" \
      https://github.com/cloudflare/cloudflared/releases/download/2026.9.3/cloudflared-linux-amd64
    chmod +x "$cloudflared_bin"
  fi
fi

tunnel_log="$(mktemp)"
"$cloudflared_bin" tunnel --url http://127.0.0.1:8081 --no-autoupdate \
  >"$tunnel_log" 2>&1 &
tunnel_pid=$!
cleanup() {
  kill "$tunnel_pid" 2>/dev/null || true
  rm -f "$tunnel_log"
}
trap cleanup EXIT
public_url=""
for attempt in {1..40}; do
  public_url="$(sed -nE 's/.*(https:\/\/[a-z0-9-]+\.trycloudflare\.com).*/\1/p' "$tunnel_log" | head -n 1)"
  if [[ -n "$public_url" ]]; then
    break
  fi
  if ! kill -0 "$tunnel_pid" 2>/dev/null; then
    cat "$tunnel_log" >&2
    exit 1
  fi
  sleep 1
done
if [[ -z "$public_url" ]]; then
  cat "$tunnel_log" >&2
  echo "Cloudflare tunnel did not start." >&2
  exit 1
fi

echo "Open this URL in Expo Go: exps://${public_url#https://}"
echo "Keep this terminal open while testing. Press Ctrl+C to stop."
EXPO_PACKAGER_PROXY_URL="$public_url" ./node_modules/.bin/expo start --lan
