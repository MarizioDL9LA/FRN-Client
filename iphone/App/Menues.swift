import SwiftUI

/// Alles, was sich ueber die Hauptseite schiebt.
struct BlattView: View {
    @EnvironmentObject var k: Kern
    let blatt: Blatt
    let f: Farben
    let zu: () -> Void

    var body: some View {
        NavigationStack {
            Group {
                switch blatt {
                case .menue: MenueView(f: f, zu: zu)
                case .raeume: RaeumeView(f: f, zu: zu)
                case .status: StatusView(f: f, zu: zu)
                case .zugang: ZugangView(f: f)
                case .chat: ChatView(f: f).fertigKnopf()
                }
            }
            .farbig(f)
            .navigationBarTitleDisplayMode(.inline)
        }
        .environment(\.blattZu, zu)
        .farbig(f)
        .presentationDetents(blatt == .status ? [.medium] : [.large])
    }
}

extension EnvironmentValues {
    /// Schliesst das ganze Blatt, auch von einer Unterseite aus.
    @Entry var blattZu: (() -> Void)?
}

private struct FertigKnopf: ViewModifier {
    @Environment(\.blattZu) private var zu

    func body(content: Content) -> some View {
        content.toolbar {
            if let zu { ToolbarItem(placement: .confirmationAction) { Button(Texte.t("Fertig"), action: zu).accessibilityIdentifier("fertig") } }
        }
    }
}

extension View {
    func fertigKnopf() -> some View { modifier(FertigKnopf()) }
}

/// Eine Liste in den Farben des gewaehlten Farbmodus.
struct Liste<C: View>: View {
    let titel: String
    let f: Farben
    @ViewBuilder let inhalt: () -> C

    var body: some View {
        List { Group(content: inhalt).listRowBackground(f.flaeche).listRowSeparatorTint(f.rand) }
            .farbig(f)
            .navigationTitle(titel)
            .navigationBarTitleDisplayMode(.inline)
            .fertigKnopf()
    }
}

private struct Wahl: View {
    let text: String
    var unter = ""
    var punkt: Color?
    let an: Bool
    let f: Farben
    let was: () -> Void

    var body: some View {
        Button(action: was) {
            HStack(spacing: 12) {
                if let p = punkt { Circle().fill(p).frame(width: 12, height: 12) }
                VStack(alignment: .leading, spacing: 2) {
                    Text(text).foregroundStyle(f.text)
                    if !unter.isEmpty { Text(unter).font(.footnote).foregroundStyle(f.gedimmt) }
                }
                Spacer()
                if an { Image(systemName: "checkmark").foregroundStyle(f.akzent) }
            }
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
    }
}

// MARK: - Hauptmenue
struct MenueView: View {
    @EnvironmentObject var k: Kern
    let f: Farben
    let zu: () -> Void

    var body: some View {
        Liste(titel: Texte.t("Menü"), f: f) {
            Section {
                ziel(Texte.t("Raum wechseln"), "arrow.left.arrow.right", k.hier.raum) { RaeumeView(f: f, zu: zu) }
                ziel(Texte.t("Serverliste"), "server.rack") { ServerView(f: f, zu: zu) }
                ziel(Texte.t("Speicherplätze"), "star") { SpeicherView(f: f, zu: zu) }
                ziel(Texte.t("Status"), "circle.fill", ["QRV", "QRL", "QRT"][k.status]) { StatusView(f: f, zu: zu) }
                if k.frn?.darfVerwalten == true { ziel(Texte.t("Verwaltung"), "person.badge.key") { VerwaltungView(f: f) } }
            }
            Section {
                ziel(Texte.t("Zugangsdaten"), "person.text.rectangle", k.einst.s("rufzeichen")) { ZugangView(f: f) }
                ziel(Texte.t("Konten"), "person.2", k.einst.konto) { KontenView(f: f) }
                ziel(Texte.t("Sprechtaste"), "mic") { TastenView(f: f) }
                ziel(Texte.t("Ton und Mikrofon"), "speaker.wave.2") { TonView(f: f) }
                ziel(Texte.t("Einstellungen"), "gearshape") { EinstellungenView(f: f) }
                ziel("Language", "globe", Texte.namen[Texte.sprachen.firstIndex(of: Texte.sprache)!]) { SpracheView(f: f) }
            }
            Section {
                ziel(Texte.t("Ereignisse"), "list.bullet.rectangle") { EreignisseView(f: f) }
                Button { Task { await Update.vonHand(k) } } label: {
                    Label { Text(Texte.t("Nach neuer Version suchen")).foregroundStyle(f.text) } icon: { Image(systemName: "arrow.down.circle") }
                }
                ziel(Texte.t("Über diese App"), "info.circle", Einst.version) { UeberView(f: f) }
            }
        }
    }

