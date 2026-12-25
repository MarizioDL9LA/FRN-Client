import Foundation

/// Einstellungen. Liegen im privaten Bereich der App, andere Apps kommen nicht heran.
final class Einst {
    static let version = "0.1.29"
    static let kennung = "[DL9LA \(version)]"
    static let startserver = "1a-funkfeuer.org"

    private let p: UserDefaults

    init(_ p: UserDefaults = .standard) { self.p = p }

    private static let standard = [
        "server": startserver, "port": "10024", "raum": "World", "land": "Germany", "beschreibung": "FRN-Client (iPhone)",
        "sysman": "sysman.freeradionetwork.de:10025", "mikro": "2", "empfang": "1", "status": "0", "ton_laut": "100",
        "neu_verbinden": "1", "auto_verbinden": "1", "toene": "1", "stundenansage": "1", "bt_mikro": "1", "fernbedienung": "1",
        "farbmodus": "Türkisblau"]

    func s(_ k: String) -> String {
        let w = p.string(forKey: k) ?? Einst.standard[k] ?? ""
        return k == "passwort" ? w.uppercased() : w         // der FRN-Server nimmt nur Grossbuchstaben an
    }

    func an(_ k: String) -> Bool { s(k) == "1" }
    func leer(_ k: String) -> Bool { s(k).trimmingCharacters(in: .whitespaces).isEmpty }
    func zahl(_ k: String, _ sonst: Int) -> Int { Int(s(k).trimmingCharacters(in: .whitespaces)) ?? sonst }
    func setze(_ k: String, _ w: String) { p.set(w, forKey: k) }
    func setze(_ k: String, _ an: Bool) { setze(k, an ? "1" : "0") }

    /// FRN-uebliche Feldlaengen, gleich wie im PC-Client.
    static func laenge(_ k: String) -> Int {
        ["rufzeichen": 15, "name": 20, "passwort": 20, "stadt": 23, "stadtteil": 23, "beschreibung": 50 - kennung.count - 1,
         "port": 5, "info": 1000, "chat": 200, "konto": 20][k] ?? 60
    }

    /// Unerlaubte Zeichen entfernen: Rufzeichen nur A-Z, 0-9 und /, immer gross. Passwort immer gross.
    static func pruefe(_ k: String, _ w: String) -> String {
        var t = w
        switch k {
        case "rufzeichen": t = w.uppercased().filter { $0.isASCII && ($0.isLetter || $0.isNumber) || $0 == "/" }
        case "passwort": t = w.uppercased().filter { !$0.isWhitespace }
        case "port": t = w.filter { $0.isASCII && $0.isNumber }
        case "email": t = w.filter { !$0.isWhitespace }
        default: break
        }
        return String(t.prefix(laenge(k)))
    }

    private func verbinde(_ a: String, _ mitte: String, _ b: String) -> String {
        [s(a), s(b)].map { $0.trimmingCharacters(in: .whitespaces) }.filter { !$0.isEmpty }.joined(separator: mitte)
    }

    var rufName: String { verbinde("rufzeichen", ", ", "name") }
    var stadtTeil: String { verbinde("stadt", " - ", "stadtteil") }

    /// Was andere sehen: Programm und Version fest vorne, dahinter der eigene Text (gesamt 50 Zeichen).
    var beschreibung: String {
        String("\(Einst.kennung) \(s("beschreibung"))".trimmingCharacters(in: .whitespaces).prefix(50))
    }

    var zugangKomplett: Bool { !leer("email") && !leer("rufzeichen") && !leer("passwort") }
    var ziel: Ziel { Ziel(s("server").trimmingCharacters(in: .whitespaces), zahl("port", 10024), s("raum")) }

    // MARK: Konten. Das aktive steht in den normalen Feldern, die anderen unter "konto.<Name>.<Feld>".
    private static let kontoFelder = ["rufzeichen", "name", "email", "passwort", "stadt", "stadtteil", "land", "beschreibung", "sysman"]

    var konto: String { s("konto").isEmpty ? "Standard" : s("konto") }

    var konten: [String] {
        let l = zeilen("konten")
        return l.isEmpty ? [konto] : l
    }

    private func sichern(_ n: String) { for f in Einst.kontoFelder { setze("konto.\(n).\(f)", s(f)) } }
    private func vergessen(_ n: String) { for f in Einst.kontoFelder { p.removeObject(forKey: "konto.\(n).\(f)") } }

    private func laden(_ n: String) {
        for f in Einst.kontoFelder { setze(f, p.string(forKey: "konto.\(n).\(f)") ?? Einst.standard[f] ?? "") }
        setze("konto", n)
    }

    func kontoWechseln(_ n: String) {
        if n == konto || !konten.contains(n) { return }
        sichern(konto)
        laden(n)
    }

    /// Neues, leeres Konto anlegen und dorthin wechseln. false = Name fehlt oder ist schon vergeben.
    func kontoNeu(_ n: String) -> Bool {
        let l = konten
        if n.isEmpty || l.contains(n) { return false }
        sichern(konto)
        zeilenSetzen("konten", l + [n])
        laden(n)
        return true
    }

    func kontoUmbenennen(_ n: String) -> Bool {
        let l = konten, alt = konto
        if n.isEmpty || l.contains(n) { return false }
        zeilenSetzen("konten", l.map { $0 == alt ? n : $0 })
        setze("konto", n)
        vergessen(alt)
        return true
    }

    /// Das aktive Konto loeschen; das letzte bleibt immer da.
    func kontoLoeschen() {
        let weg = konto, l = konten.filter { $0 != weg }
        guard let neu = l.first else { return }
        zeilenSetzen("konten", l)
        laden(neu)
        vergessen(weg)
    }

    // MARK: Listen, ein Eintrag je Zeile
    func zeilen(_ k: String) -> [String] { s(k).split(separator: "\n").map(String.init) }
    func zeilenSetzen(_ k: String, _ l: [String]) { setze(k, l.joined(separator: "\n")) }

    /// Die letzten 10 Ziele, neuestes zuerst.
    func merkeZuletzt(_ z: Ziel) {
        zeilenSetzen("zuletzt", Array(([z.description] + zeilen("zuletzt").filter { $0 != z.description }).prefix(10)))
    }

    private func raeumeFeld(_ z: Ziel) -> String { "raeume@\(z.server.lowercased()):\(z.port)" }
    func gemerkteRaeume(_ z: Ziel) -> [String] { zeilen(raeumeFeld(z)) }
    func merkeRaeume(_ z: Ziel, _ l: [String]) { zeilenSetzen(raeumeFeld(z), l) }

    // MARK: 6 Speicherplaetze (Favoriten), je "server|port|raum"
    static let plaetze = 1...6

    func platz(_ n: Int) -> Ziel? { Ziel(s("speicher.\(n)")) }

    func platzSetzen(_ n: Int, _ z: Ziel?) {
        setze("speicher.\(n)", z?.description ?? "")
        setze("speichername.\(n)", "")
    }

    /// Beschriftung: eigener Name, sonst der Raum.
    func platzName(_ n: Int) -> String {
        let eigen = s("speichername.\(n)")
        return eigen.isEmpty ? platz(n)?.raum ?? "" : eigen
    }
}
