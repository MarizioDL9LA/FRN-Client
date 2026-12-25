/*
 * GSM 06.10 (RPE-LTP) in der Packung WAV49, in Swift uebertragen aus libgsm.
 *
 * Copyright 1992, 1993, 1994 by Jutta Degener and Carsten Bormann,
 * Technische Universitaet Berlin
 *
 * Permission to use, copy, modify, and distribute this software for any purpose
 * with or without fee is hereby granted, provided that this notice is not removed
 * and that neither the authors nor the Technische Universitaet Berlin are deemed
 * to have made any representations as to the suitability of this software for any
 * purpose nor are held responsible for any defects of this software. THERE IS
 * ABSOLUTELY NO WARRANTY FOR THIS SOFTWARE.
 *
 * Swift-Fassung: Marizio, DL9LA. Rechnet bitgenau wie das Original.
 *
 * Ein FRN-Tonpaket: 325 Byte = 5 Bloecke zu 65 Byte = 10 Rahmen zu 160 Werten = 200 ms.
 */
final class Gsm {
    static let paketBytes = 325, paketWerte = 1600

    private static let NRFAC = [29128, 26215, 23832, 21846, 20165, 18725, 17476, 16384]
    private static let FAC = [18431, 20479, 22527, 24575, 26623, 28671, 30719, 32767]
    private static let DLB = [6554, 16384, 26214, 32767]
    private static let QLB = [3277, 11469, 21299, 32767]
    private static let A = [20480, 20480, 20480, 20480, 13964, 15360, 8534, 9036]
    private static let B = [0, 0, 2048, -2560, 94, -1792, -341, -1144]
    private static let MIC = [-32, -32, -16, -16, -8, -8, -4, -4]
    private static let MAC = [31, 31, 15, 15, 7, 7, 3, 3]
    private static let INVA = [13107, 13107, 13107, 13107, 19223, 17476, 31454, 29708]
    private static let LAR_BITS = [6, 6, 5, 5, 4, 4, 3, 3]

    // Zustand (je Richtung ein eigenes Gsm-Objekt)
    private var dp0 = [Int](repeating: 0, count: 280), e = [Int](repeating: 0, count: 50)
    private var u = [Int](repeating: 0, count: 8), v = [Int](repeating: 0, count: 9)
    private var larpp = [[Int]](repeating: [Int](repeating: 0, count: 8), count: 2)
    private var z1 = 0, lz2 = 0, mp = 0, j = 0, nrp = 40, msr = 0

    // Parameter eines Rahmens
    private var larc = [Int](repeating: 0, count: 8), nc = [Int](repeating: 0, count: 4), bc = [Int](repeating: 0, count: 4)
    private var mc = [Int](repeating: 0, count: 4), xmaxc = [Int](repeating: 0, count: 4), xmc = [Int](repeating: 0, count: 52)
    private var expo = 0, mant = 0

    // Zwischenspeicher
    private var wt = [Int](repeating: 0, count: 160), erp = [Int](repeating: 0, count: 40), xmp = [Int](repeating: 0, count: 13)
    private var larp = [Int](repeating: 0, count: 8), so = [Int](repeating: 0, count: 160), x = [Int](repeating: 0, count: 40)
    private var xm = [Int](repeating: 0, count: 13), acf = [Int](repeating: 0, count: 9)
    private var pp = [Int](repeating: 0, count: 9), kk = [Int](repeating: 0, count: 9), wl = [Int](repeating: 0, count: 40)

    // MARK: Pakete
    /// WAV49: alle Felder hintereinander, niederwertigstes Bit zuerst.
    private struct Bits {
        var d: [UInt8]
        var pos = 0

        mutating func lies(_ n: Int) -> Int {
            var w = 0
            for i in 0..<n {
                w |= Int((d[pos >> 3] >> UInt8(pos & 7)) & 1) << i
                pos += 1
            }
            return w
        }

        mutating func schreibe(_ w: Int, _ n: Int) {
            for i in 0..<n {
                d[pos >> 3] |= UInt8((w >> i) & 1) << UInt8(pos & 7)
                pos += 1
            }
        }
    }

