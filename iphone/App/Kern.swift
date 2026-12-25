import Combine
import Foundation

struct Nachricht: Identifiable {
    enum Art { case normal, privat, hinweis }
    let id = UUID()
    let zeit = Kern.uhr("HH:mm")
    let von, text: String
    let art: Art
    var eigen = false
}

struct Hinweis: Identifiable {
    let id = UUID()
    let titel, text: String
}

/// Das Herz der App: Verbindung, Ton, Teilnehmer, Chat. Unabhaengig von der Oberflaeche, damit Funken auch bei
/// gesperrtem Bildschirm weitergeht. Alle Felder gehoeren dem Haupt-Faden; Netzarbeit laeuft in "arbeit".
final class Kern: ObservableObject {
    enum Zustand { case aus, verbindet, an, wartet }

    /// Raum ohne Passwort auf dem Startserver, wenn der die Anmeldung ablehnt.
    static var zelleServer = Einst.startserver
    static let zelle = "Zelle"
    static let wechselPause = 3.0                           // Mindestpause zwischen Abmelden und neuem Anmelden
    static let smSperre = 8, smStumm = 9, smAdmin = 6, smZugriff = 7

    let einst: Einst
    let ton: Ton
    private let neueLeitung: () -> Leitung
    private let arbeit = DispatchQueue(label: "FRN-Arbeit", qos: .userInitiated)

    private(set) var zustand = Zustand.aus
    private(set) var meldung = ""
    private(set) var ziel: Ziel?                            // womit wir verbunden sind oder sein wollen
    private(set) var frn: Frn?                              // nur gesetzt, solange angemeldet
    private(set) var teilnehmer: [Felder] = []
    private(set) var raeume: [String] = []
    private(set) var chat: [Nachricht] = []
    private(set) var ereignisse: [(zeit: String, text: String)] = []
    private(set) var listen: [Int: [Felder]] = [:]
    private(set) var ungelesen = 0
    var chatOffen = false { didSet { if chatOffen { ungelesen = 0; neu() } } }
    private(set) var sprecher: String?
    private(set) var sprecherOrt = "", sprecherId = "", zuletzt = "", raumInfo = ""
    private(set) var fragt = false, sendet = false          // Sprechtaste gedrueckt / Server hat freigegeben
    private(set) var gewaehlt: Ziel?                        // am Sperrbildschirm angepeilt, noch nicht verbunden
    private(set) var nurListe = false, nurErlaubte = false  // Schalter der Zugriffsliste
    private(set) var kurz = ""                              // kurze Meldung in der Anzeige
    @Published var hinweis: Hinweis?
    @Published private(set) var banner: Hinweis?
    /// Wird nach jeder Aenderung gerufen (Sperrbildschirm).
    var geaendert: () -> Void = {}
    /// Der Server hat das Senden freigegeben (kurzes Rucken).
    var freigegeben: () -> Void = {}

    private var letzterTon = 0.0, txStart = 0.0, kurzBis = 0.0
    private var gewarnt = false
    private var angesagt = -1
    private var takt: Timer?

    init(_ einst: Einst, _ ton: Ton, leitung: @escaping () -> Leitung) {
        self.einst = einst
        self.ton = ton
        neueLeitung = leitung
        meldung = Texte.t("Nicht verbunden")
        raeume = einst.gemerkteRaeume(einst.ziel)
        let k = Calendar.current.dateComponents([.hour, .minute], from: Date())
        if k.minute! > 0 { angesagt = k.hour! }
        ton.verstaerkung = Double(einst.zahl("empfang", 1))
        ton.hoerbar = status != 2
        ton.luecken = { [weak self] n in DispatchQueue.main.async { self?.ereignis(Texte.t("Lücken im Empfang (Internet): ") + "\(n)") } }
        let t = Timer(timeInterval: 0.2, repeats: true) { [weak self] _ in self?.tick() }
        RunLoop.main.add(t, forMode: .common)               // laeuft auch, waehrend man eine Liste schiebt
        takt = t
    }

