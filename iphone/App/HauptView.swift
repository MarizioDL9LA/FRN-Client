import SwiftUI

enum Blatt: String, Identifiable {
    case menue, raeume, status, zugang, chat
    var id: String { rawValue }
}

struct HauptView: View {
    @EnvironmentObject var k: Kern
    @State private var blatt: Blatt?
    @State private var person: Person?

    struct Person: Identifiable {
        let t: Felder
        var id: String { t["ID"] ?? "" }
    }

    private var f: Farben { Farben(k.einst.s("farbmodus")) }

    var body: some View {
        VStack(spacing: 10) {
            kopf
            FunkAnzeige(f: f)
            leute
            speicher
            unten
        }
        .padding(.horizontal, 14)
        .padding(.bottom, 4)
        .background(f.hintergrund.ignoresSafeArea())
        .overlay(alignment: .top) { banner }
        .foregroundStyle(f.text)
        .preferredColorScheme(f.hell ? .light : .dark)
        .tint(f.akzent)
        .sheet(item: $blatt) { b in BlattView(blatt: b, f: f) { blatt = nil }.meldungen(k, b == .chat ? .chat : .menue) }
        .sheet(item: $person) { p in
            NavigationStack { PersonView(alt: p.t, f: f) }.farbig(f).meldungen(k, .menue)
        }
        .meldungen(k, blatt == nil && person == nil ? .haupt : .keine)
        .onAppear { if !k.einst.zugangKomplett { blatt = .zugang } }
    }

