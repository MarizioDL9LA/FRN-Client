import Foundation

/// Eine Leitung zum Server: blockierendes Lesen, damit der Ablauf einfach bleibt. Auf dem iPhone ist das Netzleitung.
protocol Leitung: AnyObject {
    func oeffne(_ host: String, _ port: Int, warte: Double) throws
    /// Mindestens 1 Byte, leer = die Gegenseite hat zugemacht.
    func lies(warte: Double) throws -> [UInt8]
    func schreibe(_ b: [UInt8]) throws
    /// Nichts mehr senden, aber weiter lesen.
    func sendeEnde()
    func zu()
}

/// Liest gepuffert Zeilen und Bytes von einer Leitung.
final class Leser {
    private let leitung: Leitung
    private var puffer: [UInt8] = [], pos = 0
    var warte: Double
    /// Darf bei Stille weiter gewartet werden?
    var geduld: () -> Bool = { false }

    init(_ l: Leitung, warte: Double) {
        leitung = l
        self.warte = warte
    }

    func byte() throws -> UInt8 {
        while pos >= puffer.count {
            do {
                puffer = try leitung.lies(warte: warte)
            } catch let f as FrnFehler where f.art == .zeit && geduld() {
                continue
            }
            pos = 0
            if puffer.isEmpty { throw FrnFehler(text: Texte.t("Der Server hat die Verbindung beendet.")) }
        }
        pos += 1
        return puffer[pos - 1]
    }

    func bytes(_ n: Int) throws -> [UInt8] { try (0..<n).map { _ in try byte() } }

    func zeile() throws -> String {
        var b: [UInt8] = []
        while true {
            let c = try byte()
            if c == 10 { return Frn.text(b) }
            if c != 13 { b.append(c) }
            if b.count > 100_000 { throw FrnFehler(text: Texte.t("Unerwartete Antwort vom Server.")) }
        }
    }
}

typealias Felder = [String: String]

/// Meldungen einer Verbindung; kommen aus dem Netz-Faden.
protocol FrnHoerer: AnyObject {
    func teilnehmer(_ f: Frn, _ liste: [Felder])
    func raeume(_ f: Frn, _ liste: [String])
    func chat(_ f: Frn, _ vonId: String, _ text: String, _ privat: Bool)
    func ton(_ f: Frn, _ nr: Int, _ gsm: [UInt8])
    func liste(_ f: Frn, _ kenn: Int, _ zeilen: [String])
    func getrennt(_ f: Frn, _ grund: String)
}

/// Eine Verbindung zu einem FRN-Server. Nach dem Trennen wird sie nicht wieder benutzt.
final class Frn {
    let ziel: Ziel
    private(set) var eigeneId = "", zugang = ""
    private weak var hoerer: FrnHoerer?
    private let leitung: Leitung
    private let leser: Leser
    private let leserFertig = DispatchSemaphore(value: 0)
    private let erlaubnis = Geteilt(DispatchSemaphore(value: 0))
    private let lauf = Geteilt(false)
    private static let stilleMax = 30.0
    private let letztesPaket = Geteilt(-stilleMax)          // zuletzt selbst Ton gesendet

    init(_ ziel: Ziel, _ hoerer: FrnHoerer, _ leitung: Leitung) {
        self.ziel = ziel
        self.hoerer = hoerer
        self.leitung = leitung
        leser = Leser(leitung, warte: 15)
    }

    // MARK: Zeilen und Felder
    private static let feld = try! NSRegularExpression(pattern: "<(\\w+)>(.*?)</\\1>", options: .dotMatchesLineSeparators)

    static func felder(_ zeile: String) -> Felder {
        let s = zeile as NSString
        var m: Felder = [:]
        for t in feld.matches(in: zeile, range: NSRange(location: 0, length: s.length)) {
            m[s.substring(with: t.range(at: 1))] = s.substring(with: t.range(at: 2))
        }
        return m
    }

    static func sauber(_ t: String) -> String {
        String(t.map { "\r\n<>".contains($0) || $0 == "\r\n" ? " " : $0 }).trimmingCharacters(in: .whitespaces)
    }