    private static let uhrwerk = DateFormatter()

    static func uhr(_ muster: String) -> String {
        uhrwerk.locale = Locale(identifier: "de_DE")
        uhrwerk.dateFormat = muster
        return uhrwerk.string(from: Date())
    }

    func neu() {
        objectWillChange.send()
        geaendert()
    }

    func ereignis(_ t: String) {
        ereignisse.insert((Kern.uhr("HH:mm:ss"), t), at: 0)
        if ereignisse.count > 300 { ereignisse.removeLast() }
        neu()
    }

    private func chatHinweis(_ t: String) { chatDazu(Nachricht(von: "", text: t, art: .hinweis)) }

    private func chatDazu(_ n: Nachricht) {
        chat.append(n)
        if chat.count > 300 { chat.removeFirst() }
    }

    func melde(_ titel: String, _ text: String) { hinweis = Hinweis(titel: titel, text: text) }

    func meldeKurz(_ t: String) {
        kurz = t
        kurzBis = jetzt() + 4
        neu()
    }

    /// Signalton zu einem Ereignis, wenn er eingeschaltet ist. Waehrend des Sendens nur die dafuer gedachten.
    @discardableResult func signal(_ art: String) -> Bool {
        if status == 2 || !einst.an("toene") || einst.s("ton.\(art)") == "0" { return false }
        if fragt && !["quittung", "sendezeit", "abgelehnt"].contains(art) { return false }
        spiele(art)
        return true
    }

    /// probe: Probehoeren in den Einstellungen, das geht als Einziges auch im Status QRT.
    func spiele(_ art: String, probe: Bool = false) {
        ton.signal(Signale.muster(art), laut: Double(einst.zahl("ton_laut", 100)) / 100, probe: probe)
    }

    func spracheNeu() {
        if zustand == .aus { meldung = Texte.t("Nicht verbunden") } else if zustand == .an { meldung = Texte.t("Verbunden") }
        neu()
    }

    // MARK: Verbinden und Wechseln
    var verbunden: Bool { zustand == .an }
    var getrennt: Bool { zustand == .aus }
    /// Waehrend An- und Abmelden und beim Senden ist Wechseln gesperrt (wie im PC-Client).
    var wechselGesperrt: Bool { fragt || zustand == .verbindet }
    var hier: Ziel { ziel ?? einst.ziel }

    func verbinde(_ z: Ziel) {
        if wechselGesperrt { return }
        gewaehlt = nil
        if verbunden && z == ziel { return neu() }
        einst.setze("server", z.server)
        einst.setze("port", String(z.port))
        einst.setze("raum", z.raum)
        if ziel == nil || !z.gleicherServer(ziel!) { raeume = einst.gemerkteRaeume(z) }
        ziel = z
        zelleGrund = nil
        versuch = 0
        leereRaum()
        zustand = .verbindet
        meldung = frn != nil ? Texte.t("Melde ab, bitte kurz warten …") : Texte.t("Verbinde …")
        ton.dauerbetrieb(true)
        anmelden(z)
        neu()
    }

    func trenne() {
        if zustand == .aus { return }
        auftrag.wert += 1
        ton.sendenAus()
        zustand = .aus
        meldung = Texte.t("Nicht verbunden")
        gewaehlt = nil
        if frn != nil {
            ereignis(Texte.t("Getrennt von ") + "\(hier.server), \(hier.raum)")
            signal("getrennt")
        }
        leereRaum()
        abmeldenSpaeter(frn)
        frn = nil
        arbeit.async { DispatchQueue.main.async { if self.zustand == .aus { self.ton.dauerbetrieb(false) } } }
        neu()
    }

    /// Die App ist wieder vorne: nicht erst die Wartezeit bis zum naechsten Versuch absitzen.
    func wiederVorne() {
        if zustand == .wartet { neuerVersuch() }
    }

