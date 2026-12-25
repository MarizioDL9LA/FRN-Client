import Foundation

/// Sekunden seit irgendwann; laeuft auch weiter, wenn das iPhone schlaeft oder die Uhr umgestellt wird.
func jetzt() -> Double {
    let d = uhrStart.duration(to: ContinuousClock.now).components
    return Double(d.seconds) + Double(d.attoseconds) / 1e18
}

private let uhrStart = ContinuousClock.now

/// Ein Wert, den mehrere Faeden lesen und schreiben.
final class Geteilt<T> {
    private let sperre = NSLock()
    private var w: T

    init(_ w: T) { self.w = w }

    var wert: T {
        get {
            sperre.lock()
            defer { sperre.unlock() }
            return w
        }
        set {
            sperre.lock()
            w = newValue
            sperre.unlock()
        }
    }
}

struct FrnFehler: Error {
    enum Art { case netz, anmeldung, gesperrt, zeit }
    let text: String
    var art = Art.netz
}

/// Server, Port und Raum.
struct Ziel: Hashable, CustomStringConvertible {
    let server: String
    let port: Int
    let raum: String

    init(_ server: String, _ port: Int, _ raum: String) {
        self.server = server
        self.port = port
        self.raum = raum
    }

    init?(_ text: String) {
        let t = text.split(separator: "|", maxSplits: 2, omittingEmptySubsequences: false).map(String.init)
        guard t.count == 3, !t[0].isEmpty, let p = Int(t[1]) else { return nil }
        self.init(t[0], p, t[2])
    }

    /// Server zum Anzeigen; der Port nur, wenn er nicht der uebliche ist.
    var wo: String { port == 10024 ? server : "\(server):\(port)" }
    var description: String { "\(server)|\(port)|\(raum)" }

    func gleicherServer(_ z: Ziel) -> Bool { z.port == port && z.server.lowercased() == server.lowercased() }

    static func == (a: Ziel, b: Ziel) -> Bool { a.gleicherServer(b) && a.raum == b.raum }

    func hash(into h: inout Hasher) {
        h.combine(server.lowercased())
        h.combine(port)
        h.combine(raum)
    }
}

/// Pegel und Verstaerkung.
enum Pegel {
    private static let grenze = 26000.0

    /// Verstaerken; Spitzen weich begrenzen statt hart abschneiden (das knackt). Liefert, wie viele Werte zu laut waren.
    @discardableResult static func verstaerke(_ p: inout [Int16], _ f: Double) -> Int {
        if f == 1 { return 0 }
        var laut = 0
        let rest = 32767 - grenze
        for i in p.indices {
            var x = Double(p[i]) * f
            let b = abs(x)
            if b > grenze {
                x = (x < 0 ? -1 : 1) * (grenze + rest * (1 - exp(-(b - grenze) / rest)))
                laut += 1
            }
            p[i] = Int16(x)
        }
        return laut
    }

    /// Spitzenpegel in dB (0 = Vollausschlag).
    static func db(_ p: [Int16]) -> Double {
        var m = 1
        for w in p { m = max(m, abs(Int(w))) }
        return 20 * log10(Double(m) / 32768)
    }
}

/// Die Signaltoene, gleich wie im PC-Client. Muster: Paare aus Hz und ms, Hz 0 = Pause.
enum Signale {
    static let art = ["quittung", "roger", "verbunden", "getrennt", "keine_verbindung", "abgelehnt", "fehler", "leerer_raum",
                      "chat", "sendezeit"]
    private static let muster = [[1200, 60], [1000, 70, 0, 40, 1400, 70], [800, 80, 1200, 120], [1200, 80, 800, 120],
                                 [500, 250, 0, 80, 500, 250], [400, 120, 0, 60, 400, 120], [300, 400],
                                 [700, 100, 0, 100, 700, 100], [1500, 40, 0, 40, 1500, 40],
                                 [1000, 90, 0, 90, 1000, 90, 0, 90, 1000, 90]]

    static func muster(_ a: String) -> [Int] { muster[art.firstIndex(of: a) ?? 0] }

    static func name(_ i: Int) -> String {
        [Texte.t("Sendeerlaubnis (Quittungston)"), Texte.t("Ende Empfang (Roger-Piep)"), Texte.t("Verbunden"),
         Texte.t("Getrennt"), Texte.t("Keine Verbindung"), Texte.t("Sendeerlaubnis abgelehnt"),
         Texte.t("Fehler, Anmeldung abgelehnt"), Texte.t("Leerer Raum"), Texte.t("Neue Chatnachricht"),
         Texte.t("Sendezeit fast vorbei (10 s)")][i]
    }

    /// Fertiger Ton, 16000 Hz.
    static func werte(_ muster: [Int], laut: Double) -> [Float] {
        var a: [Float] = []
        for i in stride(from: 0, to: muster.count - 1, by: 2) {
            let n = 16 * muster[i + 1]
            for k in 0..<n {
                let h = min(1, min(Double(k) / 80, Double(n - k) / 80))      // weich ein/aus
                a.append(Float(0.27 * laut * h * sin(2 * .pi * Double(muster[i]) * Double(k) / 16000)))
            }
        }
        return a
    }
}
