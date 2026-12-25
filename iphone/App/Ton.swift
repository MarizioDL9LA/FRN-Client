import AVFoundation

/// Hoeren und Sprechen. Aus dem Netz kommen 8000 Hz, mono, 16 Bit; umrechnen auf das Geraet macht iOS.
///
/// Solange man verbunden ist, laeuft die Wiedergabe durch, auch wenn niemand spricht. Nur so laesst iOS die App
/// bei gesperrtem Bildschirm weiterlaufen und die Verbindung bleibt bestehen.
final class Ton {
    static let sendezeitMax = 180
    private static let vorlauf = 3

    /// Nach einem Durchgang, wenn der Ton aus dem Netz Luecken hatte.
    var luecken: (Int) -> Void = { _ in }
    /// Ein Anruf oder Siri hat den Ton uebernommen.
    var unterbrochen: () -> Void = {}

    private let rx = Geteilt(-60.0), tx = Geteilt(-60.0), rxFaktor = Geteilt(1.0), hoert = Geteilt(true)
    var pegelRx: Double { rx.wert }
    var pegelTx: Double { tx.wert }
    var verstaerkung: Double { get { rxFaktor.wert } set { rxFaktor.wert = newValue } }

    /// false im Status QRT: Es ist gar nichts zu hoeren, auch keine Signale und Ansagen. Die Wiedergabe laeuft lautlos
    /// weiter, sonst wuerde iOS die App im Hintergrund anhalten. Ausnahme ist das Probehoeren in den Einstellungen.
    var hoerbar: Bool {
        get { hoert.wert }
        set {
            hoert.wert = newValue
            if !newValue { q.async { self.stille() } }
        }
    }

    private let einst: Einst
    private let q = DispatchQueue(label: "FRN-Ton", qos: .userInteractive)
    // ab hier alles nur in q
    private var maschine = AVAudioEngine()
    private var sprache = AVAudioPlayerNode(), klang = AVAudioPlayerNode()
    private let format8 = AVAudioFormat(standardFormatWithSampleRate: 8000, channels: 1)!
    private let format16 = AVAudioFormat(standardFormatWithSampleRate: 16000, channels: 1)!
    private var dauer = false, pausiert = false
    private var ansager: AVAudioPlayer?
    private var stoppNr = 0

    init(_ einst: Einst) {
        self.einst = einst
        baue()
        let n = NotificationCenter.default
        n.addObserver(forName: .AVAudioEngineConfigurationChange, object: nil, queue: nil) { [weak self] m in
            guard let s = self else { return }
            let wer = m.object as AnyObject?
            s.q.async { if wer === s.maschine { s.neuStart() } }      // Kopfhoerer rein oder raus
        }
        n.addObserver(forName: AVAudioSession.mediaServicesWereResetNotification, object: nil, queue: nil) { [weak self] _ in
            self?.q.async {
                self?.baue()
                self?.neuStart()
            }
        }
        n.addObserver(forName: AVAudioSession.interruptionNotification, object: nil, queue: nil) { [weak self] m in
            guard let s = self, let art = m.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt else { return }
            let beginn = art == AVAudioSession.InterruptionType.began.rawValue
            if beginn {
                s.sendenAus()
                s.unterbrochen()
            }
            s.q.async {
                s.pausiert = beginn
                if !beginn { s.neuStart() }
            }
        }
        waechter()
    }

    private func baue() {
        maschine = AVAudioEngine()
        sprache = AVAudioPlayerNode()
        klang = AVAudioPlayerNode()
        maschine.attach(sprache)
        maschine.attach(klang)
        maschine.connect(sprache, to: maschine.mainMixerNode, format: format8)
        maschine.connect(klang, to: maschine.mainMixerNode, format: format16)
    }

    /// Falls iOS die Wiedergabe angehalten hat (Anruf, Wecker), alle paar Sekunden wieder anwerfen.
    private func waechter() {
        q.asyncAfter(deadline: .now() + 5) { [weak self] in
            guard let s = self else { return }
            if s.dauer && !s.maschine.isRunning { s.neuStart() }
            s.waechter()
        }
    }