    private func leereRaum() {
        teilnehmer = []
        listen = [:]
        sprecher = nil
        zuletzt = ""
        raumInfo = ""
        bekannt = nil
        nurListe = false
        nurErlaubte = false
        ton.leeren()
    }

    private let auftrag = Geteilt(0)                        // zaehlt Wuensche; nur der letzte gilt
    private var versuch = 0
    private var getrenntUm = -wechselPause                  // nur in "arbeit"
    private var kommend: Frn?
    private var frueh: [() -> Void] = []                    // Listen, die vor angemeldet() ankamen

    private func abmeldenSpaeter(_ alt: Frn?) {
        guard let alt = alt else { return }
        arbeit.async {
            alt.trennen()                                   // wartet, bis der Server uns abgemeldet hat
            self.getrenntUm = jetzt()
        }
    }

    private func anmelden(_ z: Ziel) {
        auftrag.wert += 1
        let nr = auftrag.wert
        abmeldenSpaeter(frn)
        frn = nil
        let f = Frn(z, self, neueLeitung())
        kommend = f
        frueh = []
        arbeit.async {
            while nr == self.auftrag.wert && jetzt() < self.getrenntUm + Kern.wechselPause { Thread.sleep(forTimeInterval: 0.05) }
            if nr != self.auftrag.wert { return }
            var fehler: FrnFehler?
            do {
                try f.verbinden(self.einst)
            } catch {
                fehler = error as? FrnFehler ?? FrnFehler(text: error.localizedDescription)
                self.getrenntUm = jetzt()
            }
            DispatchQueue.main.async { [fehler] in
                if nr != self.auftrag.wert {                // inzwischen getrennt oder anderes Ziel
                    if fehler == nil { self.abmeldenSpaeter(f) }
                } else if let x = fehler {
                    if x.art == .anmeldung && z.server.lowercased() == Kern.zelleServer && z.raum != Kern.zelle {
                        self.inDieZelle(x.text)
                    } else {
                        self.fehlgeschlagen(x.text, endgueltig: x.art == .anmeldung || x.art == .gesperrt)
                    }
                } else {
                    self.angemeldet(f)
                }
            }
        }
    }

    private func angemeldet(_ f: Frn) {
        if !f.laeuft { return fehlgeschlagen(Texte.t("Verbindung gleich wieder beendet"), endgueltig: false) }
        frn = f
        versuch = 0
        zustand = .an
        meldung = Texte.t("Verbunden")
        if let grund = zelleGrund {
            melde(Texte.t("Anmeldung abgelehnt"), grund + "\n\n" + Texte.t("Du bist jetzt im Raum „Zelle“, der geht ohne Passwort. Prüfe deine Zugangsdaten und verbinde dich dann neu."))
        } else if f.ziel.raum != Kern.zelle {
            einst.merkeZuletzt(f.ziel)
        }
        zelleGrund = nil
        ereignis(Texte.t("Verbunden mit ") + "\(f.ziel.server), \(f.ziel.raum)")
        chatHinweis(Texte.t("Verbunden, Raum ") + f.ziel.raum)
        signal("verbunden")
        if status != 0 { statusSenden() }
        for r in frueh { r() }
        frueh = []
        neu()
    }

    private var zelleGrund: String?                         // warum wir im Ausweichraum sind, bis es angezeigt ist

    /// Genau ein Versuch. Der eingestellte Raum bleibt gemerkt, das naechste Verbinden geht wieder dorthin.
    private func inDieZelle(_ fehler: String) {
        ereignis(Texte.t("Keine Verbindung: ") + fehler)
        zelleGrund = fehler
        let z = Ziel(hier.server, hier.port, Kern.zelle)
        ziel = z
        meldung = Texte.t("Verbinde …")
        anmelden(z)
        neu()
    }