    static func text(_ b: [UInt8]) -> String {
        if let s = String(bytes: b, encoding: .utf8) { return s }
        return String(bytes: b, encoding: .windowsCP1252) ?? String(b.map { Character(UnicodeScalar($0)) })
    }

    /// Der Server versteht nur Windows-1252; was es dort nicht gibt (Emojis), wird zum Fragezeichen.
    static func bytes(_ t: String) -> [UInt8] {
        var b: [UInt8] = []
        for c in t.precomposedStringWithCanonicalMapping { b += c == "\r\n" ? [13, 10] : [UInt8](String(c).data(using: .windowsCP1252) ?? Data("?".utf8)) }
        return b
    }

    var laeuft: Bool { lauf.wert }

    // MARK: Verbinden und Trennen
    func verbinden(_ e: Einst) throws {
        do {
            try leitung.oeffne(ziel.server, ziel.port, warte: 15)
            try sende("CT:<VX>2014003</VX><EA>\(Frn.sauber(e.s("email")))</EA><PW>\(Frn.sauber(e.s("passwort")))</PW>"
                + "<ON>\(Frn.sauber(e.rufName))</ON><CL>0</CL><BC>PC Only</BC><DS>\(Frn.sauber(e.beschreibung))</DS>"
                + "<NN>\(Frn.sauber(e.s("land")))</NN><CT>\(Frn.sauber(e.stadtTeil))</CT><NT>\(Frn.sauber(ziel.raum))</NT>")
            _ = try leser.zeile()                           // Version des Servers
            let a = Frn.felder(try leser.zeile())
            zugang = a["AL"] ?? ""
            switch zugang {
            case "WRONG": throw FrnFehler(text: Texte.t("Passwort oder E-Mail falsch."), art: .anmeldung)
            case "BLOCK": throw FrnFehler(text: Texte.t("Dieses Konto ist auf dem Server gesperrt."), art: .gesperrt)
            case "", "NOK": throw FrnFehler(text: Texte.t("Der Server hat die Anmeldung abgelehnt."), art: .anmeldung)
            default: break
            }
            eigeneId = a["ID"] ?? ""
            try sende("RX0")
        } catch {
            leitung.zu()
            throw error
        }
        lauf.wert = true
        // Waehrend man selbst spricht, antwortet der Server nicht auf Pings. Seine Stille ist dann kein Abbruch.
        leser.warte = Frn.stilleMax
        leser.geduld = { [weak self] in
            guard let s = self else { return false }
            return s.lauf.wert && jetzt() - s.letztesPaket.wert < Frn.stilleMax
        }
        faden("FRN-Empfang") { self.empfangen() }
        faden("FRN-Ping") {
            while self.lauf.wert {
                do { try self.sende("P") } catch { return }
                Thread.sleep(forTimeInterval: 3)
            }
        }
    }

    private func faden(_ name: String, _ was: @escaping () -> Void) {
        let t = Thread(block: was)
        t.name = name
        t.qualityOfService = .userInitiated
        t.start()
    }

    /// Abmelden und warten, bis auch der Server zugemacht hat (hoechstens 4 s). Sonst steht man nach einem
    /// schnellen Raumwechsel doppelt in der Teilnehmerliste.
    func trennen() {
        if lauf.wert {
            lauf.wert = false
            faden("FRN-Ende") {
                do {
                    try self.sende("RX0")
                    self.leitung.sendeEnde()
                } catch {
                    self.leitung.zu()
                }
            }
            _ = leserFertig.wait(timeout: .now() + 4)
        }
        leitung.zu()
    }

    // MARK: Senden
    private func sende(_ t: String) throws { try leitung.schreibe(Frn.bytes(t + "\r\n")) }

    func chat(_ text: String, an id: String) throws {
        try sende("TM:<ID>\(id)</ID><MS>\(text.components(separatedBy: .newlines).joined(separator: " "))</MS>")
    }

    func status(_ wert: Int) throws { try sende("ST:\(wert)") }

    /// befehl: MC/UM stumm, BC/UC sperren, AA/DA Adminrechte (jeweils an/aus).
    func verwalten(_ befehl: String, _ id: String, _ kommentar: String) throws {
        var k = kommentar.split(whereSeparator: \.isWhitespace).joined(separator: " ")
        for (a, b) in [("&", "&amp;"), ("<", "&lt;"), (">", "&gt;"), ("\"", "&quot;"), ("'", "&apos;")] {
            k = k.replacingOccurrences(of: a, with: b)
        }
        try sende("\(befehl):<IP>\(id)</IP>" + (k.isEmpty ? "" : "<CMNT>\(k)</CMNT>"))
    }