    private func ziel<V: View>(_ t: String, _ bild: String, _ wert: String = "", @ViewBuilder _ v: @escaping () -> V) -> some View {
        NavigationLink(destination: v) {
            LabeledContent { Text(wert).foregroundStyle(f.gedimmt).lineLimit(1) } label: { Label(t, systemImage: bild) }
        }
    }
}

struct StatusView: View {
    @EnvironmentObject var k: Kern
    let f: Farben
    let zu: () -> Void

    var body: some View {
        let text = [Texte.t("hören und sprechen"), Texte.t("nur hören, Sprechtaste gesperrt"), Texte.t("weder hören noch sprechen")]
        Liste(titel: Texte.t("Status"), f: f) {
            ForEach(0..<3, id: \.self) { i in
                Wahl(text: ["QRV", "QRL", "QRT"][i], unter: text[i], punkt: Farben.status(i), an: k.status == i, f: f) {
                    k.setzeStatus(i)
                    zu()
                }
            }
        }
    }
}

// MARK: - Raeume und Server
struct RaeumeView: View {
    @EnvironmentObject var k: Kern
    let f: Farben
    let zu: () -> Void

    var body: some View {
        let z = k.hier
        Liste(titel: Texte.t("Raum wechseln"), f: f) {
            Section(z.server) {
                ForEach(k.raeume, id: \.self) { r in
                    Wahl(text: r, an: r == z.raum, f: f) { verbinde(k, Ziel(z.server, z.port, r), zu) }
                }
                if k.raeume.isEmpty { Text(Texte.t("Die Räume dieses Servers erscheinen hier nach dem ersten Verbinden.")).foregroundStyle(f.gedimmt) }
            }
            Section(Texte.t("Andere")) {
                NavigationLink(Texte.t("Serverliste")) { ServerView(f: f, zu: zu) }
                NavigationLink(Texte.t("Zuletzt benutzt")) {
                    Liste(titel: Texte.t("Zuletzt benutzt"), f: f) {
                        ForEach(k.einst.zeilen("zuletzt").compactMap { Ziel($0) }, id: \.self) { p in
                            Wahl(text: p.raum, unter: p.wo, an: k.verbunden && p == k.ziel, f: f) { verbinde(k, p, zu) }
                        }
                    }
                }
                NavigationLink(Texte.t("Von Hand eingeben")) { VonHandView(f: f, start: z, knopf: Texte.t("Verbinden")) { verbinde(k, $0, zu) } }
            }
        }
    }
}

private func verbinde(_ k: Kern, _ z: Ziel, _ zu: () -> Void) {
    if !k.einst.zugangKomplett {
        return k.melde(Texte.t("Zugangsdaten fehlen"), Texte.t("Zum Verbinden brauche ich Rufzeichen, E-Mail und Passwort. Noch kein Passwort? Dann alles andere ausfüllen und „Passwort anfordern“ wählen."))
    }
    k.verbindeMitHinweis(z)
    zu()
}

struct VonHandView: View {
    @EnvironmentObject var k: Kern
    let f: Farben
    let start: Ziel
    let knopf: String
    let fertig: (Ziel) -> Void
    @State private var server = ""
    @State private var port = ""
    @State private var raum = ""

    var body: some View {
        Liste(titel: Texte.t("Von Hand eingeben"), f: f) {
            Eingabe(titel: Texte.t("Server"), text: $server, f: f).keyboardType(.URL).textInputAutocapitalization(.never)
            Eingabe(titel: "Port", text: $port, f: f).keyboardType(.numberPad)
            Eingabe(titel: Texte.t("Raum"), text: $raum, f: f)
            Button(knopf) {
                let h = server.trimmingCharacters(in: .whitespaces), r = raum.trimmingCharacters(in: .whitespaces)
                if let p = Int(port), (1...65535).contains(p), !h.isEmpty, !r.isEmpty { fertig(Ziel(h, p, r)) } else {
                    k.melde(Texte.t("Server"), Texte.t("Diese Adresse ist nicht gültig. Beispiel: frn.example.org:10024"))
                }
            }
        }
        .onAppear {
            if !server.isEmpty { return }
            server = start.server
            port = String(start.port)
            raum = start.raum
        }
    }
}

struct Eingabe: View {
    let titel: String
    @Binding var text: String
    let f: Farben

    var body: some View {
        LabeledContent {
            TextField("–", text: $text).multilineTextAlignment(.trailing).autocorrectionDisabled().foregroundStyle(f.text)
        } label: { Text(titel).foregroundStyle(f.gedimmt) }
    }
}

struct ServerView: View {
    @EnvironmentObject var k: Kern
    let f: Farben
    let zu: () -> Void
    @State private var server: [Sysman.Server]?
    @State private var fehler = ""
    @State private var suche = ""