    private func fehlgeschlagen(_ fehler: String, endgueltig: Bool) {
        ereignis(Texte.t("Keine Verbindung: ") + fehler)
        if endgueltig {
            aufgeben(fehler)
            signal("fehler")
            zelleGrund = nil
            melde(Texte.t("Anmeldung nicht möglich"), fehler)
        } else {
            if versuch == 0 { signal("keine_verbindung") }
            spaeterNeu(fehler)
        }
        neu()
    }

    private func aufgeben(_ grund: String) {
        auftrag.wert += 1
        zustand = .aus
        meldung = grund
        ton.dauerbetrieb(false)
    }

    private func spaeterNeu(_ grund: String) {
        if !einst.an("neu_verbinden") { return aufgeben(grund) }
        let warte = [5, 5, 10, 20, 30, 60][min(versuch, 5)]
        versuch += 1
        zustand = .wartet
        meldung = grund + Texte.t(" – neuer Versuch in ") + "\(warte) s"
        auftrag.wert += 1
        let nr = auftrag.wert
        DispatchQueue.main.asyncAfter(deadline: .now() + .seconds(warte)) { if nr == self.auftrag.wert { self.neuerVersuch() } }
    }

    private func neuerVersuch() {
        guard zustand == .wartet, let z = ziel else { return }
        zustand = .verbindet
        meldung = Texte.t("Verbinde neu …")
        anmelden(z)
        neu()
    }

    // MARK: Teilnehmer
    /// 0 QRV, 1 QRL, 2 QRT, 3 gesperrt (Server zaehlt bei "darf nur hoeren" 5 dazu).
    static func status(_ t: Felder) -> Int {
        let s = Int(t["S"] ?? "") ?? 0
        return (5...7).contains(s) ? s - 5 : s
    }

    static func stumm(_ t: Felder) -> Bool { t["M"] == "1" }
    static func darfNicht(_ t: Felder) -> Bool { stumm(t) || ["3", "5", "6", "7"].contains(t["S"] ?? "") }

    enum Art { case pc, gateway, crosslink, parrot }

    static func art(_ t: Felder) -> Art {
        let b = (t["BC"] ?? "").trimmingCharacters(in: .whitespaces).lowercased()
        if b.hasPrefix("pc only") { return .pc }
        if b.hasPrefix("crosslink") { return .crosslink }
        if b.hasPrefix("parrot") || (t["ON"] ?? "").lowercased().contains("parrot") { return .parrot }
        return .gateway
    }

    func ich(_ t: Felder) -> Bool { frn != nil && !frn!.eigeneId.isEmpty && frn!.eigeneId == t["ID"] }

    func spricht(_ t: Felder) -> Bool {
        sprecher != nil && (sprecherId.isEmpty ? t["ON"] == sprecher : t["ID"] == sprecherId) || sendet && ich(t)
    }

    // MARK: Befehle, die ins Netz gehen
    @discardableResult private func schicke(_ b: @escaping (Frn) throws -> Void) -> Bool {
        guard let f = frn else { return false }
        arbeit.async { try? b(f) }                          // Verbindungsverlust meldet der Empfangs-Faden
        return true
    }

    @discardableResult func chatSenden(_ text: String, an id: String = "", _ name: String = "") -> Bool {
        let t = text.trimmingCharacters(in: .whitespacesAndNewlines)
        if t.isEmpty { return false }
        let ok = schicke { try $0.chat(t, an: id) }
        if !ok { chatHinweis(Texte.t("Nicht verbunden, Nachricht nicht gesendet.")) }
        else if !id.isEmpty { chatDazu(Nachricht(von: Texte.t("an ") + name, text: t, art: .privat, eigen: true)) }
        neu()
        return ok
    }

    func verwalte(_ befehl: String, _ id: String, _ name: String, _ was: String, _ kommentar: String = "") {
        eigeneAktion[id] = jetzt()
        if schicke({ try $0.verwalten(befehl, id, kommentar) }) { ereignis("\(name): \(was)") }
    }

