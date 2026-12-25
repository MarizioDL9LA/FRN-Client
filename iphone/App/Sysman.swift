import Foundation

/// Systemmanager: Serverliste holen und Passwort anfordern.
enum Sysman {
    static let eingebaut = [("Deutschland", "sysman.freeradionetwork.de:10025"), ("Europa", "sysman.freeradionetwork.eu:10025"),
                            ("Russland", "sysman.lpd-net.ru:10025")]

    struct Raum: Hashable {
        let name: String
        let anzahl: Int
        let leute: [String]
    }

    struct Server: Hashable {
        let host: String
        let port: Int
        let raeume: [Raum]
        var anzahl: Int { raeume.reduce(0) { $0 + $1.anzahl } }
    }

    private static func frage(_ adr: String, _ text: String, _ l: Leitung) throws -> Leser {
        let t = adr.split(separator: ":").map { $0.trimmingCharacters(in: .whitespaces) }
        guard let host = t.first, let port = t.count > 1 ? Int(t[1]) : 10025, (1...65535).contains(port) else {
            throw FrnFehler(text: Texte.t("Adresse ungültig"))
        }
        try l.oeffne(host, port, warte: 15)
        try l.schreibe(Frn.bytes(text + "\r\n"))
        return Leser(l, warte: 20)
    }

    private static func zahl(_ ein: Leser) throws -> Int {
        var z = ""
        while z.isEmpty { z = try ein.zeile().trimmingCharacters(in: .whitespaces) }
        guard let n = Int(z), n >= 0 else { throw FrnFehler(text: Texte.t("Unerwartete Antwort des Systemmanagers")) }
        return n
    }

    static func serverliste(_ adr: String, _ l: Leitung) throws -> [Server] {
        defer { l.zu() }
        let ein = try frage(adr, "SM", l)
        return try (0..<zahl(ein)).map { _ in
            let t = try ein.zeile().components(separatedBy: " - Port: ").map { $0.trimmingCharacters(in: .whitespaces) }
            let raeume = try (0..<zahl(ein)).map { _ in
                let name = try ein.zeile().trimmingCharacters(in: .whitespaces), n = try zahl(ein)
                let leute = try (0..<n).compactMap { _ in Frn.felder(try ein.zeile())["ON"] }
                return Raum(name: name, anzahl: n, leute: leute.filter { !$0.isEmpty })
            }
            return Server(host: t[0], port: t.count > 1 ? Int(t[1]) ?? 10024 : 10024, raeume: raeume)
        }.sorted { $0.anzahl != $1.anzahl ? $0.anzahl > $1.anzahl : $0.host.lowercased() < $1.host.lowercased() }
    }

    /// Was fuer "Passwort anfordern" noch fehlt (leer = alles da).
    static func fehlt(_ e: Einst) -> String {
        var b = ""
        for (k, t) in [("rufzeichen", Texte.t("• Rufzeichen\n")), ("name", Texte.t("• Name\n")), ("email", Texte.t("• E-Mail-Adresse\n")),
                       ("stadt", Texte.t("• Stadt\n")), ("stadtteil", Texte.t("• Stadtteil oder Locator\n"))]
        where e.leer(k) || k == "email" && !e.s(k).contains("@") { b += t }
        return b
    }

    static func passwortAnfordern(_ e: Einst, _ l: Leitung) throws -> String {
        defer { l.zu() }
        let ein = try frage(e.s("sysman"), "IG:<ON>\(Frn.sauber(e.rufName))</ON><EA>\(Frn.sauber(e.s("email")))</EA><BC>PC Only</BC>"
            + "<DS>\(Frn.sauber(e.beschreibung))</DS><NN>\(Frn.sauber(e.s("land")))</NN><CT>\(Frn.sauber(e.stadtTeil))</CT>", l)
        let a = try ein.zeile().trimmingCharacters(in: .whitespaces)
        switch a {
        case "OK": return Texte.t("Erledigt. Das Passwort kommt gleich per E-Mail an ") + e.s("email") + "."
        case "NU": return Texte.t("Diesen Namen (Rufzeichen, Name) gibt es dort schon. Für ein bestehendes Konto bitte das Passwort aus der alten Mail nehmen oder den Betreiber des Systemmanagers fragen.")
        default: return Texte.t("Antwort des Systemmanagers: ") + (a.isEmpty ? Texte.t("(keine)") : a)
        }
    }
}