    var body: some View {
        Liste(titel: Texte.t("Serverliste"), f: f) {
            if !fehler.isEmpty { Text(fehler).foregroundStyle(f.gedimmt) }
            if server == nil && fehler.isEmpty { HStack { ProgressView(); Text(Texte.t("Lade Serverliste …")) } }
            ForEach(server ?? [], id: \.self) { v in
                if passt(v) {
                    NavigationLink { raeume(v) } label: {
                        VStack(alignment: .leading, spacing: 2) {
                            HStack {
                                Text(v.host).fontWeight(v.host.lowercased() == k.hier.server.lowercased() ? .bold : .regular)
                                Spacer()
                                Text("\(v.anzahl)" + Texte.t(" da")).foregroundStyle(f.gedimmt)
                            }
                            let t = treffer(v)
                            Text(t.isEmpty ? "\(v.raeume.count)" + (v.raeume.count == 1 ? Texte.t(" Raum") : Texte.t(" Räume"))
                                + (v.port == 10024 ? "" : Texte.t(" · Port ") + "\(v.port)") : t)
                                .font(.footnote).foregroundStyle(t.isEmpty ? f.gedimmt : f.akzent)
                        }
                    }
                }
            }
        }
        .searchable(text: $suche, prompt: Texte.t("Server, Raum oder Rufzeichen suchen"))
        .refreshable { await lade() }
        .task {
            while !Task.isCancelled {                       // wie im PC-Client alle 60 s neu
                await lade()
                try? await Task.sleep(for: .seconds(60))
            }
        }
    }

    private func treffer(_ v: Sysman.Server) -> String {
        if suche.isEmpty { return "" }
        return v.raeume.flatMap { r in r.leute.filter { $0.localizedCaseInsensitiveContains(suche) }.map { $0 + Texte.t(" in ") + r.name } }
            .joined(separator: " · ")
    }

    private func passt(_ v: Sysman.Server) -> Bool {
        suche.isEmpty || v.host.localizedCaseInsensitiveContains(suche) || !treffer(v).isEmpty
            || v.raeume.contains { $0.name.localizedCaseInsensitiveContains(suche) }
    }

    private func raeume(_ v: Sysman.Server) -> some View {
        Liste(titel: v.host, f: f) {
            ForEach(v.raeume, id: \.self) { r in
                let z = Ziel(v.host, v.port, r.name)
                Wahl(text: r.name + "  (\(r.anzahl))", unter: r.leute.joined(separator: " · "), an: k.verbunden && z == k.ziel, f: f) { verbinde(k, z, zu) }
            }
        }
    }

    private func lade() async {
        let adr = k.einst.s("sysman")
        let (l, x) = await imHintergrund { () -> ([Sysman.Server]?, String) in
            do { return (try Sysman.serverliste(adr, Netzleitung()), "") } catch {
                return (nil, Texte.t("Serverliste nicht abrufbar. Ist das Internet da?\n(") + ((error as? FrnFehler)?.text ?? "\(error)") + ")")
            }
        }
        if let l = l { server = l }
        fehler = x
    }
}

/// Blockierende Netzarbeit ausserhalb des Haupt-Fadens.
func imHintergrund<T>(_ was: @escaping () -> T) async -> T {
    await withCheckedContinuation { c in DispatchQueue.global(qos: .userInitiated).async { c.resume(returning: was()) } }
}

// MARK: - Speicherplaetze
struct SpeicherView: View {
    @EnvironmentObject var k: Kern
    let f: Farben
    let zu: () -> Void

    var body: some View {
        Liste(titel: Texte.t("Speicherplätze"), f: f) {
            ForEach(Einst.plaetze, id: \.self) { n in
                let p = k.einst.platz(n)
                NavigationLink { PlatzView(n: n, f: f, zu: zu) } label: {
                    VStack(alignment: .leading, spacing: 2) {
                        Text("\(n)  " + (p == nil ? Texte.t("leer") : k.einst.platzName(n)))
                        if let p = p { Text(p.wo + " · " + p.raum).font(.footnote).foregroundStyle(f.gedimmt) }
                    }
                }
            }
        }
    }
}

struct PlatzView: View {
    @EnvironmentObject var k: Kern
    let n: Int
    let f: Farben
    let zu: () -> Void
    @State private var name = ""
    @Environment(\.dismiss) private var zurueck

    var body: some View {
        let p = k.einst.platz(n)
        Liste(titel: Texte.t("Speicherplatz ") + "\(n)", f: f) {
            if let p = p { Wahl(text: Texte.t("Verbinden"), unter: p.wo + " · " + p.raum, an: false, f: f) { verbinde(k, p, zu) } }
            Wahl(text: Texte.t("Hier speichern:") + " " + k.hier.raum, unter: k.hier.wo, an: false, f: f) { setze(k.hier) }
            NavigationLink(Texte.t("Server und Raum eintippen")) {
                VonHandView(f: f, start: p ?? k.hier, knopf: Texte.t("Speichern")) { setze($0) }
            }
            if p != nil {
                Eingabe(titel: Texte.t("Beschriftung"), text: $name, f: f)
                    .onChange(of: name) { _, t in
                        k.einst.setze("speichername.\(n)", t == p?.raum ? "" : String(t.prefix(20)))
                        k.neu()
                    }
                Button(Texte.t("Leeren"), role: .destructive) { setze(nil) }
            }
        }
        .onAppear { name = k.einst.platzName(n) }
    }