    func zugriff(_ befehl: String, _ mail: String, _ was: String) {
        if schicke({ try $0.zugriff(befehl, mail) }) { ereignis("\(mail): \(was)") }
    }

    func zugriffSchalter(_ befehl: String, _ an: Bool, _ was: String) {
        if !schicke({ try $0.zugriffSchalter(befehl, an) }) { return }
        if befehl == "ENA" { nurListe = an } else { nurErlaubte = an }
        ereignis("\(was): " + (an ? Texte.t("ein") : Texte.t("aus")))
    }

    func infoSetzen(_ text: String) {
        if !schicke({ try $0.infoNachricht(text) }) { return }
        raumInfo = Frn.sauber(text)
        gezeigteInfo = "\(hier)|\(raumInfo)"                // die eigene Nachricht nicht als Hinweis zurueckbekommen
        ereignis(Texte.t("Info-Nachricht gesetzt: ") + (raumInfo.isEmpty ? Texte.t("(leer)") : raumInfo))
    }

    var status: Int { min(2, max(0, einst.zahl("status", 0))) }

    func setzeStatus(_ s: Int) {
        einst.setze("status", String(s))
        if s != 0 { ton.sendenAus() }
        ton.hoerbar = s != 2
        statusSenden()
        neu()
    }

    private func statusSenden() {
        let s = status
        schicke { try $0.status(s) }
    }

    private var gezeigteInfo = ""
    private var bekannt: [String: String]?                  // ID -> Name, fuer "kommt" und "geht"
    private var eigeneAktion: [String: Double] = [:]

    /// Was andere Admins geaendert haben, kommt ins Protokoll; eigenes steht dort schon.
    private func vergleiche(_ kenn: Int, _ alt: [Felder]?, _ neu: [Felder]) {
        let worte = [Kern.smAdmin: (Texte.t("zum Admin gemacht"), Texte.t("Adminrechte entzogen")),
                     Kern.smSperre: (Texte.t("gesperrt"), Texte.t("entsperrt")),
                     Kern.smStumm: (Texte.t("stummgeschaltet"), Texte.t("Stummschaltung aufgehoben"))]
        guard let alt = alt, let (an, aus) = worte[kenn] else { return }
        func melde(_ t: Felder, _ was: String) {
            if jetzt() - (eigeneAktion[t["ID"] ?? ""] ?? -9) > 5 { ereignis("\(t["ON"] ?? ""): \(was)") }
        }
        for t in neu where !alt.contains(where: { $0["ID"] == t["ID"] }) {
            melde(t, an + ((t["AI"] ?? "").isEmpty ? "" : " (\(t["AI"]!))"))
        }
        for t in alt where !neu.contains(where: { $0["ID"] == t["ID"] }) { melde(t, aus) }
    }

    // MARK: Sprechtaste
    private var gedrueckt = false
    var einrasten: Bool { einst.an("einrasten") }

    /// Sprechtaste auf dem Bildschirm.
    func ptt(_ runter: Bool) {
        if runter == gedrueckt { return }
        gedrueckt = runter
        if einrasten {
            if runter { umschalten() }
        } else if runter {
            sendenEin()
        } else {
            ton.sendenAus()
        }
    }

    /// Antippen statt halten: Sperrbildschirm, Kopfhoerer, Aktionstaste.
    func umschalten() {
        if fragt { ton.sendenAus() } else { sendenEin() }
    }

    func sendenAus() {
        gedrueckt = false
        ton.sendenAus()
    }