    // MARK: Kopfzeile
    private var kopf: some View {
        HStack(spacing: 12) {
            Button { blatt = .menue } label: { Image(systemName: "line.3.horizontal").font(.title2).frame(width: 44, height: 44) }
                .accessibilityIdentifier("menue").accessibilityLabel(Texte.t("Menü"))
            Button { blatt = .raeume } label: {
                VStack(alignment: .leading, spacing: 2) {
                    HStack(spacing: 5) {
                        Text(k.hier.raum).font(.title3.bold()).lineLimit(1)
                        Image(systemName: "chevron.right").font(.caption.bold()).foregroundStyle(f.gedimmt)
                    }
                    HStack(spacing: 6) {
                        Circle().fill(k.verbunden ? Farben.gruen : k.getrennt ? Farben.grau : Farben.gelb).frame(width: 8, height: 8)
                        Text(k.hier.server).font(.footnote).foregroundStyle(f.gedimmt).lineLimit(1)
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
            }
            .accessibilityIdentifier("raum")
            Button { blatt = .status } label: {
                HStack(spacing: 6) {
                    Circle().fill(Farben.status(k.status)).frame(width: 9, height: 9)
                    Text(["QRV", "QRL", "QRT"][k.status]).font(.subheadline.bold())
                }
                .padding(.horizontal, 12).frame(height: 34)
                .background(f.feld, in: Capsule()).overlay(Capsule().strokeBorder(f.rand))
            }
            .accessibilityIdentifier("status")
        }
        .buttonStyle(.plain)
    }

    @ViewBuilder private var banner: some View {
        if let b = k.banner {
            VStack(alignment: .leading, spacing: 4) {
                Text(b.titel).font(.headline)
                Text(b.text).font(.subheadline)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(14)
            .background(f.markierung, in: RoundedRectangle(cornerRadius: 16))
            .shadow(radius: 12)
            .padding(.horizontal, 14)
            .onTapGesture { k.bannerWeg() }
        }
    }

    // MARK: Teilnehmer
    private var leute: some View {
        ScrollView {
            LazyVStack(spacing: 7) {
                ForEach(Array(k.teilnehmer.enumerated()), id: \.offset) { _, t in
                    Button { person = Person(t: t) } label: { LeuteZeile(t: t, f: f) }.buttonStyle(.plain)
                }
            }
        }
        .scrollIndicators(.hidden)
        .overlay {
            if k.teilnehmer.isEmpty && !k.verbunden {
                VStack(spacing: 14) {
                    Image(systemName: "antenna.radiowaves.left.and.right").font(.system(size: 44)).foregroundStyle(f.rand)
                    Text(k.getrennt ? Texte.t("Verbinden, um Teilnehmer zu sehen") : Texte.t("Einen Moment …"))
                        .font(.subheadline).foregroundStyle(f.gedimmt)
                }
            }
        }
        .frame(maxHeight: .infinity)
    }

    // MARK: Speicherplaetze
    private var speicher: some View {
        LazyVGrid(columns: Array(repeating: GridItem(spacing: 6), count: 3), spacing: 6) {
            ForEach(Einst.plaetze, id: \.self) { n in PlatzKnopf(n: n, f: f) { verbindeOderZugang($0) } }
        }
    }

    // MARK: Verbinden, Sprechen, Chat
    private var unten: some View {
        HStack(spacing: 14) {
            Button { k.getrennt ? verbindeOderZugang(k.einst.ziel) : k.trenne() } label: {
                Text(k.getrennt ? Texte.t("Verbinden") : k.verbunden ? Texte.t("Trennen") : Texte.t("Abbrechen"))
                    .font(.headline).lineLimit(1).minimumScaleFactor(0.6)
                    .foregroundStyle(k.getrennt ? f.akzentText : f.text)
                    .padding(.horizontal, 6)
                    .frame(maxWidth: .infinity).frame(height: 52)
                    .background { if k.getrennt { RoundedRectangle(cornerRadius: 14).fill(verlauf(f.akzent, f.akzent2)) } }
                    .modifier(Karte(f: f, rund: k.getrennt ? 0 : 14).wenn(!k.getrennt))
            }
            .accessibilityIdentifier("verbinden")
            Sprechtaste(f: f)
            Button { blatt = .chat } label: {
                Label(Texte.t("Chat"), systemImage: "bubble.left.fill").font(.headline).lineLimit(1).minimumScaleFactor(0.6)
                    .frame(maxWidth: .infinity).frame(height: 52)
                    .modifier(Karte(f: f))
                    .overlay(alignment: .topTrailing) {
                        if k.ungelesen > 0 {
                            Text(k.ungelesen > 9 ? "9+" : "\(k.ungelesen)").font(.caption.bold()).foregroundStyle(.white)
                                .frame(minWidth: 22, minHeight: 22).background(f.senden, in: Circle()).offset(x: 6, y: -8)
                        }
                    }
            }
            .accessibilityIdentifier("chat")
        }
        .buttonStyle(.plain)
        .frame(height: 128)
    }

    private func verbindeOderZugang(_ z: Ziel) {
        if k.einst.zugangKomplett { k.verbindeMitHinweis(z) } else { blatt = .zugang }
    }
}

extension Kern {
    func verbindeMitHinweis(_ z: Ziel) {
        if wechselGesperrt { meldeKurz(fragt ? Texte.t("Beim Senden gesperrt") : Texte.t("Bitte kurz warten, der Wechsel läuft")) } else { verbinde(z) }
    }
}

extension ViewModifier {
    func wenn(_ an: Bool) -> Wenn<Self> { Wenn(an: an, m: self) }
}

struct Wenn<M: ViewModifier>: ViewModifier {
    let an: Bool
    let m: M
    func body(content: Content) -> some View { if an { content.modifier(m) } else { content } }
}

/// Meldefenster. Es kann nur von der Ansicht kommen, die gerade oben liegt.
enum Ebene { case keine, haupt, menue, chat }

extension View {
    func meldungen(_ k: Kern, _ e: Ebene) -> some View {
        alert(k.hinweis?.titel ?? "", isPresented: Binding(get: { e != .keine && k.hinweis != nil }, set: { if !$0 { k.hinweis = nil } })) {
            Button("OK") {}
        } message: { Text(k.hinweis?.text ?? "") }
    }

    func farbig(_ f: Farben) -> some View {
        scrollContentBackground(.hidden).background(f.hintergrund.ignoresSafeArea()).foregroundStyle(f.text).tint(f.akzent)
            .preferredColorScheme(f.hell ? .light : .dark)
    }
}

// MARK: - Funkanzeige (RX gruen, TX rot)
struct FunkAnzeige: View {
    @EnvironmentObject var k: Kern
    let f: Farben

    var body: some View {
        TimelineView(.periodic(from: .now, by: k.sprecher != nil || k.fragt ? 0.1 : 1)) { _ in inhalt }
    }

    private var inhalt: some View {
        let rx = k.sprecher != nil, tx = k.fragt, w = k.gewaehlt
        let farbig = rx || tx || w != nil
        let hell = w != nil ? f.akzentText : farbig ? .white : f.text, matt = farbig ? hell.opacity(0.85) : f.gedimmt
        let rest = k.restSekunden
        let art = w != nil ? Texte.t("WECHSLE ZU") : tx ? "TX" : rx ? "RX" : k.verbunden ? Texte.t("BEREIT") : k.getrennt ? Texte.t("GETRENNT") : Texte.t("VERBINDE")
        let gross = w?.raum ?? (tx ? (k.sendet ? Texte.t("Du sendest") : Texte.t("Bitte warten …")) : k.sprecher
            ?? (k.verbunden ? k.hier.raum : k.getrennt ? Texte.t("Nicht verbunden") : Texte.t("Bitte warten …")))
        let unter: String = !k.kurz.isEmpty && !tx ? k.kurz : w?.wo ?? (tx
            ? (k.sendet ? Texte.t("noch ") + String(format: "%d:%02d", rest / 60, rest % 60) : Texte.t("Frage Sendeerlaubnis an"))
            : rx ? k.sprecherOrt
            : k.verbunden ? (k.zuletzt.isEmpty ? "\(k.teilnehmer.count)" + Texte.t(" Teilnehmer im Raum") : Texte.t("Zuletzt ") + k.zuletzt)
            : k.getrennt && k.meldung == Texte.t("Nicht verbunden") ? Texte.t("Zum Starten „Verbinden“ antippen") : k.meldung)
        let blink = k.sendet && rest <= 10 && Int(jetzt() * 2.5) % 2 == 0
        let grund = w != nil ? verlauf(f.akzent, f.akzent2) : tx ? verlauf(blink ? Color(hex: 0xff6b4a) : f.senden, f.senden.mix(with: .black, by: 0.42))
            : rx ? verlauf(f.sprechen, f.sprechen.mix(with: .black, by: 0.45)) : verlauf(f.flaeche, f.flaeche)
        return VStack(alignment: .leading, spacing: 6) {
            HStack {
                Text(art).font(.subheadline.bold())
                Spacer()
                Text(Kern.uhr("HH:mm:ss")).font(.subheadline.monospacedDigit())
            }
            .foregroundStyle(matt)
            Text(gross).font(.system(size: 30, weight: .bold)).lineLimit(1).minimumScaleFactor(0.55).foregroundStyle(hell)
                .accessibilityIdentifier("anzeige")
            Text(unter).font(.callout).lineLimit(2).minimumScaleFactor(0.8)
                .foregroundStyle(!k.kurz.isEmpty && !farbig ? (f.hell ? Color(hex: 0x9a6700) : Farben.gelb) : matt)
                .accessibilityIdentifier("unterzeile")
            PegelBalken(db: tx ? k.ton.pegelTx : k.ton.pegelRx, grund: farbig ? .black.opacity(0.25) : f.hell ? f.rand : .black.opacity(0.3))
                .frame(height: 6).padding(.top, 4)
        }
        .padding(16)
        .frame(maxWidth: .infinity, minHeight: 132, alignment: .leading)
        .background(grund, in: RoundedRectangle(cornerRadius: 20))
        .overlay { if !farbig { RoundedRectangle(cornerRadius: 20).strokeBorder(f.rand) } }
    }
}

/// -60 bis 0 dB; gruen, gelb ab -12, rot ab -3.
struct PegelBalken: View {
    let db: Double
    let grund: Color

    var body: some View {
        GeometryReader { g in
            Capsule().fill(grund).overlay(alignment: .leading) {
                Capsule().fill(db >= -3 ? Farben.rot : db >= -12 ? Farben.gelb : Farben.gruen)
                    .frame(width: g.size.width * min(1, max(0, (db + 60) / 60)))
            }
        }
    }
}

struct LeuteZeile: View {
    @EnvironmentObject var k: Kern
    let t: Felder
    let f: Farben

    var body: some View {
        let s = k.spricht(t), farbe = k.sendet ? f.senden : f.sprechen
        HStack(spacing: 12) {
            ZStack {
                Image(systemName: bild).font(.system(size: 21)).foregroundStyle(s ? Farben.rot : Farben.status(Kern.status(t)))
                if Kern.darfNicht(t) { Image(systemName: "nosign").font(.system(size: 29)).foregroundStyle(Farben.rot) }
            }
            .frame(width: 34)
            VStack(alignment: .leading, spacing: 2) {
                HStack {
                    Text((t["ON"] ?? "") + (k.ich(t) ? Texte.t(" (du)") : "")).font(.body.weight(.semibold)).lineLimit(1)
                    Spacer(minLength: 4)
                    if Kern.art(t) != .pc { Text(t["BC"] ?? "").font(.caption).foregroundStyle(f.akzent).lineLimit(1) }
                }
                Text([t["CT"], t["DS"]].compactMap { $0 }.filter { !$0.isEmpty }.joined(separator: "  ·  "))
                    .font(.caption).foregroundStyle(f.gedimmt).lineLimit(1)
            }
        }
        .padding(.horizontal, 12).padding(.vertical, 9)
        .background(s ? farbe.opacity(0.4) : f.flaeche, in: RoundedRectangle(cornerRadius: 14))
        .overlay(RoundedRectangle(cornerRadius: 14).strokeBorder(s ? farbe : f.rand, lineWidth: s ? 1.5 : 1))
        .contentShape(Rectangle())
    }

    private var bild: String {
        switch Kern.art(t) {
        case .pc: return "desktopcomputer"
        case .gateway: return "antenna.radiowaves.left.and.right"
        case .crosslink: return "link"
        case .parrot: return "bubble.left.fill"
        }
    }
}

// MARK: - Sprechtaste
struct Sprechtaste: View {
    @EnvironmentObject var k: Kern
    let f: Farben
    @GestureState private var unten = false

    var body: some View {
        let kann = k.verbunden && k.status == 0
        let farbe = !kann ? f.rand : k.fragt ? f.senden : f.sprechen
        TimelineView(.periodic(from: .now, by: k.sendet ? 0.5 : 60)) { _ in
            VStack(spacing: 6) {
                Image(systemName: "mic.fill").font(.system(size: 36))
                Text(k.sendet ? String(format: "%d:%02d", k.restSekunden / 60, k.restSekunden % 60) : k.fragt ? Texte.t("Warte …") : Texte.t("SPRECHEN"))
                    .font(.footnote.bold()).lineLimit(1).minimumScaleFactor(0.6).padding(.horizontal, 10)
            }
            .foregroundStyle(kann ? .white : f.gedimmt)
            .frame(width: 124, height: 124)
            .background(verlauf(farbe.mix(with: .white, by: 0.16), farbe.mix(with: .black, by: 0.3)), in: Circle())
            .overlay(Circle().strokeBorder(farbe.mix(with: .white, by: 0.35), lineWidth: 2))
            .shadow(color: k.fragt ? farbe.opacity(0.8) : .clear, radius: 16)
        }
        .contentShape(Circle())
        // GestureState faellt auch dann zurueck, wenn iOS die Geste abbricht: nie versehentlich auf Sendung bleiben
        .gesture(DragGesture(minimumDistance: 0).updating($unten) { _, s, _ in s = true })
        .onChange(of: unten) { _, u in k.ptt(u) }
        .accessibilityElement()
        .accessibilityLabel(Texte.t("SPRECHEN"))
        .accessibilityIdentifier("sprechen")
        .accessibilityAddTraits(.isButton)
        .accessibilityAction { k.umschalten() }
    }
}

// MARK: - Speicherplatz: antippen = verbinden, 10 Sekunden halten = speichern (wie im PC-Client)
struct PlatzKnopf: View {
    @EnvironmentObject var k: Kern
    let n: Int
    let f: Farben
    let verbinde: (Ziel) -> Void
    private static let halten = 10
    @GestureState private var gedrueckt = false
    @State private var seit = Date.distantPast
    @State private var rest = 0                             // Sekunden bis zum Speichern, 0 = wird nicht gehalten

    var body: some View {
        let z = k.einst.platz(n), an = z != nil && k.verbunden && z == k.ziel, haelt = rest > 0
        VStack(spacing: 1) {
            Text(haelt ? Texte.t("Speichern in ") + "\(rest) s" : z == nil ? Texte.t("Speicher ") + "\(n)" : k.einst.platzName(n)).font(.subheadline.weight(.semibold))
            if let z = z, !haelt { Text(z.wo).font(.caption2).foregroundStyle(an ? f.akzentText.opacity(0.85) : f.gedimmt) }
        }
        .lineLimit(1).minimumScaleFactor(0.7)
        .foregroundStyle(an ? f.akzentText : z == nil || k.wechselGesperrt ? f.gedimmt : f.text)
        .padding(.horizontal, 6)
        .frame(maxWidth: .infinity).frame(height: 44)
        .background {
            GeometryReader { g in
                Rectangle().fill(an ? verlauf(f.akzent, f.akzent2) : z != nil ? verlauf(f.akzent.opacity(0.34), f.akzent.opacity(0.14)) : verlauf(.clear, .clear))
                Rectangle().fill(f.akzent.opacity(0.4)).frame(width: haelt ? g.size.width * Double(PlatzKnopf.halten - rest + 1) / Double(PlatzKnopf.halten) : 0)
            }
        }
        .clipShape(RoundedRectangle(cornerRadius: 11))
        .overlay { if z == nil { RoundedRectangle(cornerRadius: 11).strokeBorder(f.rand) } }
        .contentShape(Rectangle())
        // Kein onLongPressGesture: Das bricht ab, sobald der Finger in den 10 Sekunden ein wenig verrutscht
        .gesture(DragGesture(minimumDistance: 0).updating($gedrueckt) { _, an, _ in an = true }.onEnded { d in
            if Date().timeIntervalSince(seit) < 1 && hypot(d.translation.width, d.translation.height) < 30 { antippen() }
        })
        .onChange(of: gedrueckt) { _, an in if an { seit = Date() } }
        .task(id: gedrueckt) { await halten() }
        .accessibilityElement(children: .combine)
        .accessibilityIdentifier("platz\(n)")
        .accessibilityAddTraits(.isButton)
        .accessibilityAction { antippen() }
    }

    private func antippen() {
        if let z = k.einst.platz(n) { verbinde(z) } else {
            k.meldeKurz(Texte.t("Leer. ") + "\(PlatzKnopf.halten)" + Texte.t(" Sekunden halten = diesen Raum speichern"))
        }
    }

    /// Laeuft, solange der Finger liegt; beim Loslassen bricht SwiftUI die Aufgabe ab.
    private func halten() async {
        rest = 0
        if !gedrueckt { return }
        for r in stride(from: PlatzKnopf.halten, to: 0, by: -1) {
            if r < PlatzKnopf.halten { withAnimation(.linear(duration: 1)) { rest = r } }      // kurzes Antippen soll nicht flackern
            do { try await Task.sleep(for: .seconds(1)) } catch { return }
        }
        rest = 0
        k.einst.platzSetzen(n, k.hier)
        k.spiele("quittung")
        k.meldeKurz(Texte.t("Speicher ") + "\(n): \(k.hier.raum), \(k.hier.wo)" + Texte.t(" gespeichert"))
        k.neu()
    }
}