    /// Zugriffsliste. befehl: AT hinzu, DT weg, ETX darf sprechen, RTX nur hoeren.
    func zugriff(_ befehl: String, _ mail: String) throws {
        try sende("\(befehl):<EA>\(Frn.sauber(mail))</EA>" + (befehl == "DT" ? "" : "<NI>-1</NI>"))     // -1 = dieser Raum
    }

    /// befehl: ENA nur Aufgefuehrte in den Raum, TXR nur Erlaubte sprechen.
    func zugriffSchalter(_ befehl: String, _ an: Bool) throws { try sende("\(befehl):\(an ? 1 : 0)") }

    func infoNachricht(_ text: String) throws { try sende("AI:<SMS>\(Frn.sauber(text))</SMS>") }

    var besitzer: Bool { zugang == "OWNER" || zugang == "NETOWNER" }
    var darfVerwalten: Bool { besitzer || zugang == "ADMIN" }

    /// Sprechtaste gedrueckt: um Sendeerlaubnis bitten. true = der Server hat sie gegeben.
    func sendenStart(warte: Double) throws -> Bool {
        let s = DispatchSemaphore(value: 0)
        erlaubnis.wert = s
        try sende("TX0")
        return s.wait(timeout: .now() + warte) == .success && lauf.wert
    }

    func sendeTon(_ gsm: [UInt8]) throws {
        try leitung.schreibe([84, 88, 49, 13, 10] + gsm)    // TX1
        letztesPaket.wert = jetzt()
    }

    func sendenEnde() throws { try sende("RX0") }

    // MARK: Empfangen
    private func liste() throws -> [String] {
        let z = try leser.zeile().trimmingCharacters(in: .whitespaces)
        guard let n = z.isEmpty ? 0 : Int(z) else { throw FrnFehler(text: Texte.t("Unerwartete Antwort vom Server.")) }
        var l: [String] = []
        while l.count < n { l.append(try leser.zeile()) }
        return l
    }

    private func empfangen() {
        var grund = Texte.t("Verbindung beendet.")
        do {
            while true { try verarbeite(Int(try leser.byte())) }
        } catch let f as FrnFehler {
            grund = f.art == .zeit ? Texte.t("Der Server antwortet nicht mehr.") : f.text
        } catch {}
        let unerwartet = lauf.wert
        lauf.wert = false
        leserFertig.signal()
        erlaubnis.wert.signal()
        leitung.zu()
        if unerwartet { hoerer?.getrennt(self, grund) }
    }

    private func verarbeite(_ kenn: Int) throws {
        switch kenn {
        case 0:
            return
        case 1:                                             // Sendeerlaubnis
            _ = try leser.bytes(2)
            erlaubnis.wert.signal()
        case 2:                                             // Ton
            let n = try leser.bytes(2), gsm = try leser.bytes(Gsm.paketBytes)
            if laeuft {
                hoerer?.ton(self, Int(n[0]) << 8 | Int(n[1]), gsm)
                try sende("P")
            }
        case 3:                                             // Teilnehmer
            _ = try leser.bytes(2)
            let l = try liste().map(Frn.felder)
            if laeuft { hoerer?.teilnehmer(self, l) }
        case 4:                                             // Chat: Absender-ID, Text, A oder P
            let z = try liste()
            if z.count < 2 || !laeuft { return }
            let ende = z.count >= 3 ? z.count - 1 : z.count
            hoerer?.chat(self, z[0], z[1..<ende].joined(separator: "\n"), z.count >= 3 && z[ende] == "P")
        case 5:
            let l = try liste()
            if laeuft { hoerer?.raeume(self, l) }
        case 32...:
            throw FrnFehler(text: Texte.t("Unbekannte Antwort vom Server (") + "\(kenn)).")
        default:                                            // Verwaltungslisten, Raum-Info
            let l = try liste()
            if laeuft { hoerer?.liste(self, kenn, l) }
        }
    }
}