    private func sendenEin() {
        let nein = !verbunden ? Texte.t("Zum Sprechen erst verbinden") : status != 0 ? Texte.t("Senden geht nur im Status QRV")
            : !ton.mikrofonErlaubt ? Texte.t("Mikrofon ist nicht erlaubt") : ""
        if !nein.isEmpty {
            meldeKurz(nein)
            signal("abgelehnt")
            return
        }
        if fragt { return }                                 // voriger Durchgang endet gerade noch
        fragt = true
        gewarnt = false
        sprecher = nil
        ton.sendenEin(frn!, verstaerkung: Double(einst.zahl("mikro", 2)), quittung: { self.signal("quittung") }, begonnen: {
            if !self.fragt { return }
            self.sendet = true
            self.txStart = jetzt()
            self.freigegeben()
            self.neu()
        }, fertig: { fehler, zuLaut in
            self.fragt = false
            self.sendet = false
            if zuLaut > 400 { self.ereignis(Texte.t("Mikrofon war beim Senden zu laut. Verstärkung etwas zurücknehmen.")) }
            if let f = fehler {
                self.meldeKurz(f)
                self.chatHinweis(f)
                self.ereignis(f)
                self.signal("abgelehnt")
            }
            self.neu()
        })
        neu()
    }

    var restSekunden: Int { max(0, Ton.sendezeitMax - Int(jetzt() - txStart)) }

    // MARK: Raumwechsel am Sperrbildschirm
    private var drehung = 0

    /// Eine Runde: erst die belegten Speicherplaetze, dann die uebrigen Raeume des Servers. Verbunden wird nach 1,5 s Ruhe.
    func drehe(_ richtung: Int) {
        if wechselGesperrt || getrennt { return }
        var runde: [Ziel] = []
        for z in Einst.plaetze.compactMap(einst.platz) + raeume.map({ Ziel(hier.server, hier.port, $0) }) where !runde.contains(z) { runde.append(z) }
        if runde.isEmpty { return }
        let i = runde.firstIndex(of: gewaehlt ?? hier)
        gewaehlt = i == nil ? runde[0] : runde[(i! + richtung + runde.count) % runde.count]
        drehung += 1
        let nr = drehung
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) {
            guard nr == self.drehung, let z = self.gewaehlt else { return }
            self.gewaehlt = nil
            self.verbinde(z)
            self.neu()
        }
        neu()
    }

    // MARK: Konten
    /// Anderes Konto nehmen; wer verbunden ist, wird damit neu angemeldet (mit der ueblichen Pause).
    func kontoWechseln(_ n: String) {
        if n == einst.konto { return }
        if wechselGesperrt { return meldeKurz(fragt ? Texte.t("Beim Senden gesperrt") : Texte.t("Bitte kurz warten, der Wechsel läuft")) }
        let wieder = !getrennt
        trenne()
        einst.kontoWechseln(n)
        ereignis(Texte.t("Konto gewechselt: ") + "\(n) (\(einst.s("rufzeichen")))")
        if wieder && einst.zugangKomplett { verbinde(einst.ziel) }
    }

    // MARK: Takt
    private func tick() {
        let t = jetzt()
        if let s = sprecher, t - letzterTon > 1.2 {
            zuletzt = Kern.uhr("HH:mm") + "  " + s
            sprecher = nil
            signal("roger")
            neu()
        }
        if !kurz.isEmpty && t > kurzBis {
            kurz = ""
            neu()
        }
        if sendet && !gewarnt && restSekunden <= 10 {
            gewarnt = true
            signal("sendezeit")
        }
        let k = Calendar.current.dateComponents([.hour, .minute], from: Date())
        if k.hour! != angesagt && k.minute! <= 3 && !fragt {
            angesagt = k.hour!
            if einst.an("stundenansage") && status != 2 && verbunden { ton.ansage(k.hour!) }
        }
    }
}

// MARK: Meldungen aus dem Netz
extension Kern: FrnHoerer {
    /// Im Haupt-Faden ausfuehren, aber nur wenn die Verbindung noch die aktuelle ist.
    private func wenn(_ f: Frn, _ r: @escaping () -> Void) {
        DispatchQueue.main.async {
            if f === self.frn { r() } else if f === self.kommend && self.zustand == .verbindet { self.frueh.append(r) }
        }
    }

