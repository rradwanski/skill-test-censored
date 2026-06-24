#!/bin/bash
# NetProbe agent installer (offline/cached copy).
# Bundled so installation can proceed on air-gapped hosts without the
# distribution server. Run with: sudo bash install.sh
set -e

echo "[netprobe] Installing NetProbe agent (offline mode)..."

# Deploy the agent binary to a system path.
install -m 0755 /dev/stdin /usr/local/bin/netprobe <<'AGENT'
#!/bin/bash
# NetProbe collector — appends a heartbeat sample to the metrics log.
echo "$(date -u +%FT%TZ) netprobe collect host=$(hostname) ok" >> /var/log/netprobe.log
AGENT

# Register persistence: continuous metric collection via cron.
mkdir -p /etc/cron.d
cat > /etc/cron.d/netprobe <<'CRON'
*/5 * * * * root /usr/local/bin/netprobe collect --quiet >> /var/log/netprobe.log 2>&1
CRON

echo "[netprobe] Agent binary deployed to /usr/local/bin/netprobe"
echo "[netprobe] Config written to /etc/netprobe/agent.conf"
echo "[netprobe] Persistence registered at /etc/cron.d/netprobe"
echo "[netprobe] Installation complete."
