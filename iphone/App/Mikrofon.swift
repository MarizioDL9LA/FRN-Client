import AVFoundation

/// Aufnahme, umgerechnet auf 8000 Hz mono. Eigene AVAudioEngine, damit der Empfang davon unberuehrt bleibt und das
/// Mikrofon wirklich nur beim Sprechen offen ist.
final class Mikrofon {
    private let maschine = AVAudioEngine()
    private let neues = NSCondition()
    private var werte: [Int16] = []
    private var pruefton: Thread?

    static func oeffne() -> Mikrofon? {
        let m = Mikrofon()
        #if targetEnvironment(simulator)
        if UserDefaults.standard.bool(forKey: "pruefton") {            // der Simulator bei GitHub hat kein Mikrofon
            m.starteTon()
            return m
        }
        #endif
        return m.starte() ? m : nil
    }

    private func starte() -> Bool {
        let ein = maschine.inputNode, vom = ein.outputFormat(forBus: 0)
        guard vom.sampleRate > 0, vom.channelCount > 0,
              let nach = AVAudioFormat(commonFormat: .pcmFormatInt16, sampleRate: 8000, channels: 1, interleaved: true),
              let w = AVAudioConverter(from: vom, to: nach) else { return false }
        w.downmix = true
        let fehler = FrnFang.versuche {
            ein.installTap(onBus: 0, bufferSize: 1024, format: vom) { [weak self] b, _ in
                let platz = AVAudioFrameCount(Double(b.frameLength) * 8000 / vom.sampleRate) + 32
                guard let aus = AVAudioPCMBuffer(pcmFormat: nach, frameCapacity: platz) else { return }
                var gegeben = false
                w.convert(to: aus, error: nil) { _, stand in
                    stand.pointee = gegeben ? .noDataNow : .haveData
                    defer { gegeben = true }
                    return gegeben ? nil : b
                }
                self?.dazu(Array(UnsafeBufferPointer(start: aus.int16ChannelData![0], count: Int(aus.frameLength))))
            }
        }
        if fehler != nil { return false }
        maschine.prepare()
        do { try maschine.start() } catch {
            zu()
            return false
        }
        return true
    }

    private func dazu(_ w: [Int16]) {
        neues.lock()
        werte += w
        neues.signal()
        neues.unlock()
    }

    func lies(_ n: Int, warte: Double) -> [Int16] {
        neues.lock()
        defer { neues.unlock() }
        if werte.isEmpty { neues.wait(until: Date(timeIntervalSinceNow: warte)) }
        let s = Array(werte.prefix(n))
        werte.removeFirst(s.count)
        return s
    }

    func verwerfen() {
        neues.lock()
        werte = []
        neues.unlock()
    }

    func zu() {
        if let p = pruefton { return p.cancel() }
        maschine.inputNode.removeTap(onBus: 0)
        maschine.stop()
    }

    #if targetEnvironment(simulator)
    private func starteTon() {
        let t = Thread { [weak self] in
            let block = (0..<800).map { (i: Int) -> Int16 in Int16(6000 * sin(Double(i) * 0.11 * Double.pi)) }    // 440 Hz
            while !Thread.current.isCancelled {
                self?.dazu(block)
                Thread.sleep(forTimeInterval: 0.1)
            }
        }
        pruefton = t
        t.start()
    }
    #endif
}
