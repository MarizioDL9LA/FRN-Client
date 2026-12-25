import AppIntents

/// Fuer die Aktionstaste und die Kurzbefehle-App: einmal = senden, noch einmal = Ende.
struct SprechenUmschalten: AppIntent {
    static let title: LocalizedStringResource = "Sprechen ein/aus"
    static let description = IntentDescription("Startet das Senden. Beim zweiten Mal endet es wieder.")
    static let openAppWhenRun = true

    @MainActor func perform() async throws -> some IntentResult {
        Funk.kern.umschalten()
        return .result()
    }
}

struct Kurzbefehle: AppShortcutsProvider {
    static var appShortcuts: [AppShortcut] {
        AppShortcut(intent: SprechenUmschalten(), phrases: ["Sprechen mit \(.applicationName)"], shortTitle: "Sprechen ein/aus",
                    systemImageName: "mic.fill")
    }
}