    private func sitzung() throws {
        let s = AVAudioSession.sharedInstance()
        var o: AVAudioSession.CategoryOptions = [.defaultToSpeaker, .allowBluetoothA2DP]
        if einst.an("bt_mikro") { o.insert(.allowBluetoothHFP) }
        if s.category != .playAndRecord || s.categoryOptions != o { try s.setCategory(.playAndRecord, mode: .default, options: o) }
        try s.setActive(true)
    }

    /// Wiedergabe starten, wenn sie nicht laeuft. false = geht gerade nicht (z. B. waehrend eines Anrufs).
    private func laeuft() -> Bool {
        if maschine.isRunning && sprache.isPlaying && klang.isPlaying { return true }
        do {
            try sitzung()
            if !maschine.isRunning {
                maschine.prepare()
                try maschine.start()
            }
        } catch {
            return false
        }
        return FrnFang.versuche {
            self.sprache.play()
            self.klang.play()
        } == nil
    }

    private func neuStart() {
        verwerfen()
        if dauer || !plan.isEmpty { _ = laeuft() }
    }

    /// true, solange man verbunden ist oder sich verbindet.
    func dauerbetrieb(_ an: Bool) {
        q.async {
            self.dauer = an
            if an { _ = self.laeuft() } else { self.stoppBald() }
        }
    }

    /// Nach dem Trennen noch den Signalton ausspielen, dann den Ton fuer andere Apps freigeben.
    private func stoppBald() {
        stoppNr += 1
        let nr = stoppNr
        q.asyncAfter(deadline: .now() + 3) {
            if self.dauer || nr != self.stoppNr || self.sendetGerade.wert || self.testLauf.wert != 0 { return }
            if self.ansager?.isPlaying == true { return self.stoppBald() }
            self.verwerfen()
            self.maschine.stop()
            try? AVAudioSession.sharedInstance().setActive(false, options: .notifyOthersOnDeactivation)
        }
    }

    /// Einstellung "Bluetooth-Mikrofon" uebernehmen.
    func sitzungNeu() { q.async { if self.maschine.isRunning { try? self.sitzung() } } }

    // MARK: Hoeren
    private var dekoder = Gsm()
    private var letztesPaket = -9.0
    private var vorrat: [[Int16]] = [], plan: [[Int16]] = []           // noch nicht abgegeben / wird gerade gespielt
    private var gen = 0, loch = 0
    private var trocken = true, neuerDurchgang = true
    private var vorratSeit = 0.0, leerSeit = 0.0

    func empfange(_ gsm: [UInt8]) {
        if !hoerbar { return }
        q.async {
            let t = jetzt()
            if t - self.letztesPaket > 1.5 { self.dekoder = Gsm() }
            self.letztesPaket = t
            var pcm = self.dekoder.dekodiere(gsm)
            Pegel.verstaerke(&pcm, self.verstaerkung)
            if self.pausiert { return }
            if self.plan.count + self.vorrat.count > 25 {              // mehr als 5 s Rueckstand: aufholen
                let rest = (self.plan + self.vorrat).suffix(Ton.vorlauf)
                self.verwerfen()
                self.vorrat = Array(rest)
            }
            if self.vorrat.isEmpty { self.vorratSeit = t }
            self.vorrat.append(pcm)
            self.abgeben()
        }
    }

    func leeren() { q.async { self.verwerfen() } }

    /// Alles abbrechen, was gerade klingt.
    private func stille() {
        verwerfen()
        ansager?.stop()
        if maschine.isRunning {
            klang.stop()
            _ = FrnFang.versuche { self.klang.play() }
        }
    }

    private func verwerfen() {
        gen += 1
        vorrat = []
        plan = []
        loch = 0
        trocken = true
        neuerDurchgang = true
        rx.wert = -60
        if maschine.isRunning {
            sprache.stop()
            _ = FrnFang.versuche { self.sprache.play() }
        }
    }

