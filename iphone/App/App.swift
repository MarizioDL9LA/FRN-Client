import MediaPlayer
import SwiftUI

@main
struct FRNApp: App {
    @StateObject private var kern = Funk.kern
    @Environment(\.scenePhase) private var phase

    var body: some Scene {
        WindowGroup {
            HauptView().environmentObject(kern)
        }
        .onChange(of: phase) { _, neu in
            if neu == .active { Funk.vorne() } else if !kern.einrasten { kern.ptt(false) }   // Loslassen kaeme sonst nicht an
            Funk.wachHalten()
        }
    }
}

/// Haelt alles, was es nur einmal gibt, und verbindet den Kern mit iOS.
enum Funk {
    static let kern: Kern = {
        let e = Einst()
        spracheLaden(e)
        let t = Ton(e), k = Kern(e, t, leitung: { Netzleitung() })
        t.unterbrochen = { DispatchQueue.main.async { k.sendenAus() } }
        k.geaendert = { Sperrschirm.zeige(k) }
        k.freigegeben = { UIImpactFeedbackGenerator(style: .medium).impactOccurred() }
        Sperrschirm.einrichten(k)
        return k
    }()

    static func spracheLaden(_ e: Einst) {
        Texte.waehle(e.s("sprache"), geraet: Locale.preferredLanguages.first ?? "de", dateien: ["texte", "texte-iphone"].map(datei))
    }

    static func datei(_ name: String) -> String {
        Bundle.main.url(forResource: name, withExtension: "txt").flatMap { try? String(contentsOf: $0, encoding: .utf8) } ?? ""
    }

    private static var gestartet = false

    static func vorne() {
        kern.wiederVorne()
        if gestartet { return }
        gestartet = true
        // Erst die Frage von iOS beantworten lassen, sie wuerde sonst eigene Meldungen verdecken
        AVAudioApplication.requestRecordPermission { _ in DispatchQueue.main.async {
            kern.neu()
            if kern.getrennt && kern.einst.an("auto_verbinden") && kern.einst.zugangKomplett { kern.verbinde(kern.einst.ziel) }
        } }
        Update.beimStart(kern)
    }

    static func wachHalten() { UIApplication.shared.isIdleTimerDisabled = kern.einst.an("immer_an") }
}

/// Anzeige und Tasten auf dem Sperrbildschirm, im Kontrollzentrum und am Kopfhoerer.
enum Sperrschirm {
    static func einrichten(_ k: Kern) {
        let c = MPRemoteCommandCenter.shared()
        func taste(_ b: MPRemoteCommand, _ was: @escaping () -> Void) {
            b.addTarget { _ in
                if !k.einst.an("fernbedienung") || k.getrennt { return .commandFailed }
                DispatchQueue.main.async(execute: was)
                return .success
            }
        }
        taste(c.playCommand) { if !k.fragt { k.umschalten() } }
        taste(c.pauseCommand) { if k.fragt { k.umschalten() } }
        taste(c.stopCommand) { if k.fragt { k.umschalten() } }
        taste(c.togglePlayPauseCommand) { k.umschalten() }
        taste(c.nextTrackCommand) { k.drehe(1) }
        taste(c.previousTrackCommand) { k.drehe(-1) }
    }

    private static var gezeigt = ""

    static func zeige(_ k: Kern) {
        let raum = k.hier.raum
        let titel = k.fragt ? "TX  " + (k.sendet ? Texte.t("Du sendest") : Texte.t("Bitte warten …"))
            : k.gewaehlt.map { Texte.t("WECHSLE ZU") + "  " + $0.raum } ?? k.sprecher.map { "RX  " + $0 }
            ?? (k.verbunden ? raum : k.meldung)
        let unter = k.verbunden ? "\(raum) · \(k.teilnehmer.count)" + Texte.t(" Teilnehmer") : raum
        let neu = k.getrennt ? "" : "\(titel)|\(unter)"
        if neu == gezeigt { return }
        gezeigt = neu
        MPNowPlayingInfoCenter.default().nowPlayingInfo = k.getrennt ? nil : [
            MPMediaItemPropertyTitle: titel, MPMediaItemPropertyArtist: unter, MPNowPlayingInfoPropertyIsLiveStream: true,
            MPNowPlayingInfoPropertyPlaybackRate: k.fragt ? 1.0 : 0.0]    // 0 zeigt die Starttaste, damit beginnt das Senden
    }
}