    private func setze(_ z: Ziel?) {
        k.einst.platzSetzen(n, z)
        k.spiele("quittung")
        k.neu()
        zurueck()
    }
}

// MARK: - Teilnehmer
struct PersonView: View {
    @EnvironmentObject var k: Kern
    let alt: Felder
    let f: Farben
    @State private var text = ""
    @State private var grund = ""
    @State private var frage: Frage?
    @Environment(\.dismiss) private var zurueck

    struct Frage {
        let titel, befehl, was: String
        let mitGrund: Bool
    }

    var body: some View {
        let id = alt["ID"] ?? "", name = alt["ON"] ?? ""
        let da = k.teilnehmer.first { $0["ID"] == id }, t = da ?? alt, s = Kern.status(t)
        Liste(titel: name, f: f) {
            if da == nil { Text(Texte.t("Nicht mehr im Raum.")).foregroundStyle(f.gedimmt) }
            if da != nil && !k.ich(t) {
                Section(Texte.t("Private Nachricht")) {
                    HStack {
                        TextField(Texte.t("Nachricht schreiben …"), text: $text, axis: .vertical)
                        Button(Texte.t("Senden")) { if k.chatSenden(text, an: id, name) { zurueck() } }.disabled(text.isEmpty)
                    }
                }
                if let r = k.frn, r.darfVerwalten {
                    Section(Texte.t("Verwaltung")) {
                        if Kern.stumm(t) { knopf(Texte.t("Stummschaltung aufheben"), "UM", Texte.t("Stummschaltung aufgehoben"), false) }
                        else { knopf(Texte.t("Stummschalten"), "MC", Texte.t("stummgeschaltet"), true) }
                        knopf(Texte.t("Sperren (blockieren)"), "BC", Texte.t("gesperrt"), true)
                        if r.besitzer {
                            if k.listen[Kern.smAdmin]?.contains(where: { $0["ID"] == id }) == true {
                                knopf(Texte.t("Adminrechte entziehen"), "DA", Texte.t("Adminrechte entzogen"), false)
                            } else { knopf(Texte.t("Adminrechte geben"), "AA", Texte.t("zum Admin gemacht"), false) }
                        }
                    }
                }
            }
            Section {
                info(Texte.t("Status"), ["QRV", Texte.t("QRL (hört nur zu)"), "QRT", Texte.t("gesperrt")][max(0, min(3, s))]
                    + (Kern.stumm(t) ? Texte.t(", stummgeschaltet") : Kern.darfNicht(t) ? Texte.t(", darf nur hören") : ""))
                info(Texte.t("Art / Frequenz"), t["BC"])
                info(Texte.t("Ort"), [t["CT"], t["NN"]].compactMap { $0 }.filter { !$0.isEmpty }.joined(separator: ", "))
                info(Texte.t("Beschreibung"), t["DS"])
            }
        }
        .toolbar { ToolbarItem(placement: .confirmationAction) { Button(Texte.t("Fertig")) { zurueck() }.accessibilityIdentifier("fertig") } }
        .alert(frage?.titel ?? "", isPresented: Binding(get: { frage != nil }, set: { if !$0 { frage = nil } })) {
            if frage?.mitGrund == true { TextField(Texte.t("Grund (darf leer sein)"), text: $grund) }
            if let x = frage { Button(Texte.t("Ja"), role: .destructive) { k.verwalte(x.befehl, id, name, x.was, x.mitGrund ? grund : "") } }
            Button(Texte.t("Abbrechen"), role: .cancel) {}
        } message: { Text(name + Texte.t("\n\nWirklich?")) }
    }

    private func knopf(_ titel: String, _ befehl: String, _ was: String, _ mitGrund: Bool) -> some View {
        Button(titel) {
            grund = ""
            frage = Frage(titel: titel, befehl: befehl, was: was, mitGrund: mitGrund)
        }
    }

    @ViewBuilder private func info(_ titel: String, _ text: String?) -> some View {
        if let t = text, !t.isEmpty {
            LabeledContent { Text(t).foregroundStyle(f.text) } label: { Text(titel).foregroundStyle(f.gedimmt) }
        }
    }
}

// MARK: - Verwaltung
struct VerwaltungView: View {
    @EnvironmentObject var k: Kern
    let f: Farben
    @State private var info = ""