    /// Etwas Vorrat gegen Ruckeln im Netz: am Anfang 3 Pakete (hoechstens 0,7 s warten), nach einer Luecke 2.
    private func abgeben() {
        if vorrat.isEmpty { return }
        if trocken {
            let (noetig, frist) = neuerDurchgang ? (Ton.vorlauf, 0.7) : (2, 0.25)
            if vorrat.count < noetig && jetzt() - vorratSeit < frist {
                let g = gen
                q.asyncAfter(deadline: .now() + 0.05) { if g == self.gen { self.abgeben() } }
                return
            }
            if !neuerDurchgang && jetzt() - leerSeit > 0.15 { loch += 1 }
            trocken = false
            neuerDurchgang = false
        }
        if !laeuft() {
            vorrat = []
            return
        }
        for p in vorrat { spiele(p) }
        vorrat = []
    }

    private func spiele(_ p: [Int16]) {
        let b = AVAudioPCMBuffer(pcmFormat: format8, frameCapacity: AVAudioFrameCount(p.count))!
        b.frameLength = b.frameCapacity
        for i in p.indices { b.floatChannelData![0][i] = Float(p[i]) / 32768 }
        if plan.isEmpty { rx.wert = Pegel.db(p) }
        plan.append(p)
        let g = gen
        sprache.scheduleBuffer(b, completionCallbackType: .dataRendered) { _ in self.q.async { self.gespielt(g) } }
    }

    private func gespielt(_ g: Int) {
        if g != gen || plan.isEmpty { return }
        plan.removeFirst()
        rx.wert = plan.first.map(Pegel.db) ?? -60
        if !plan.isEmpty { return }
        trocken = true
        leerSeit = jetzt()
        q.asyncAfter(deadline: .now() + 1.3) {
            if g != self.gen || !self.trocken || !self.vorrat.isEmpty || jetzt() - self.leerSeit < 1.25 { return }
            if self.loch > 0 { self.luecken(self.loch) }
            self.loch = 0
            self.neuerDurchgang = true
        }
    }

    // MARK: Signale und Ansagen
    func signal(_ muster: [Int], laut: Double, probe: Bool = false) {
        q.async {
            if !probe && !self.hoerbar { return }
            let w = Signale.werte(muster, laut: laut)
            guard !w.isEmpty, !self.pausiert, self.laeuft() else { return }
            let b = AVAudioPCMBuffer(pcmFormat: self.format16, frameCapacity: AVAudioFrameCount(w.count))!
            b.frameLength = b.frameCapacity
            for i in w.indices { b.floatChannelData![0][i] = w[i] }
            self.klang.scheduleBuffer(b, completionHandler: nil)
            if !self.dauer { self.stoppBald() }
        }
    }

    func ansage(_ stunde: Int, probe: Bool = false) {
        let unter = Texte.sprache == "de" ? "ansagen" : "ansagen/\(Texte.sprache)"
        guard let u = Bundle.main.url(forResource: String(format: "stunde_%02d", stunde), withExtension: "wav", subdirectory: unter) else { return }
        q.async {
            if !probe && !self.hoerbar { return }
            guard !self.pausiert, self.laeuft(), let p = try? AVAudioPlayer(contentsOf: u) else { return }
            self.ansager = p
            p.play()
            if !self.dauer { self.stoppBald() }
        }
    }

    // MARK: Sprechen
    var mikrofonErlaubt: Bool { AVAudioApplication.shared.recordPermission == .granted }

    private let sendeWunsch = Geteilt(false), sendetGerade = Geteilt(false)

    func sendenAus() { sendeWunsch.wert = false }