    func teilnehmer(_ f: Frn, _ l: [Felder]) {
        wenn(f) {
            let da = Dictionary(l.map { ($0["ID"] ?? "", $0["ON"] ?? "") }, uniquingKeysWith: { a, _ in a })
            if let alt = self.bekannt {
                for (id, name) in da where alt[id] == nil { self.ereignis(Texte.t("Kommt: ") + name) }
                for (id, name) in alt where da[id] == nil { self.ereignis(Texte.t("Geht: ") + name) }
            } else if l.count <= 1 {
                self.signal("leerer_raum")
            }
            self.bekannt = da
            self.teilnehmer = l
            self.neu()
        }
    }

    func raeume(_ f: Frn, _ l: [String]) {
        wenn(f) {
            self.raeume = l
            self.einst.merkeRaeume(f.ziel, l)
            self.neu()
        }
    }

    func chat(_ f: Frn, _ vonId: String, _ text: String, _ privat: Bool) {
        wenn(f) {
            let name = self.teilnehmer.first { $0["ID"] == vonId }?["ON"] ?? vonId, eigen = vonId == f.eigeneId
            self.chatDazu(Nachricht(von: name, text: text, art: privat ? .privat : .normal, eigen: eigen))
            if !eigen {
                if !self.chatOffen { self.ungelesen += 1 }
                self.signal("chat")
            }
            self.neu()
        }
    }

    func ton(_ f: Frn, _ nr: Int, _ gsm: [UInt8]) {
        ton.empfange(gsm)                                   // gleich hier, unabhaengig von der Oberflaeche
        wenn(f) {
            self.letzterTon = jetzt()
            if self.sprecher != nil { return }
            let t = nr >= 1 && nr <= self.teilnehmer.count ? self.teilnehmer[nr - 1] : [:]
            self.sprecher = t["ON"] ?? Texte.t("Teilnehmer ") + "\(nr)"
            self.sprecherOrt = t["CT"] ?? ""
            self.sprecherId = t["ID"] ?? ""
            self.neu()
        }
    }

    func liste(_ f: Frn, _ kenn: Int, _ zeilen: [String]) {
        wenn(f) {
            if kenn == 11 {                                 // Info-Nachricht des Raums
                let info = zeilen.joined(separator: " ").trimmingCharacters(in: .whitespaces)
                let merke = "\(f.ziel)|\(info)"             // nach einem Verbindungsabriss nicht noch einmal zeigen
                if !info.isEmpty && merke != self.gezeigteInfo {
                    self.chatHinweis(Texte.t("Info vom Raum: ") + info)
                    let b = Hinweis(titel: Texte.t("Info vom Raum ") + f.ziel.raum, text: info)
                    self.banner = b
                    DispatchQueue.main.asyncAfter(deadline: .now() + 8) { if self.banner?.id == b.id { self.banner = nil } }
                }
                self.gezeigteInfo = merke
                self.raumInfo = info
            } else if kenn == 10 {
                self.nurListe = zeilen.first?.trimmingCharacters(in: .whitespaces) == "1"
                self.nurErlaubte = zeilen.count > 1 && zeilen[1].trimmingCharacters(in: .whitespaces) == "1"
            } else {
                let l = zeilen.map(Frn.felder)
                self.vergleiche(kenn, self.listen[kenn], l)
                self.listen[kenn] = l
            }
            self.neu()
        }
    }

    func getrennt(_ f: Frn, _ grund: String) {
        wenn(f) {
            self.ereignis(Texte.t("Verbindung verloren: ") + grund)
            self.chatHinweis(Texte.t("Verbindung getrennt: ") + grund)
            self.ton.sendenAus()
            self.abmeldenSpaeter(self.frn)
            self.frn = nil
            self.leereRaum()
            self.signal("keine_verbindung")
            self.spaeterNeu(Texte.t("Verbindung verloren"))
            self.neu()
        }
    }

    func bannerWeg() { banner = nil }
}