    var body: some View {
        Liste(titel: Texte.t("Verwaltung"), f: f) {
            if k.frn?.besitzer == true {
                Section { NavigationLink(Texte.t("Zugriffsliste")) { ZugriffView(f: f) } }
                Section(Texte.t("Info-Nachricht")) {
                    TextField(Texte.t("Begrüßung im Raum"), text: $info, axis: .vertical)
                    Button(Texte.t("Speichern")) { k.infoSetzen(String(info.prefix(Einst.laenge("info")))) }
                }
            }
            liste(Texte.t("Stummliste"), Kern.smStumm, "UM", Texte.t("Stummschaltung aufheben"), Texte.t("Stummschaltung aufgehoben"))
            liste(Texte.t("Sperrliste"), Kern.smSperre, "UC", Texte.t("Sperre aufheben"), Texte.t("entsperrt"))
            liste(Texte.t("Adminliste"), Kern.smAdmin, "DA", Texte.t("Adminrechte entziehen"), Texte.t("Adminrechte entzogen"))
            Text(Texte.t("Stummschalten und Sperren: in der Teilnehmerliste jemanden auswählen.")).font(.footnote).foregroundStyle(f.gedimmt)
        }
        .onAppear { info = k.raumInfo }
    }

    @ViewBuilder private func liste(_ titel: String, _ kenn: Int, _ befehl: String, _ knopf: String, _ was: String) -> some View {
        if let d = k.listen[kenn] {
            Section("\(titel) (\(d.count))") {
                ForEach(Array(d.enumerated()), id: \.offset) { _, t in
                    if let id = t["ID"], !id.isEmpty {
                        let name = t["ON"] ?? id
                        Menu { Button(knopf) { k.verwalte(befehl, id, name, was) } } label: {
                            HStack { Text(name).foregroundStyle(f.text); Spacer(); Image(systemName: "ellipsis.circle") }
                        }
                    }
                }
            }
        }
    }
}

/// Zugriffsliste des Raums (nur Besitzer): wer hinein und wer sprechen darf.
struct ZugriffView: View {
    @EnvironmentObject var k: Kern
    let f: Farben
    @State private var mail = ""

    var body: some View {
        let nurListe = Texte.t("Nur Aufgeführte dürfen in den Raum"), nurErlaubte = Texte.t("Nur Erlaubte dürfen sprechen")
        let d = k.listen[Kern.smZugriff] ?? []
        Liste(titel: Texte.t("Zugriffsliste"), f: f) {
            Section {
                Toggle(nurListe, isOn: Binding(get: { k.nurListe }, set: { k.zugriffSchalter("ENA", $0, nurListe) }))
                Toggle(nurErlaubte, isOn: Binding(get: { k.nurErlaubte }, set: { k.zugriffSchalter("TXR", $0, nurErlaubte) }))
            }
            Section(Texte.t("Hinzufügen")) {
                TextField(Texte.t("E-Mail des Teilnehmers"), text: $mail).keyboardType(.emailAddress).textInputAutocapitalization(.never).autocorrectionDisabled()
                Button(Texte.t("Hinzufügen")) {
                    let m = Einst.pruefe("email", mail)
                    if !m.contains("@") { return k.melde(Texte.t("Zugriffsliste"), Texte.t("Das ist keine E-Mail-Adresse.")) }
                    k.zugriff("AT", m, Texte.t("zur Zugriffsliste hinzugefügt"))
                    mail = ""
                }
            }
            Section(Texte.t("Aufgeführt (") + "\(d.count))") {
                ForEach(d.compactMap(eintrag), id: \.mail) { e in
                    Toggle(isOn: Binding(get: { e.darf }, set: { an in
                        k.zugriff(an ? "ETX" : "RTX", e.mail, an ? Texte.t("darf jetzt sprechen") : Texte.t("darf nicht mehr sprechen"))
                    })) {
                        VStack(alignment: .leading, spacing: 2) {
                            Text(e.mail)
                            Text(e.name + (e.name.isEmpty ? "" : " · ") + (e.darf ? Texte.t("spricht") : Texte.t("hört nur"))).font(.footnote).foregroundStyle(f.gedimmt)
                        }
                    }
                    .swipeActions { Button(Texte.t("Löschen"), role: .destructive) { k.zugriff("DT", e.mail, Texte.t("aus der Zugriffsliste entfernt")) } }
                }
            }
        }
    }

    /// Ohne Adresse haengt der Server beim Befehl, solche Zeilen bleiben weg.
    private func eintrag(_ t: Felder) -> (mail: String, name: String, darf: Bool)? {
        guard let m = [t["ID"], t["EA"]].compactMap({ $0 }).first(where: { !$0.isEmpty }) else { return nil }
        return (m, t["ON"] ?? "", t["AI"] == "0")
    }
}

// MARK: - Zugangsdaten und Konten
struct ZugangView: View {
    @EnvironmentObject var k: Kern
    let f: Farben
    @State private var fragen = false
    @State private var laeuft = false

