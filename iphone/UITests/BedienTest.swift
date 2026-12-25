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
    }

    private func starte() {
        app.launch()
        let frage = XCUIApplication(bundleIdentifier: "com.apple.springboard").alerts.buttons["Allow"]
        if frage.waitForExistence(timeout: 6) { frage.tap() }
    }

    private func passwort(_ p: String) { app.launchArguments = app.launchArguments.map { $0 == "GUT" ? p : $0 } }

    private func menue(_ seite: String) {
        app.buttons["menue"].tap()
        if !app.navigationBars["Menü"].waitForExistence(timeout: 5) {
            print("Menue erst beim zweiten Tippen: \(seite)")
            app.buttons["menue"].tap()
        }
        let z = text(seite)
        da(z)
        if !z.isHittable { app.swipeUp() }
        z.tap()
        da(app.navigationBars[seite])
        bild("7-" + seite)
        app.buttons["fertig"].tap()
        XCTAssertTrue(app.buttons["fertig"].waitForNonExistence(timeout: 5))
    }

    func testFunkbetrieb() {
        starte()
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
        da(app.buttons["Berghütte"])
        app.buttons["Berghütte"].tap()
        expectation(for: NSPredicate(format: "label == 'Berghütte'"), evaluatedWith: anzeige)
        waitForExpectations(timeout: 12)
        bild("6-Gewechselt")
        // im Hintergrund muss die Verbindung stehen bleiben (der Server protokolliert LOGOUT)
        XCUIDevice.shared.press(.home)
        sleep(20)
        app.activate()
        da(anzeige)
        XCTAssertEqual(anzeige.label, "Berghütte")
        sleep(3)                                            // waehrend iOS die App noch aufzieht, geht ein Tippen verloren
        for seite in ["Zugangsdaten", "Konten", "Sprechtaste", "Ton und Mikrofon", "Einstellungen", "Ereignisse", "Über diese App", "Speicherplätze"] {
            menue(seite)
        }
        app.buttons["verbinden"].tap()
        da(text("Nicht verbunden"))
        bild("8-Getrennt")
    }

    func testFalschesPasswort() {
        passwort("FALSCH")
        app.launchArguments += ["-farbmodus", "Hell"]
        starte()
        let meldung = app.alerts["Anmeldung nicht möglich"]
        da(meldung, 15)
        bild("9-Falsches Passwort")
        meldung.buttons["OK"].tap()
        XCTAssertTrue(meldung.waitForNonExistence(timeout: 5))
        da(text("Nicht verbunden"))
    }

    func testSpeicherplaetze() {
        starte()
        da(text("PARROT, Echo"), 15)
        let eins = app.buttons["platz1"], anzeige = app.staticTexts["anzeige"]
        // Der Finger darf beim Halten ein Stueck wandern
        let mitte = eins.coordinate(withNormalizedOffset: CGVector(dx: 0.3, dy: 0.4))
        mitte.press(forDuration: 1, thenDragTo: eins.coordinate(withNormalizedOffset: CGVector(dx: 0.6, dy: 0.6)), withVelocity: .slow, thenHoldForDuration: 25)     // reichlich, der Simulator bei GitHub stockt manchmal
        expectation(for: NSPredicate(format: "label CONTAINS '127.0.0.1'"), evaluatedWith: eins)
        waitForExpectations(timeout: 5)
        bild("14-Gespeichert")
        app.buttons["raum"].tap()
        da(app.buttons["World"])
        app.buttons["World"].tap()
        expectation(for: NSPredicate(format: "label == 'World'"), evaluatedWith: anzeige)
        waitForExpectations(timeout: 12)
        sleep(2)
        eins.tap()
        expectation(for: NSPredicate(format: "label == 'Test'"), evaluatedWith: anzeige)
        waitForExpectations(timeout: 12)
        bild("15-Abgerufen")
        app.buttons["platz6"].tap()
        bild("16-Leerer Platz")
    }

    func testVerwaltung() {
        passwort("CHEF")
        starte()
        da(text("WALDFEE, Petra"), 15)
        menue("Verwaltung")
        text("WALDFEE, Petra").tap()
        da(app.navigationBars["WALDFEE, Petra"])
        bild("10-Person")
        app.buttons["fertig"].tap()
        app.buttons["status"].tap()
        da(app.navigationBars["Status"])
        bild("11-Status")
        text("QRL").tap()
        XCTAssertTrue(app.navigationBars["Status"].waitForNonExistence(timeout: 5))
        XCTAssertEqual(app.buttons["status"].label, "QRL")
        // Bei QRT ist alles still, die Verbindung muss im Hintergrund trotzdem halten
        app.buttons["status"].tap()
        da(app.navigationBars["Status"])
        text("QRT").tap()
        XCTAssertTrue(app.navigationBars["Status"].waitForNonExistence(timeout: 5))
        XCUIDevice.shared.press(.home)
        sleep(25)
        app.activate()
        sleep(3)
        XCTAssertEqual(app.buttons["status"].label, "QRT")
        XCTAssertEqual(app.staticTexts["anzeige"].label, "Test")
    }

    /// Ganz neu, ohne Zugangsdaten und auf Englisch: Die Seite fuer die Zugangsdaten muss von selbst aufgehen.
    func testErsterStart() {
        app.launchArguments = ["-sprache", "en", "-rufzeichen", "", "-name", "", "-email", "", "-passwort", "", "-stadt", ""]
        starte()
        da(app.buttons["fertig"], 10)
        bild("12-Erster Start")
        app.buttons["fertig"].tap()
        da(app.buttons["verbinden"])
        bild("13-Englisch")
    }
}
