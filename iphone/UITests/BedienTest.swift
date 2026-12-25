import XCTest

/// Laeuft bei GitHub im iPhone-Simulator gegen test/server.py (Port 21024/21025) und macht dabei Bilder.
final class BedienTest: XCTestCase {
    private let app = XCUIApplication()

    private func bild(_ name: String) {
        let a = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        a.name = name
        a.lifetime = .keepAlways
        add(a)
    }

    private func da(_ e: XCUIElement, _ s: Double = 8) { XCTAssertTrue(e.waitForExistence(timeout: s), "\(e)") }
    private func text(_ t: String) -> XCUIElement { app.staticTexts[t].firstMatch }

    override func setUp() {
        continueAfterFailure = true
        // UserDefaults nimmt Startargumente an, sie gehen den gespeicherten Werten vor
        app.launchArguments = ["-server", "127.0.0.1", "-port", "21024", "-raum", "Test", "-rufzeichen", "TE1ST", "-name", "Max", "-email", "t@example.org",
                               "-passwort", "GUT", "-stadt", "Bonn", "-stadtteil", "Süd", "-sysman", "127.0.0.1:21025", "-sprache", "de", "-pruefton", "1"]
        addUIInterruptionMonitor(withDescription: "Mikrofon") { a in
            for t in ["Allow", "Erlauben", "OK"] where a.buttons[t].exists { a.buttons[t].tap(); return true }
            return false
        }
    }

    func testFunkbetrieb() {
        app.launch()
        let frage = XCUIApplication(bundleIdentifier: "com.apple.springboard").alerts.buttons["Allow"]
        if frage.waitForExistence(timeout: 4) { frage.tap() }
        da(text("PARROT, Echo"), 15)
        bild("1-Verbunden")
        app.descendants(matching: .any)["sprechen"].firstMatch.press(forDuration: 2.5)
        let anzeige = app.staticTexts["anzeige"]
        expectation(for: NSPredicate(format: "label == 'PARROT, Echo'"), evaluatedWith: anzeige)
        waitForExpectations(timeout: 6)
        bild("2-Empfang")
        app.buttons["chat"].tap()
        let feld = app.descendants(matching: .any)["chattext"].firstMatch
        da(feld)
        feld.tap()
        feld.typeText("Hallo zusammen")
        app.buttons["chatsenden"].tap()
        da(text("Hallo aus Köln, schöne Grüße!"))
        bild("3-Chat")
        app.buttons["fertig"].tap()
        app.buttons["menue"].tap()
        da(text("Serverliste"))
        bild("4-Menue")
        text("Serverliste").tap()
        da(text("frn.db0rm.de"))
        bild("5-Serverliste")
        app.buttons["fertig"].tap()
        app.buttons["raum"].tap()
        da(text("Berghütte"))
        text("Berghütte").tap()
        expectation(for: NSPredicate(format: "label == 'Berghütte'"), evaluatedWith: anzeige)
        waitForExpectations(timeout: 12)
        bild("6-Gewechselt")
        // im Hintergrund muss die Verbindung stehen bleiben (der Server protokolliert LOGOUT)
        XCUIDevice.shared.press(.home)
        sleep(20)
        app.activate()
        da(anzeige)
        XCTAssertEqual(anzeige.label, "Berghütte")
        for seite in ["Zugangsdaten", "Konten", "Sprechtaste", "Ton und Mikrofon", "Einstellungen", "Ereignisse", "Über diese App", "Speicherplätze"] {
            app.buttons["menue"].tap()
            let z = text(seite)
            da(z)
            if !z.isHittable { app.swipeUp() }
            z.tap()
            da(app.navigationBars[seite])
            bild("7-" + seite)
            app.buttons["fertig"].tap()
        }
        app.buttons["verbinden"].tap()
        da(text("Nicht verbunden"))
        bild("8-Getrennt")
    }

    func testFalschesPasswort() {
        app.launchArguments = app.launchArguments.map { $0 == "GUT" ? "FALSCH" : $0 } + ["-farbmodus", "Hell"]
        app.launch()
        da(app.alerts["Anmeldung nicht möglich"], 15)
        bild("9-Falsches Passwort")
    }
}
