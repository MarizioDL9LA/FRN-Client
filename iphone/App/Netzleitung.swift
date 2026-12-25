import Foundation
import Network

/// Leitung zum Server ueber Apples Network-Framework (WLAN und Mobilfunk, IPv4 und IPv6).
final class Netzleitung: Leitung {
    private var v: NWConnection?
    private let q = DispatchQueue(label: "FRN-Netz", qos: .userInitiated)
    private let s = NSCondition()
    // geschuetzt durch s
    private var bereit = false, ende = false
    private var fehler: FrnFehler?
    private var daten: [UInt8] = []

    private func unter<T>(_ was: () throws -> T) rethrows -> T {
        s.lock()
        defer { s.unlock() }
        return try was()
    }

    func oeffne(_ host: String, _ port: Int, warte: Double) throws {
        guard !host.isEmpty, let p = NWEndpoint.Port(rawValue: UInt16(clamping: port)) else {
            throw FrnFehler(text: Texte.t("Adresse ungültig"))
        }
        let tcp = NWProtocolTCP.Options()
        tcp.noDelay = true
        tcp.connectionTimeout = Int(warte)
        let c = NWConnection(host: NWEndpoint.Host(host), port: p, using: NWParameters(tls: nil, tcp: tcp))
        c.stateUpdateHandler = { [weak self] z in self?.neuerStand(z) }
        c.viabilityUpdateHandler = { [weak self] ok in self?.netz(ok) }
        unter { v = c }
        c.start(queue: q)
        try unter {
            let bis = Date(timeIntervalSinceNow: warte)
            while !bereit && fehler == nil && s.wait(until: bis) {}
            if let f = fehler { throw f }
            if !bereit { throw FrnFehler(text: Texte.t("Server antwortet nicht"), art: .zeit) }
        }
        hole()
    }

    private func neuerStand(_ z: NWConnection.State) {
        switch z {
        case .ready: unter { bereit = true; s.broadcast() }
        case .waiting(let f):                                   // vor dem Verbinden: gleich melden statt still zu warten
            if case .dns = f { abbruch(Texte.t("Server nicht gefunden (Internet da?)")) } else { abbruch(Netzleitung.grund(f)) }
        case .failed(let f):
            if case .dns = f { abbruch(Texte.t("Server nicht gefunden (Internet da?)")) } else { abbruch(Netzleitung.grund(f)) }
        case .cancelled: abbruch(Texte.t("Verbindung beendet."))
        default: break
        }
    }

    private static func grund(_ f: NWError) -> String {
        if case .posix(let p) = f {
            switch p {
            case .ETIMEDOUT, .ECONNREFUSED, .EHOSTUNREACH: return Texte.t("Server antwortet nicht")
            case .ENETDOWN, .ENETUNREACH: return Texte.t("Keine Internetverbindung")
            default: break
            }
        }
        return Texte.t("Keine Internetverbindung") + " (\(f.debugDescription))"
    }

    private var netzNr = 0                                      // nur in q

    /// Wechsel zwischen WLAN und Mobilfunk: Die alte Verbindung traegt dann nicht mehr. 4 s Geduld, dann neu.
    private func netz(_ ok: Bool) {
        netzNr += 1
        let nr = netzNr
        if ok || !unter({ bereit }) { return }
        q.asyncAfter(deadline: .now() + 4) { [weak self] in
            if self?.netzNr == nr { self?.abbruch(Texte.t("Keine Internetverbindung")) }
        }
    }

    private func abbruch(_ text: String) {
        unter {
            if fehler == nil { fehler = FrnFehler(text: text) }
            s.broadcast()
        }
    }

    private func hole() {
        v?.receive(minimumIncompleteLength: 1, maximumLength: 65536) { [weak self] d, _, fertig, f in
            guard let ich = self else { return }
            ich.unter {
                if let d = d { ich.daten += d }
                if fertig { ich.ende = true }
                ich.s.broadcast()
            }
            if let f = f { ich.abbruch(Netzleitung.grund(f)) } else if !fertig { ich.hole() }
        }
    }

    func lies(warte: Double) throws -> [UInt8] {
        try unter {
            let bis = Date(timeIntervalSinceNow: warte)
            while daten.isEmpty && !ende && fehler == nil {
                if !s.wait(until: bis) { throw FrnFehler(text: Texte.t("Server antwortet nicht"), art: .zeit) }
            }
            if daten.isEmpty, !ende, let f = fehler { throw f }
            defer { daten = [] }
            return daten
        }
    }

    func schreibe(_ b: [UInt8]) throws {
        let c = try unter { () -> NWConnection? in
            if let f = fehler { throw f }
            return v
        }
        c?.send(content: Data(b), completion: .contentProcessed { [weak self] f in
            if let f = f { self?.abbruch(Netzleitung.grund(f)) }
        })
    }

    func sendeEnde() {
        unter { v }?.send(content: nil, contentContext: .finalMessage, isComplete: true, completion: .idempotent)
    }

    func zu() { unter { v }?.cancel() }
}