    var body: some View {
        Liste(titel: Texte.t("Zugangsdaten"), f: f) {
            if !k.getrennt {
                Section {
                    Text(Texte.t("Die Zugangsdaten lassen sich nur ändern, wenn du nicht verbunden bist. Erst trennen."))
                    Button(Texte.t("Trennen")) { k.trenne() }
                }
            } else if !k.einst.zugangKomplett {
                Text(Texte.t("Trage zuerst deine FRN-Zugangsdaten ein.\n\nNoch kein Passwort? Dann alles andere ausfüllen und unten „Passwort anfordern“ wählen. Es kommt per E-Mail."))
                    .font(.subheadline).foregroundStyle(f.gedimmt)
            }
            Section {
                feld(Texte.t("Rufzeichen"), "rufzeichen").textInputAutocapitalization(.characters)
                feld(Texte.t("Vorname"), "name").textContentType(.givenName)
                feld(Texte.t("E-Mail"), "email").keyboardType(.emailAddress).textInputAutocapitalization(.never)
                feld(Texte.t("Passwort"), "passwort").textInputAutocapitalization(.characters)
            }
            .disabled(!k.getrennt)
            Section {
                feld(Texte.t("Stadt"), "stadt")
                feld(Texte.t("Stadtteil / Locator"), "stadtteil")
                feld(Texte.t("Land"), "land")
                feld(Texte.t("Beschreibung"), "beschreibung")
            } footer: { Text(Texte.t("Andere sehen: ") + k.einst.beschreibung).foregroundStyle(f.gedimmt) }
            .disabled(!k.getrennt)
            Section(Texte.t("Systemmanager")) {
                ForEach(Sysman.eingebaut, id: \.1) { name, adr in
                    Wahl(text: Texte.t(name), unter: adr, an: k.einst.s("sysman") == adr, f: f) {
                        k.einst.setze("sysman", adr)
                        k.neu()
                    }
                }
                feld(Texte.t("Eigene Adresse"), "sysman").keyboardType(.URL).textInputAutocapitalization(.never)
                Button(Texte.t("Passwort anfordern")) {
                    let fehlt = Sysman.fehlt(k.einst)
                    if fehlt.isEmpty { fragen = true } else { k.melde(Texte.t("Passwort anfordern"), Texte.t("Bitte erst ausfüllen:\n") + fehlt) }
                }
                .disabled(laeuft)
            }
            .disabled(!k.getrennt)
        }
        .scrollDismissesKeyboard(.interactively)
        .alert(Texte.t("Passwort anfordern"), isPresented: $fragen) {
            Button(Texte.t("Anfordern")) { anfordern() }
            Button(Texte.t("Abbrechen"), role: .cancel) {}
        } message: {
            Text(Texte.t("Deine Angaben gehen an ") + "\(k.einst.s("sysman")):\n\n\(k.einst.rufName)\n\(k.einst.s("email"))\n\(k.einst.s("land")), \(k.einst.stadtTeil)"
                + Texte.t("\n\nDas Passwort kommt dann per E-Mail."))
        }
    }

    private func feld(_ titel: String, _ schluessel: String) -> some View {
        Eingabe(titel: titel, text: Binding(get: { k.einst.s(schluessel) }, set: {
            k.einst.setze(schluessel, Einst.pruefe(schluessel, $0))
            k.neu()
        }), f: f).accessibilityIdentifier(schluessel)
    }

    private func anfordern() {
        laeuft = true
        Task { @MainActor in
            let e = k.einst
            let t = await imHintergrund { () -> String in
                do { return try Sysman.passwortAnfordern(e, Netzleitung()) } catch {
                    return Texte.t("Der Systemmanager ist nicht erreichbar: ") + ((error as? FrnFehler)?.text ?? "\(error)")
                }
            }
            laeuft = false
            k.melde(Texte.t("Passwort anfordern"), t)
        }
    }
}

struct KontenView: View {
    @EnvironmentObject var k: Kern
    let f: Farben
    @State private var name = ""
    @State private var frage: Art?

    enum Art { case neu, um, weg }

    var body: some View {
        let e = k.einst
        Liste(titel: Texte.t("Konten"), f: f) {
            Section {
                ForEach(e.konten, id: \.self) { n in
                    Wahl(text: n, unter: n == e.konto ? e.s("rufzeichen") : e.s("konto.\(n).rufzeichen"), an: n == e.konto, f: f) { k.kontoWechseln(n) }
                }
            } footer: { Text(Texte.t("Jedes Konto hat eigene Zugangsdaten und einen eigenen Systemmanager.")).foregroundStyle(f.gedimmt) }
            Section {
                Button(Texte.t("Neues Konto")) { name = ""; frage = .neu }
                Button(Texte.t("Konto umbenennen")) { name = e.konto; frage = .um }
                if e.konten.count > 1 { Button(Texte.t("Konto löschen"), role: .destructive) { frage = .weg } }
            } footer: { if !k.getrennt { Text(Texte.t("Die Zugangsdaten lassen sich nur ändern, wenn du nicht verbunden bist. Erst trennen.")) } }
            .disabled(!k.getrennt)
        }
        .alert(frage == .neu ? Texte.t("Neues Konto") : frage == .um ? Texte.t("Konto umbenennen") : Texte.t("Konto löschen"),
               isPresented: Binding(get: { frage != nil }, set: { if !$0 { frage = nil } })) {
            if frage == .weg {
                Button(Texte.t("Löschen"), role: .destructive) { e.kontoLoeschen(); k.neu() }
            } else {
                let neu = frage == .neu
                TextField(Texte.t("Name für das Konto"), text: $name)
                Button("OK") {
                    let n = String(name.trimmingCharacters(in: .whitespacesAndNewlines).prefix(Einst.laenge("konto")))
                    if n.isEmpty || n == e.konto && !neu { return }
                    if !(neu ? e.kontoNeu(n) : e.kontoUmbenennen(n)) { k.melde(Texte.t("Konten"), Texte.t("Diesen Namen gibt es schon.")) }
                    k.neu()
                }
            }
            Button(Texte.t("Abbrechen"), role: .cancel) {}
        } message: { if frage == .weg { Text(e.konto + Texte.t("\n\nWirklich?")) } }
    }
}

// MARK: - Einstellungen
/// Schalter fuer eine Ja/Nein-Einstellung.
private struct Schalter: View {
    @EnvironmentObject var k: Kern
    let titel: String
    let feld: String
    var danach: () -> Void = {}

