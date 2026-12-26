#!/bin/bash
# Gateway-Test (Linux, braucht pulseaudio, libasound2-plugins und einen laufenden FRN-Server auf 127.0.0.1:10024 mit Raum "Room")
export HOME=${TESTHOME:-/tmp/e2e/home}; mkdir -p "$HOME"
printf 'pcm.!default pulse\nctl.!default pulse\n' > "$HOME/.asoundrc"
pulseaudio -k 2>/dev/null; sleep 1
pulseaudio -D --exit-idle-time=-1 -n --load="module-native-protocol-unix" \
  --load="module-null-sink sink_name=funk_rx" --load="module-null-sink sink_name=funk_tx" 2>/dev/null
sleep 1
pactl set-default-source funk_rx.monitor; pactl set-default-sink funk_tx
timeout 110 "${PYTHON:-python3}" -u "$(dirname "$0")/${1:-gateway_test.py}"