    /// begonnen und fertig kommen im Haupt-Faden, quittung wird dort aufgerufen (true = Startzeichen wird gespielt).
    func sendenEin(_ frn: Frn, verstaerkung: Double, quittung: @escaping () -> Bool, begonnen: @escaping () -> Void,
                   fertig: @escaping (String?, Int) -> Void) {
        sendeWunsch.wert = true
        if sendetGerade.wert { return }
        sendetGerade.wert = true
        testLauf.wert = 0
        leeren()
        let t = Thread {
            let (fehler, zuLaut) = self.senden(frn, verstaerkung, quittung, begonnen)
            self.tx.wert = -60
            self.sendetGerade.wert = false
            self.q.async { if !self.dauer { self.stoppBald() } }
            DispatchQueue.main.async { fertig(fehler, zuLaut) }
        }
        t.name = "FRN-Mikro"
        t.qualityOfService = .userInteractive
        t.start()
    }

    private func senden(_ frn: Frn, _ f: Double, _ quittung: @escaping () -> Bool, _ begonnen: @escaping () -> Void) -> (String?, Int) {
        guard q.sync(execute: { !pausiert && laeuft() }), let mik = Mikrofon.oeffne() else {
            return (Texte.t("Das Mikrofon lässt sich nicht öffnen."), 0)
        }
        defer { mik.zu() }
        var zuLaut = 0
        do {
            defer { if frn.laeuft { try? frn.sendenEnde() } }          // zuerst den Kanal wieder freigeben
            if !(try frn.sendenStart(warte: 3)) { return (Texte.t("Keine Sendeerlaubnis (spricht gerade jemand?)"), 0) }
            if !sendeWunsch.wert { return (nil, 0) }                   // Taste schon wieder losgelassen
            if DispatchQueue.main.sync(execute: quittung) { Thread.sleep(forTimeInterval: 0.2) }
            mik.verwerfen()                                            // alles vor dem Startzeichen
            DispatchQueue.main.async(execute: begonnen)
            let gsm = Gsm(), start = jetzt()
            var hoerbar = start
            while frn.laeuft {
                var pcm: [Int16] = []
                while pcm.count < Gsm.paketWerte && sendeWunsch.wert {  // in kleinen Stuecken, damit Loslassen sofort wirkt
                    let s = mik.lies(Gsm.paketWerte - pcm.count, warte: 0.05)
                    if s.contains(where: { $0 != 0 }) { hoerbar = jetzt() }
                    pcm += s
                    if jetzt() - hoerbar > 3 { return (Texte.t("Das Mikrofon liefert keinen Ton."), zuLaut) }
                }
                if pcm.isEmpty { break }
                pcm += [Int16](repeating: 0, count: Gsm.paketWerte - pcm.count)
                zuLaut += Pegel.verstaerke(&pcm, f)
                tx.wert = Pegel.db(pcm)
                try frn.sendeTon(gsm.kodiere(pcm))
                if !sendeWunsch.wert { break }
                if jetzt() - start > Double(Ton.sendezeitMax) { return (Texte.t("3 Minuten Sendezeit erreicht."), zuLaut) }
            }
            return (nil, zuLaut)
        } catch {
            return (Texte.t("Senden abgebrochen: ") + ((error as? FrnFehler)?.text ?? error.localizedDescription), zuLaut)
        }
    }

    // MARK: Mikrofon testen
    private let testLauf = Geteilt(0)

    func testAn() {
        if testLauf.wert != 0 || sendetGerade.wert || !mikrofonErlaubt { return }
        let nr = Int.random(in: 1...Int.max)
        testLauf.wert = nr
        let t = Thread {
            defer {
                if !self.sendetGerade.wert { self.tx.wert = -60 }
                self.q.async { if !self.dauer { self.stoppBald() } }
            }
            guard self.q.sync(execute: { !self.pausiert && self.laeuft() }), let mik = Mikrofon.oeffne() else { return }
            while self.testLauf.wert == nr {
                var p = mik.lies(800, warte: 0.2)
                Pegel.verstaerke(&p, Double(self.einst.zahl("mikro", 2)))
                self.tx.wert = Pegel.db(p)
            }
            mik.zu()
        }
        t.start()
    }

    func testAus() { testLauf.wert = 0 }
}
