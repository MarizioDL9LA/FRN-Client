#!/bin/bash
# Erzeugt die deutschen Stundenansagen ansagen/stunde_00.wav ... stunde_23.wav neu.
# Normalerweise nicht nötig: die fertigen Dateien liegen im Quellcode.
# Stimme: Piper "de_DE-thorsten-medium" (Aufnahmen CC0, Modell aus nl_BE-rdh-medium, CC0).
set -e
cd "$(dirname "$0")/.."
test -f ansagen/stunde_23.wav && [ "$1" != "neu" ] && { echo "Ansagen schon vorhanden"; exit 0; }
mkdir -p ansagen
T=$(mktemp -d)
python3 -m venv "$T/v" && "$T/v/bin/pip" install -q piper-tts numpy scipy
B=https://huggingface.co/rhasspy/piper-voices/resolve/main/de/de_DE/thorsten/medium
curl -sL -o "$T/s.onnx" "$B/de_DE-thorsten-medium.onnx"
curl -sL -o "$T/s.onnx.json" "$B/de_DE-thorsten-medium.onnx.json"
IST=$( (shasum -a 256 "$T/s.onnx" 2>/dev/null || sha256sum "$T/s.onnx") | cut -c1-16)
[ "$IST" = "fd270eb3d1ebf91d" ] || { echo "Pruefsumme der Stimme falsch: $IST"; exit 1; }
"$T/v/bin/python" - "$T/s.onnx" <<'PY'
import sys, wave, numpy as np
from scipy.signal import resample_poly
from piper import PiperVoice
W = ("null ein zwei drei vier fünf sechs sieben acht neun zehn elf zwölf dreizehn vierzehn fünfzehn "
     "sechzehn siebzehn achtzehn neunzehn zwanzig einundzwanzig zweiundzwanzig dreiundzwanzig").split()
v = PiperVoice.load(sys.argv[1])
for h in range(24):
    pcm = b"".join(c.audio_int16_bytes for c in v.synthesize(f"Es ist {W[h]} Uhr."))
    a = resample_poly(np.frombuffer(pcm, dtype=np.int16).astype(np.float32), 320, 441)   # 22050 -> 16000 Hz
    a = a / max(1.0, np.abs(a).max()) * 0.89 * 32767
    with wave.open(f"ansagen/stunde_{h:02d}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(a.astype(np.int16).tobytes())
PY
rm -rf "$T"
echo "FERTIG: $(ls ansagen/*.wav | wc -l) Ansagen"