    var body: some View {
        Toggle(titel, isOn: Binding(get: { k.einst.an(feld) }, set: {
            k.einst.setze(feld, $0)
            danach()
            k.neu()
        }))
    }
}

struct TastenView: View {
    @EnvironmentObject var k: Kern
    let f: Farben

    var body: some View {
        Liste(titel: Texte.t("Sprechtaste"), f: f) {
            Section {
                ForEach([false, true], id: \.self) { rast in
                    Wahl(text: rast ? Texte.t("einrasten") : Texte.t("halten"),
                         unter: rast ? Texte.t("drücken = an, noch mal = aus") : Texte.t("senden, solange gedrückt"), an: k.einrasten == rast, f: f) {
                        k.sendenAus()
                        k.einst.setze("einrasten", rast)
                        k.neu()
                    }
                }
            }
            Section {
                Schalter(titel: Texte.t("Sperrbildschirm und Kopfhörer"), feld: "fernbedienung")
            } footer: {
                Text(Texte.t("Auf dem Sperrbildschirm und am Kopfhörer startet die Wiedergabetaste das Senden, noch einmal beendet es. Vor und Zurück wechseln den Raum."))
                    .foregroundStyle(f.gedimmt)
            }
            Section(Texte.t("Aktionstaste")) {
                Text(Texte.t("Die Taste links oben am iPhone kann auch senden: iPhone-Einstellungen > Aktionstaste > Kurzbefehl > „Sprechen ein/aus“ vom FRN-Client wählen. Taste halten, bis sie vibriert: einmal startet, noch einmal beendet."))
                    .font(.subheadline).foregroundStyle(f.gedimmt)
            }
        }
    }
}

struct TonView: View {
    @EnvironmentObject var k: Kern
    let f: Farben

    var body: some View {
        let e = k.einst
        Liste(titel: Texte.t("Ton und Mikrofon"), f: f) {
            Section {
                Stepper(Texte.t("Mikrofon-Verstärkung") + "  × \(e.zahl("mikro", 2))", value: zahl("mikro", 2), in: 1...10)
                NavigationLink(Texte.t("Mikrofon testen")) { MikroView(f: f) }
                Schalter(titel: Texte.t("Bluetooth-Mikrofon benutzen"), feld: "bt_mikro") { k.ton.sitzungNeu() }
            }
            Section {
                Stepper(Texte.t("Empfang lauter") + "  × \(e.zahl("empfang", 1))", value: Binding(get: { e.zahl("empfang", 1) }, set: {
                    e.setze("empfang", String($0))
                    k.ton.verstaerkung = Double($0)
                    k.neu()
                }), in: 1...5)
            }
            Section {
                Schalter(titel: Texte.t("Signaltöne"), feld: "toene")
                Stepper(Texte.t("Lautstärke der Töne") + "  \(e.zahl("ton_laut", 100)) %", value: Binding(get: { e.zahl("ton_laut", 100) }, set: {
                    e.setze("ton_laut", String($0))
                    k.spiele("quittung", probe: true)
                    k.neu()
                }), in: 20...100, step: 20)
                NavigationLink(Texte.t("Einzelne Töne")) {
                    Liste(titel: Texte.t("Einzelne Töne"), f: f) {
                        ForEach(Signale.art.indices, id: \.self) { i in
                            Toggle(Signale.name(i), isOn: Binding(get: { e.s("ton.\(Signale.art[i])") != "0" }, set: {
                                e.setze("ton.\(Signale.art[i])", $0)
                                if $0 { k.spiele(Signale.art[i], probe: true) }
                                k.neu()
                            }))
                        }
                    }
                }
            }
            Section {
                Schalter(titel: Texte.t("Stundenansage"), feld: "stundenansage")
                Button(Texte.t("Ansage anhören")) { k.ton.ansage(Calendar.current.component(.hour, from: Date()), probe: true) }
            }
        }
    }

