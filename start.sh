#!/bin/bash
# Start the TRACE demo server and optionally open an ngrok/cloudflare tunnel.
set -e
cd "$(dirname "$0")"

PORT=${PORT:-7860}

echo "============================================="
echo " TRACE Demo Page — Starting server"
echo "============================================="

# Start server in background
python3 server.py &
SERVER_PID=$!
echo "Server PID: $SERVER_PID"
sleep 1

# Try to create a public tunnel (optional — skips gracefully if unavailable)
if command -v cloudflared &>/dev/null; then
  echo ""
  echo "Starting Cloudflare tunnel..."
  cloudflared tunnel --url "http://localhost:$PORT" &
  TUNNEL_PID=$!
  echo "Tunnel PID: $TUNNEL_PID"
elif command -v lt &>/dev/null; then
  echo ""
  echo "Starting localtunnel..."
  lt --port $PORT &
elif command -v ngrok &>/dev/null; then
  echo ""
  echo "Starting ngrok tunnel..."
  ngrok http $PORT &
else
  echo ""
  echo "No tunnel tool found (cloudflared / localtunnel / ngrok)."
  echo "Access locally at: http://localhost:$PORT"
fi

echo ""
echo "Press Ctrl+C to stop all processes."
trap "kill $SERVER_PID $TUNNEL_PID 2>/dev/null; exit" INT TERM
wait
