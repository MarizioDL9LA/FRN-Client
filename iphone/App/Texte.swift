import Foundation

/// Sprache der Oberflaeche. Im Programm steht Deutsch, die Uebersetzungen liegen in texte.txt (dieselbe Datei
/// wie in der Android-App) und texte-iphone.txt.
enum Texte {
    static let sprachen = ["de", "en", "es"], namen = ["Deutsch", "English", "Español"]
    private static let stand = Geteilt((sprache: "de", woerter: [String: String]()))

    static var sprache: String { stand.wert.sprache }

    /// wahl leer = Sprache des Geraets, wenn es sie gibt, sonst Englisch.
    static func waehle(_ wahl: String, geraet: String, dateien: [String]) {
        let s = wahl.isEmpty ? String(geraet.prefix(2)) : wahl
        let spalte = s == "de" ? 0 : s == "es" ? 2 : 1
        var m: [String: String] = [:]
        if spalte > 0 {
            for d in dateien {
                for z in d.split(separator: "\n") {
                    let t = z.components(separatedBy: "¦").map { $0.replacingOccurrences(of: "\\n", with: "\n") }
                    if t.count == 3 { m[t[0]] = t[spalte] }
                }
            }
        }
        stand.wert = (sprachen[spalte], m)
    }

    /// Uebersetzen; Leerzeichen und Zeilenwechsel am Rand bleiben stehen.
    static func t(_ de: String) -> String {
        let s = stand.wert
        if s.sprache == "de" { return de }
        let kern = de.trimmingCharacters(in: .whitespacesAndNewlines)
        guard let neu = s.woerter[kern], let wo = de.range(of: kern) else { return de }
        return de.replacingCharacters(in: wo, with: neu)
    }
}