    func dekodiere(_ daten: [UInt8]) -> [Int16] {
        var aus = [Int16](repeating: 0, count: Gsm.paketWerte)
        guard daten.count == Gsm.paketBytes else { return aus }
        var bits = Bits(d: daten)
        for r in 0..<10 {                               // 5 Bloecke zu genau 65 Byte = 2 Rahmen zu 260 Bit
            for i in 0..<8 { larc[i] = bits.lies(Gsm.LAR_BITS[i]) }
            for k in 0..<4 {
                nc[k] = bits.lies(7)
                bc[k] = bits.lies(2)
                mc[k] = bits.lies(2)
                xmaxc[k] = bits.lies(6)
                for i in 0..<13 { xmc[k * 13 + i] = bits.lies(3) }
            }
            dekoder(&aus, r * 160)
        }
        return aus
    }

    func kodiere(_ pcm: [Int16]) -> [UInt8] {
        var bits = Bits(d: [UInt8](repeating: 0, count: Gsm.paketBytes))
        for r in 0..<10 {
            enkoder(pcm, r * 160)
            for i in 0..<8 { bits.schreibe(larc[i], Gsm.LAR_BITS[i]) }
            for k in 0..<4 {
                bits.schreibe(nc[k], 7)
                bits.schreibe(bc[k], 2)
                bits.schreibe(mc[k], 2)
                bits.schreibe(xmaxc[k], 6)
                for i in 0..<13 { bits.schreibe(xmc[k * 13 + i], 3) }
            }
        }
        return bits.d
    }

    // MARK: Festkomma-Rechnen
    private func kurz(_ x: Int) -> Int { Int(Int16(truncatingIfNeeded: x)) }

    private func sat(_ x: Int) -> Int { x < -32768 ? -32768 : x > 32767 ? 32767 : x }

    private func multR(_ a: Int, _ b: Int) -> Int {
        a == -32768 && b == -32768 ? 32767 : (a * b + 16384) >> 15
    }

    private func betrag(_ a: Int) -> Int { a < 0 ? (a == -32768 ? 32767 : -a) : a }

    private func lAdd(_ a: Int, _ b: Int) -> Int { min(Int(Int32.max), max(Int(Int32.min), a + b)) }

    private func norm(_ a: Int) -> Int {
        var b = Int32(truncatingIfNeeded: a)
        if b < 0 {
            if b <= -1073741824 { return 0 }
            b = ~b
        }
        return b.leadingZeroBitCount - 1
    }

    private func div(_ zaehler: Int, _ nenner: Int) -> Int {
        if zaehler == 0 { return 0 }
        var num = zaehler, d = 0
        for _ in 0..<15 {
            d <<= 1
            num <<= 1
            if num >= nenner {
                num -= nenner
                d += 1
            }
        }
        return d
    }

    // MARK: Dekoder
    private func dekoder(_ aus: inout [Int16], _ ab: Int) {
        for k in 0..<4 {
            expMant(xmaxc[k])
            invQuant(k * 13)
            for i in 0..<40 { erp[i] = 0 }
            for i in 0..<13 { erp[mc[k] + 3 * i] = xmp[i] }
            let nr = nc[k] < 40 || nc[k] > 120 ? nrp : nc[k]
            nrp = nr
            let brp = Gsm.QLB[bc[k]]
            for i in 0..<40 { dp0[120 + i] = sat(erp[i] + multR(brp, dp0[120 + i - nr])) }
            for i in 0..<40 { wt[k * 40 + i] = dp0[120 + i] }
            for i in 0..<120 { dp0[i] = dp0[40 + i] }
        }
        let (alt, neu) = larWechsel()
        for (a, von, bis) in [(0, 0, 13), (1, 13, 27), (2, 27, 40), (3, 40, 160)] {
            koeff(a, alt, neu)
            synthese(von, bis, &aus, ab)
        }
        var m = msr
        for k in 0..<160 {
            m = sat(Int(aus[ab + k]) + multR(m, 28180))
            aus[ab + k] = Int16(truncatingIfNeeded: sat(m + m) & ~7)
        }
        msr = m
    }

    private func synthese(_ von: Int, _ bis: Int, _ aus: inout [Int16], _ ab: Int) {
        for k in von..<bis {
            var sri = wt[k]
            for i in stride(from: 7, through: 0, by: -1) {
                sri = sat(sri - multR(larp[i], v[i]))
                v[i + 1] = sat(v[i] + multR(larp[i], sri))
            }
            v[0] = sri
            aus[ab + k] = Int16(sri)
        }
    }

