#!/bin/bash
# Ende-zu-Ende-Test (Linux, braucht pulseaudio + installiertes frn-client .deb): Ton -> Mikro (PulseAudio) -> FRN-Client (ALSA) -> Server -> Parrot -> Lautsprecher
export HOME=/tmp/e2e/home; rm -rf $HOME; mkdir -p $HOME
pulseaudio -k 2>/dev/null; sleep 1
pulseaudio -D --exit-idle-time=-1 -n --load="module-native-protocol-unix" \
  --load="module-null-sink sink_name=mikro" --load="module-null-sink sink_name=lautsprecher" 2>/dev/null
sleep 2
pactl set-default-source mikro.monitor; pactl set-default-sink lautsprecher
python3 -c "
import wave,math,struct
w=wave.open('/tmp/e2e/sinus.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000)
w.writeframes(b''.join(struct.pack('<h',int(12000*math.sin(2*math.pi*600*i/48000))) for i in range(48000*20)))"
paplay --device=mikro /tmp/e2e/sinus.wav & PL=$!
rm -f /tmp/e2e/server_empfang.gsm
python3 "$(dirname "$0")/parrot_srv.py" > /tmp/e2e/server.log 2>&1 & SV=$!
sleep 1
parec --device=lautsprecher.monitor --format=s16le --rate=8000 --channels=1 /tmp/e2e/lautsprecher.raw & PR=$!
cd /opt/frn-client && QT_QPA_PLATFORM=offscreen timeout 40 ./python/bin/python3 -I -u "$(dirname "$(readlink -f "$0")")/app_test.py" 2>&1 | grep -v propagate
kill $PL $SV $PR 2>/dev/null
echo "--- Server:"; cat /tmp/e2e/server.log
cd /opt/frn-client && ./python/bin/python3 -I -c "
import sys,array,math; sys.path.insert(0,'app'); import gsm_codec
d=gsm_codec.Dekoder(); g=open('/tmp/e2e/server_empfang.gsm','rb').read(); pcm=b''
for i in range(0,len(g),325): pcm+=d.paket(g[i:i+325])
a=array.array('h',pcm); n=len(a)
if n:
  mitte=a[n//4:3*n//4]; nd=sum(1 for i in range(1,len(mitte)) if (mitte[i-1]<0)!=(mitte[i]<0))
  print(f'Beim Server angekommen: {len(g)//325} Pakete, {n/8000:.1f} s Ton, Spitze {max(abs(x) for x in a)}, Frequenz ca. {nd/2/(len(mitte)/8000):.0f} Hz (gesendet 600 Hz)')
else: print('Beim Server: KEIN TON')
r=array.array('h',open('/tmp/e2e/lautsprecher.raw','rb').read())
lauter=[i for i in range(0,len(r),800) if max(abs(x) for x in r[i:i+800] or [0])>2000]
print(f'Am Lautsprecher (Parrot-Echo): {len(lauter)*0.1:.1f} s hörbarer Ton, Spitze {max((abs(x) for x in r), default=0)}')
"
