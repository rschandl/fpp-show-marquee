#!/bin/bash
: "${FPPDIR:=/opt/fpp}"
. "${FPPDIR}/scripts/common"
NAME=fpp-now-playing-display
systemctl disable --now "$NAME.service" 2>/dev/null || true
rm -f "/etc/systemd/system/$NAME.service"
systemctl daemon-reload
# FPP 10.4 distinguishes uninstall from reinstall.
if [ "${FPP_PLUGIN_REINSTALL:-0}" != "1" ]; then
    rm -f "${MEDIADIR}/plugindata/$NAME/config.json"
    rmdir "${MEDIADIR}/plugindata/$NAME" 2>/dev/null || true
fi
exit 0
