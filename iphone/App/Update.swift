import SwiftUI

/// Sucht bei GitHub nach einer neueren iPhone-Version. Installieren muss man sie ueber AltStore.
enum Update {
    static let seite = URL(string: "https://github.com/MarizioDL9LA/FRN-Client/releases/latest")!
    private static let quelle = URL(string: "https://api.github.com/repos/MarizioDL9LA/FRN-Client/releases?per_page=30")!

    private struct Release: Decodable {
        struct Datei: Decodable { let name: String }
        let draft, prerelease: Bool
        let assets: [Datei]
    }

    static func auswerten(_ json: Data, _ eigene: String) throws -> String? {
        try JSONDecoder().decode([Release].self, from: json).filter { !$0.draft && !$0.prerelease }.flatMap(\.assets)
            .compactMap { $0.name.wholeMatch(of: #/FRN-Client-(\d+\.\d+\.\d+)-iPhone\.ipa/#).map { String($0.1) } }
            .filter { $0.compare(eigene, options: .numeric) == .orderedDescending }
            .max { $0.compare($1, options: .numeric) == .orderedAscending }
    }

    /// Neue Version, nil = keine.
    static func suche() async throws -> String? {
        var a = URLRequest(url: quelle, timeoutInterval: 15)
        a.setValue("FRN-Client", forHTTPHeaderField: "User-Agent")
        let (d, antwort) = try await URLSession.shared.data(for: a)
        let code = (antwort as? HTTPURLResponse)?.statusCode ?? 0
        if code != 200 { throw FrnFehler(text: Texte.t("GitHub antwortet mit Fehler ") + "\(code)") }
        return try auswerten(d, Einst.version)
    }

    static func beimStart(_ k: Kern) {
        Task { @MainActor in if let v = try? await suche() { melde(k, v) } }
    }

    @MainActor static func vonHand(_ k: Kern) async {
        do {
            if let v = try await suche() { return melde(k, v) }
            k.melde(Texte.t("Neue Version"), Texte.t("Du hast die neueste Version (") + Einst.version + ").")
        } catch {
            k.melde(Texte.t("Neue Version"), Texte.t("Suche nicht möglich: ") + ((error as? FrnFehler)?.text ?? error.localizedDescription))
        }
    }

    private static func melde(_ k: Kern, _ v: String) {
        k.melde(Texte.t("Neue Version ") + v, Texte.t("Lade die neue Version von der Download-Seite und öffne sie mit AltStore. Deine Einstellungen bleiben erhalten.")
            + "\n\ngithub.com/MarizioDL9LA/FRN-Client")
    }
}