    // MARK: gemeinsame Teile
    /// Neue LAR dekodieren und merken; liefert die des vorigen und des jetzigen Rahmens.
    private func larWechsel() -> (alt: [Int], neu: [Int]) {
        for i in 0..<8 {
            var t = kurz((larc[i] + Gsm.MIC[i]) << 10)
            t = multR(Gsm.INVA[i], sat(t - (Gsm.B[i] << 1)))
            larpp[j][i] = sat(t + t)
        }
        let neu = larpp[j]
        j ^= 1
        return (larpp[j], neu)
    }

    private func koeff(_ abschnitt: Int, _ alt: [Int], _ neu: [Int]) {
        for i in 0..<8 {
            let l: Int
            switch abschnitt {
            case 0: l = sat(sat((alt[i] >> 2) + (neu[i] >> 2)) + (alt[i] >> 1))
            case 1: l = sat((alt[i] >> 1) + (neu[i] >> 1))
            case 2: l = sat(sat((alt[i] >> 2) + (neu[i] >> 2)) + (neu[i] >> 1))
            default: l = neu[i]
            }
            var t = betrag(l)
            t = t < 11059 ? t << 1 : t < 20070 ? t + 11059 : sat((t >> 2) + 26112)
            larp[i] = l < 0 ? -t : t
        }
    }

    private func expMant(_ w: Int) {
        var ex = w > 15 ? (w >> 3) - 1 : 0
        var ma = w - (ex << 3)
        if ma == 0 {
            ex = -4
            ma = 7
        } else {
            while ma <= 7 {
                ma = ma << 1 | 1
                ex -= 1
            }
            ma -= 8
        }
        expo = ex
        mant = ma
    }

    private func invQuant(_ ab: Int) {
        let t1 = Gsm.FAC[mant], t2 = 6 - expo, t3 = t2 >= 1 ? 1 << (t2 - 1) : 0
        for i in 0..<13 {
            let t = ((xmc[ab + i] << 1) - 7) << 12
            xmp[i] = sat(multR(t1, t) + t3) >> t2
        }
    }

    // MARK: Enkoder
    private func enkoder(_ pcm: [Int16], _ ab: Int) {
        vorverarbeitung(pcm, ab)
        autokorrelation()
        reflexion()
        for i in 0..<8 {                                // LAR bilden und quantisieren
            let r = larc[i]
            var t = betrag(r)
            t = t < 22118 ? t >> 1 : t < 31130 ? t - 11059 : (t - 26112) << 2
            let l = r < 0 ? -t : t
            t = sat(sat(((Gsm.A[i] * l) >> 15) + Gsm.B[i]) + 256) >> 9
            larc[i] = t > Gsm.MAC[i] ? Gsm.MAC[i] - Gsm.MIC[i] : t < Gsm.MIC[i] ? 0 : t - Gsm.MIC[i]
        }
        let (alt, neu) = larWechsel()
        for (a, von, bis) in [(0, 0, 13), (1, 13, 27), (2, 27, 40), (3, 40, 160)] {
            koeff(a, alt, neu)
            analyse(von, bis)
        }
        for k in 0..<4 {
            let d = k * 40, dp = 120 + d
            langzeit(k, d, dp)
            let g = Gsm.QLB[bc[k]]
            for i in 0..<40 {
                dp0[dp + i] = multR(g, dp0[dp + i - nc[k]])
                e[5 + i] = sat(so[d + i] - dp0[dp + i])
            }
            rpe(k)
            for i in 0..<40 { dp0[dp + i] = sat(e[5 + i] + dp0[dp + i]) }
        }
        for i in 0..<120 { dp0[i] = dp0[160 + i] }
    }

    private func vorverarbeitung(_ s: [Int16], _ ab: Int) {
        for k in 0..<160 {
            let w = (Int(s[ab + k]) >> 3) << 2
            let s1 = kurz(w - z1)
            z1 = w
            let msp = lz2 >> 15, lsp = lz2 - (msp << 15)
            let ls2 = (s1 << 15) + multR(lsp, 32735)
            lz2 = lAdd(msp * 32735, ls2)
            let t = lAdd(lz2, 16384)
            let p = multR(mp, -28180)
            mp = t >> 15
            so[k] = sat(mp + p)
        }
    }