    private func zahl(_ s: String, _ sonst: Int) -> Binding<Int> {
        Binding(get: { k.einst.zahl(s, sonst) }, set: {
            k.einst.setze(s, String($0))
            k.neu()
        })
    }
}

/// Mikrofon testen: Pegel ansehen und Verstaerkung einstellen, ohne zu senden.
struct MikroView: View {
    @EnvironmentObject var k: Kern
    let f: Farben

    var body: some View {
        TimelineView(.periodic(from: .now, by: 0.1)) { _ in
            let db = k.ton.pegelTx
            VStack(spacing: 28) {
                Text(Texte.t("Sprich ganz normal ins Mikrofon. Es wird nichts gesendet.")).multilineTextAlignment(.center)
                PegelBalken(db: db, grund: f.feld).frame(height: 22)
                Text(!k.ton.mikrofonErlaubt ? Texte.t("Mikrofon ist nicht erlaubt") : db <= -59 ? "…" : db >= -3 ? Texte.t("Zu laut") : db >= -30 ? Texte.t("Gut") : Texte.t("Leise"))
                    .foregroundStyle(f.gedimmt)
                Stepper(Texte.t("Verstärkung") + "  × \(k.einst.zahl("mikro", 2))", value: Binding(get: { k.einst.zahl("mikro", 2) }, set: {
                    k.einst.setze("mikro", String($0))
                    k.neu()
                }), in: 1...10)
                Spacer()
            }
            .padding(24)
        }
        .farbig(f)
        .navigationTitle(Texte.t("Mikrofon testen"))
        .fertigKnopf()
        .onAppear { k.ton.testAn() }
        .onDisappear { k.ton.testAus() }
    }
}

struct EinstellungenView: View {
    @EnvironmentObject var k: Kern
    let f: Farben

    var body: some View {
        Liste(titel: Texte.t("Einstellungen"), f: f) {
            Section {
                Schalter(titel: Texte.t("Beim Start verbinden"), feld: "auto_verbinden")
                Schalter(titel: Texte.t("Nach Abbruch neu verbinden"), feld: "neu_verbinden")
                Schalter(titel: Texte.t("Bildschirm immer an"), feld: "immer_an") { Funk.wachHalten() }
            }
            Section(Texte.t("Farbmodus")) {
                ForEach(Farben.namen, id: \.self) { n in
                    Wahl(text: Texte.t(n), punkt: Farben(n).akzent, an: k.einst.s("farbmodus") == n, f: f) {
                        k.einst.setze("farbmodus", n)
                        k.neu()
                    }
                }
            }
        }
    }
}

struct SpracheView: View {
    @EnvironmentObject var k: Kern
    let f: Farben

    var body: some View {
        Liste(titel: "Language", f: f) {
            ForEach(Texte.sprachen.indices, id: \.self) { i in
                Wahl(text: Texte.namen[i], an: Texte.sprache == Texte.sprachen[i], f: f) {
                    k.einst.setze("sprache", Texte.sprachen[i])
                    Funk.spracheLaden(k.einst)
                    k.spracheNeu()
                }
            }
        }
    }
}

// MARK: - Ereignisse, Ueber
struct EreignisseView: View {
    @EnvironmentObject var k: Kern
    let f: Farben

    var body: some View {
        Liste(titel: Texte.t("Ereignisse"), f: f) {
            if k.ereignisse.isEmpty { Text(Texte.t("Noch nichts passiert.")).foregroundStyle(f.gedimmt) }
            ForEach(Array(k.ereignisse.enumerated()), id: \.offset) { _, e in
                VStack(alignment: .leading, spacing: 2) {
                    Text(e.zeit).font(.caption.monospacedDigit()).foregroundStyle(f.gedimmt)
                    Text(e.text).font(.subheadline).textSelection(.enabled)
                }
            }
        }
    }
}

struct UeberView: View {
    let f: Farben

    var body: some View {
        Liste(titel: Texte.t("Über diese App"), f: f) {
            Text(Texte.t("FRN-Client für iPhone, Version ") + Einst.version)
            Text(Texte.t("Marizio, DL9LA. Freie Software unter der GPL Version 3 oder neuer. Quelltext: github.com/MarizioDL9LA/FRN-Client. Privates Projekt ohne Support und ohne Gewähr."))
            NavigationLink(Texte.t("Lizenzen lesen")) { TextView(titel: Texte.t("Lizenzen"), datei: "LIZENZEN", f: f) }
            NavigationLink(Texte.t("GPL Version 3 lesen")) { TextView(titel: Texte.t("GPL Version 3"), datei: "GPL-3", f: f) }
        }
    }
}

private struct TextView: View {
    let titel, datei: String
    let f: Farben

    var body: some View {
        ScrollView { Text(Funk.datei(datei)).font(.footnote).textSelection(.enabled).frame(maxWidth: .infinity, alignment: .leading).padding(16) }
            .farbig(f)
            .navigationTitle(titel)
            .fertigKnopf()
    }
}
