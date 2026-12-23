#!/bin/bash
set -e
: "${FPPDIR:=/opt/fpp}"
. "${FPPDIR}/scripts/common"
PLUGIN_DIR=$(cd "$(dirname "$0")/.." && pwd)
NAME=fpp-now-playing-display
DATA="${MEDIADIR}/plugindata/$NAME"
LOGFILE="${LOGDIR}/plugin-$NAME.log"
SERVICE="/etc/systemd/system/$NAME.service"

# FPP installs packages declared in pluginInfo.json before running this hook.
/usr/bin/python3 -c 'from PIL import Image, ImageFont'
install -d -m 0750 -o fpp -g fpp "$DATA"
if [ ! -e "$LOGFILE" ]; then
    install -m 0640 -o fpp -g fpp /dev/null "$LOGFILE"
fi
chown fpp:fpp "$LOGFILE"
# Only manage this plugin's own service; do not stop FPP or other plugins.
systemctl stop "$NAME.service" 2>/dev/null || true
cat > "$SERVICE" <<UNIT
[Unit]
Description=FPP Now Playing Display
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=fpp
Group=fpp
RuntimeDirectory=$NAME
RuntimeDirectoryMode=0700
WorkingDirectory="$PLUGIN_DIR"
ExecStart=/usr/bin/python3 "$PLUGIN_DIR/daemon.py" --data "$DATA" --socket /run/$NAME/control.sock --log "$LOGFILE"
Restart=on-failure
RestartSec=5
TimeoutStopSec=28
NoNewPrivileges=true
StandardOutput=null
StandardError=append:$LOGFILE

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable --now "$NAME.service"
echo "Now Playing Display installed. Initial output is disabled until configured."