    private func autokorrelation() {
        var smax = 0
        for k in 0..<160 { smax = max(smax, betrag(so[k])) }
        let skal = smax == 0 ? 0 : 4 - norm(smax << 16)
        if skal > 0 { for k in 0..<160 { so[k] = multR(so[k], 16384 >> (skal - 1)) } }
        for k in 0...8 {
            var summe = 0
            for i in k..<160 { summe += so[i] * so[i - k] }
            acf[k] = summe << 1
        }
        if skal > 0 { for k in 0..<160 { so[k] = kurz(so[k] << skal) } }
    }

    private func reflexion() {
        for i in 0..<8 { larc[i] = 0 }
        if acf[0] == 0 { return }
        var t = norm(acf[0])
        for i in 0...8 {
            pp[i] = (acf[i] << t) >> 16
            kk[i] = pp[i]
        }
        for n in 1...8 {
            t = betrag(pp[1])
            if pp[0] < t { return }
            var r = div(t, pp[0])
            if pp[1] > 0 { r = -r }
            larc[n - 1] = r
            if n == 8 { return }
            pp[0] = sat(pp[0] + multR(pp[1], r))
            for m in 1...(8 - n) {
                let q = pp[m + 1]
                pp[m] = sat(q + multR(kk[m], r))
                kk[m] = sat(kk[m] + multR(q, r))
            }
        }
    }

    private func analyse(_ von: Int, _ bis: Int) {
        for k in von..<bis {
            var di = so[k], sav = di
            for i in 0..<8 {
                let ui = u[i], rpi = larp[i]
                u[i] = sav
                sav = sat(ui + multR(rpi, di))
                di = sat(di + multR(rpi, ui))
            }
            so[k] = di
        }
    }

    private func langzeit(_ k: Int, _ d: Int, _ dp: Int) {
        var dmax = 0
        for i in 0..<40 { dmax = max(dmax, betrag(so[d + i])) }
        var t = dmax == 0 ? 0 : norm(dmax << 16)
        let skal = dmax == 0 || t > 6 ? 0 : 6 - t
        for i in 0..<40 { wl[i] = so[d + i] >> skal }
        var lmax = 0, n = 40
        for l in 40...120 {
            var s = 0
            for i in 0..<40 { s += wl[i] * dp0[dp + i - l] }
            if s > lmax {
                lmax = s
                n = l
            }
        }
        nc[k] = n
        lmax = (lmax << 1) >> (6 - skal)
        var kraft = 0
        for i in 0..<40 {
            let w = dp0[dp + i - n] >> 3
            kraft += w * w
        }
        kraft <<= 1
        if lmax <= 0 {
            bc[k] = 0
            return
        }
        if lmax >= kraft {
            bc[k] = 3
            return
        }
        t = norm(kraft)
        let r = kurz((lmax << t) >> 16), s = kurz((kraft << t) >> 16)
        var b = 0
        while b <= 2 && r > ((s * Gsm.DLB[b]) >> 15) { b += 1 }
        bc[k] = b
    }

    private func rpe(_ k: Int) {
        for i in 0..<40 {                               // Gewichtungsfilter
            var l = 4096 - 134 * (e[i] + e[i + 10]) - 374 * (e[i + 1] + e[i + 9])
            l += 2054 * (e[i + 3] + e[i + 7]) + 5741 * (e[i + 4] + e[i + 6]) + 8192 * e[i + 5]
            x[i] = sat(l >> 13)
        }
        var em = 0, m = 0
        for g in 0..<4 {                                // bestes Raster suchen
            var l = 0
            for i in 0..<13 {
                let w = x[g + 3 * i] >> 2
                l += w * w
            }
            l <<= 1
            if l > em {
                em = l
                m = g
            }
        }
        mc[k] = m
        var xmax = 0
        for i in 0..<13 {
            xm[i] = x[m + 3 * i]
            xmax = max(xmax, betrag(xm[i]))
        }
        var ex = 0, t = xmax >> 9
        for _ in 0..<6 where t > 0 {
            ex += 1
            t >>= 1
        }
        xmaxc[k] = sat((xmax >> (ex + 5)) + (ex << 3))
        expMant(xmaxc[k])
        let t1 = 6 - expo, t2 = Gsm.NRFAC[mant]
        for i in 0..<13 { xmc[k * 13 + i] = (((kurz(xm[i] << t1) * t2) >> 15) >> 12) + 4 }
        invQuant(k * 13)
        for i in 0..<40 { e[5 + i] = 0 }
        for i in 0..<13 { e[5 + m + 3 * i] = xmp[i] }
    }
}
