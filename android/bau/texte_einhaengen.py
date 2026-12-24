"""Umschliesst sichtbare Texte im Quelltext mit Texte.t(...), wenn sie in assets/texte.txt stehen.
Mit --pruefe: nur melden, welche deutschen Texte noch keine Uebersetzung haben. Mehrfach ausfuehrbar."""
import glob, os, re, sys
h = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
w = {}
for z in open(h + "/assets/texte.txt", encoding="utf-8"):
    t = z.rstrip("\n").split("¦"); assert len(t) == 3 and all(t), z; assert t[0] not in w, t[0]; w[t[0]] = t
AUS = {"Gsm.java", "Texte.java", "Einst.java", "Farben.java", "Ziel.java"}
LIT = r'"(?:[^"\\]|\\.)*"'
def kern(l): return re.sub(r'^(?:\s|\\n)+|(?:\s|\\n)+$', '', l[1:-1]).replace('\\"', '"')
benutzt = set(); offen = []
for f in sorted(glob.glob(h + "/src/de/dl9la/frn/*.java")):
    if os.path.basename(f) in AUS: continue
    s = open(f, encoding="utf-8").read(); alt = s
    def eins(m):                                       # "a" + "b" ueber mehrere Zeilen ist ein Text
        teile = re.findall(LIT, m.group(0)); l = '"' + "".join(t[1:-1] for t in teile) + '"'; k = kern(l)
        vor = s[max(0, m.start() - 40):m.start()]
        if re.search(r'(?:Texte\.t\(|\.an\(|umschalten\(|case |^\s*\{|\n\s+\{)$', vor): benutzt.add(k); return m.group(0)
        if k in w: benutzt.add(k); return "Texte.t(" + m.group(0) + ")"
        if re.search(r'[A-Za-zÄÖÜäöüß]{3}', k) and re.search(r'[ äöüßÄÖÜ]|^[A-ZÄÖÜ][a-zäöü]+$', k): offen.append(os.path.basename(f) + ": " + k)
        return m.group(0)
    n = re.sub(r'//[^\n]*|/\*.*?\*/|' + LIT + r'(?:\s*\+\s*' + LIT + r')*', lambda m: m.group(0) if m.group(0)[0] == "/" else eins(m), s, flags=re.S)
    if n != alt and "--pruefe" not in sys.argv: open(f, "w", encoding="utf-8").write(n)
print("ohne Uebersetzung:"); print("\n".join(offen)); print("unbenutzt:", sorted(set(w) - benutzt))
