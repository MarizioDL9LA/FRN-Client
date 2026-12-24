package de.dl9la.frn;

/*
 * GSM 06.10 (RPE-LTP) in der Packung WAV49, in Java uebertragen aus libgsm.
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
 * Java-Fassung: Marizio, DL9LA. Rechnet bitgenau wie das Original.
 *
 * Ein FRN-Tonpaket: 325 Byte = 5 Bloecke zu 65 Byte = 10 Rahmen zu 160 Werten = 200 ms.
 */
final class Gsm {
    static final int PAKET_BYTES = 325, PAKET_WERTE = 1600;

    private static final int[] NRFAC = {29128, 26215, 23832, 21846, 20165, 18725, 17476, 16384};
    private static final int[] FAC = {18431, 20479, 22527, 24575, 26623, 28671, 30719, 32767};
    private static final int[] DLB = {6554, 16384, 26214, 32767};
    private static final int[] QLB = {3277, 11469, 21299, 32767};
    private static final int[] A = {20480, 20480, 20480, 20480, 13964, 15360, 8534, 9036};
    private static final int[] B = {0, 0, 2048, -2560, 94, -1792, -341, -1144};
    private static final int[] MIC = {-32, -32, -16, -16, -8, -8, -4, -4};
    private static final int[] MAC = {31, 31, 15, 15, 7, 7, 3, 3};
    private static final int[] INVA = {13107, 13107, 13107, 13107, 19223, 17476, 31454, 29708};
    private static final int[] LAR_BITS = {6, 6, 5, 5, 4, 4, 3, 3};

    // Zustand (je Richtung ein eigenes Gsm-Objekt)
    private final int[] dp0 = new int[280], e = new int[50], u = new int[8], v = new int[9];
    private final int[][] larpp = new int[2][8];
    private int z1, lz2, mp, j, nrp = 40, msr;

    // Parameter eines Rahmens
    private final int[] larc = new int[8], nc = new int[4], bc = new int[4], mc = new int[4],
            xmaxc = new int[4], xmc = new int[52];
    private int expo, mant;

    // ------------------------------------------------------------ Pakete
    short[] dekodiere(byte[] daten) {
        short[] aus = new short[PAKET_WERTE];
        for (int b = 0; b < 5; b++) {
            Bits bits = new Bits(daten, b * 65);
            for (int r = 0; r < 2; r++) {
                for (int i = 0; i < 8; i++) larc[i] = bits.lies(LAR_BITS[i]);
                for (int k = 0; k < 4; k++) {
                    nc[k] = bits.lies(7);
                    bc[k] = bits.lies(2);
                    mc[k] = bits.lies(2);
                    xmaxc[k] = bits.lies(6);
                    for (int i = 0; i < 13; i++) xmc[k * 13 + i] = bits.lies(3);
                }
                dekoder(aus, (b * 2 + r) * 160);
            }
        }
        return aus;
    }

    byte[] kodiere(short[] pcm) {
        byte[] aus = new byte[PAKET_BYTES];
        for (int b = 0; b < 5; b++) {
            Bits bits = new Bits(aus, b * 65);
            for (int r = 0; r < 2; r++) {
                enkoder(pcm, (b * 2 + r) * 160);
                for (int i = 0; i < 8; i++) bits.schreibe(larc[i], LAR_BITS[i]);
                for (int k = 0; k < 4; k++) {
                    bits.schreibe(nc[k], 7);
                    bits.schreibe(bc[k], 2);
                    bits.schreibe(mc[k], 2);
                    bits.schreibe(xmaxc[k], 6);
                    for (int i = 0; i < 13; i++) bits.schreibe(xmc[k * 13 + i], 3);
                }
            }
        }
        return aus;
    }

    /** WAV49: alle Felder hintereinander, niederwertigstes Bit zuerst. */
    private static final class Bits {
        final byte[] d;
        int pos;

        Bits(byte[] d, int ab) {
            this.d = d;
            pos = ab * 8;
        }

        int lies(int n) {
            int w = 0;
            for (int i = 0; i < n; i++, pos++) w |= ((d[pos >> 3] >> (pos & 7)) & 1) << i;
            return w;
        }

        void schreibe(int w, int n) {
            for (int i = 0; i < n; i++, pos++) d[pos >> 3] |= ((w >> i) & 1) << (pos & 7);
        }
    }

    // ------------------------------------------------------------ Festkomma-Rechnen
    private static int sat(int x) {
        return x < -32768 ? -32768 : x > 32767 ? 32767 : x;
    }

    private static int multR(int a, int b) {
        if (a == -32768 && b == -32768) return 32767;
        return (a * b + 16384) >> 15;
    }

    private static int abs(int a) {
        return a < 0 ? (a == -32768 ? 32767 : -a) : a;
    }

    private static int lAdd(int a, int b) {
        long s = (long) a + b;
        return s > Integer.MAX_VALUE ? Integer.MAX_VALUE : s < Integer.MIN_VALUE ? Integer.MIN_VALUE : (int) s;
    }

    private static int norm(int a) {
        if (a < 0) {
            if (a <= -1073741824) return 0;
            a = ~a;
        }
        return Integer.numberOfLeadingZeros(a) - 1;
    }

    private static int div(int num, int denum) {
        if (num == 0) return 0;
        int d = 0;
        for (int k = 0; k < 15; k++) {
            d <<= 1;
            num <<= 1;
            if (num >= denum) {
                num -= denum;
                d++;
            }
        }
        return d;
    }

    // ------------------------------------------------------------ Dekoder
    private final int[] wt = new int[160], erp = new int[40], xmp = new int[13], larp = new int[8];

    private void dekoder(short[] aus, int ab) {
        for (int k = 0; k < 4; k++) {
            expMant(xmaxc[k]);
            invQuant(k * 13);
            gitter(mc[k], erp, 0);
            int nr = nc[k] < 40 || nc[k] > 120 ? nrp : nc[k];
            nrp = nr;
            int brp = QLB[bc[k]];
            for (int i = 0; i < 40; i++) dp0[120 + i] = sat(erp[i] + multR(brp, dp0[120 + i - nr]));
            System.arraycopy(dp0, 120, wt, k * 40, 40);
            System.arraycopy(dp0, 40, dp0, 0, 120);
        }
        int[] neu = larpp[j], alt = larpp[j ^= 1];
        larDekodieren(neu);
        synthese(koeff(0, alt, neu), 0, 13, aus, ab);
        synthese(koeff(1, alt, neu), 13, 27, aus, ab);
        synthese(koeff(2, alt, neu), 27, 40, aus, ab);
        synthese(koeff(3, alt, neu), 40, 160, aus, ab);
        int m = msr;
        for (int k = 0; k < 160; k++) {
            m = sat(aus[ab + k] + multR(m, 28180));
            aus[ab + k] = (short) (sat(m + m) & 0xFFF8);
        }
        msr = m;
    }

    private void synthese(int[] rrp, int von, int bis, short[] aus, int ab) {
        for (int k = von; k < bis; k++) {
            int sri = wt[k];
            for (int i = 7; i >= 0; i--) {
                sri = sat(sri - multR(rrp[i], v[i]));
                v[i + 1] = sat(v[i] + multR(rrp[i], sri));
            }
            v[0] = sri;
            aus[ab + k] = (short) sri;
        }
    }

    // ------------------------------------------------------------ gemeinsame Teile
    private void larDekodieren(int[] ziel) {
        for (int i = 0; i < 8; i++) {
            int t = (short) ((larc[i] + MIC[i]) << 10);
            t = multR(INVA[i], sat(t - (B[i] << 1)));
            ziel[i] = sat(t + t);
        }
    }

    private int[] koeff(int abschnitt, int[] alt, int[] neu) {
        for (int i = 0; i < 8; i++) {
            int l;
            switch (abschnitt) {
                case 0: l = sat(sat((alt[i] >> 2) + (neu[i] >> 2)) + (alt[i] >> 1)); break;
                case 1: l = sat((alt[i] >> 1) + (neu[i] >> 1)); break;
                case 2: l = sat(sat((alt[i] >> 2) + (neu[i] >> 2)) + (neu[i] >> 1)); break;
                default: l = neu[i];
            }
            int t = abs(l);
            t = t < 11059 ? t << 1 : t < 20070 ? t + 11059 : sat((t >> 2) + 26112);
            larp[i] = l < 0 ? -t : t;
        }
        return larp;
    }

    private void expMant(int x) {
        int ex = x > 15 ? (x >> 3) - 1 : 0;
        int ma = x - (ex << 3);
        if (ma == 0) {
            ex = -4;
            ma = 7;
        } else {
            while (ma <= 7) {
                ma = ma << 1 | 1;
                ex--;
            }
            ma -= 8;
        }
        expo = ex;
        mant = ma;
    }

    private void invQuant(int ab) {
        int t1 = FAC[mant], t2 = 6 - expo, t3 = t2 >= 1 ? 1 << (t2 - 1) : 0;
        for (int i = 0; i < 13; i++) {
            int t = ((xmc[ab + i] << 1) - 7) << 12;
            xmp[i] = sat(multR(t1, t) + t3) >> t2;
        }
    }

    private void gitter(int m, int[] ziel, int ab) {
        for (int i = 0; i < 40; i++) ziel[ab + i] = 0;
        for (int i = 0; i < 13; i++) ziel[ab + m + 3 * i] = xmp[i];
    }

    // ------------------------------------------------------------ Enkoder
    private final int[] so = new int[160], x = new int[40], xm = new int[13], acf = new int[9];

    private void enkoder(short[] pcm, int ab) {
        vorverarbeitung(pcm, ab);
        autokorrelation();
        reflexion();
        for (int i = 0; i < 8; i++) {                       // LAR bilden und quantisieren
            int r = larc[i], t = abs(r);
            t = t < 22118 ? t >> 1 : t < 31130 ? t - 11059 : (t - 26112) << 2;
            int l = r < 0 ? -t : t;
            t = sat(sat(((A[i] * l) >> 15) + B[i]) + 256) >> 9;
            larc[i] = t > MAC[i] ? MAC[i] - MIC[i] : t < MIC[i] ? 0 : t - MIC[i];
        }
        int[] neu = larpp[j], alt = larpp[j ^= 1];
        larDekodieren(neu);
        analyse(koeff(0, alt, neu), 0, 13);
        analyse(koeff(1, alt, neu), 13, 27);
        analyse(koeff(2, alt, neu), 27, 40);
        analyse(koeff(3, alt, neu), 40, 160);
        for (int k = 0; k < 4; k++) {
            int d = k * 40, dp = 120 + d;
            langzeit(k, d, dp);
            int g = QLB[bc[k]];
            for (int i = 0; i < 40; i++) {
                dp0[dp + i] = multR(g, dp0[dp + i - nc[k]]);
                e[5 + i] = sat(so[d + i] - dp0[dp + i]);
            }
            rpe(k);
            for (int i = 0; i < 40; i++) dp0[dp + i] = sat(e[5 + i] + dp0[dp + i]);
        }
        System.arraycopy(dp0, 160, dp0, 0, 120);
    }

    private void vorverarbeitung(short[] s, int ab) {
        for (int k = 0; k < 160; k++) {
            int w = (s[ab + k] >> 3) << 2;
            int s1 = (short) (w - z1);
            z1 = w;
            int msp = lz2 >> 15, lsp = lz2 - (msp << 15);
            int ls2 = (s1 << 15) + multR(lsp, 32735);
            lz2 = lAdd(msp * 32735, ls2);
            int t = lAdd(lz2, 16384);
            int p = multR(mp, -28180);
            mp = t >> 15;
            so[k] = sat(mp + p);
        }
    }

    private void autokorrelation() {
        int smax = 0;
        for (int k = 0; k < 160; k++) smax = Math.max(smax, abs(so[k]));
        int skal = smax == 0 ? 0 : 4 - norm(smax << 16);
        if (skal > 0) for (int k = 0; k < 160; k++) so[k] = multR(so[k], 16384 >> (skal - 1));
        for (int k = 0; k <= 8; k++) {
            int summe = 0;
            for (int i = k; i < 160; i++) summe += so[i] * so[i - k];
            acf[k] = summe << 1;
        }
        if (skal > 0) for (int k = 0; k < 160; k++) so[k] = (short) (so[k] << skal);
    }

    private final int[] pp = new int[9], kk = new int[9];

    private void reflexion() {
        for (int i = 0; i < 8; i++) larc[i] = 0;
        if (acf[0] == 0) return;
        int t = norm(acf[0]);
        for (int i = 0; i <= 8; i++) kk[i] = pp[i] = (acf[i] << t) >> 16;
        for (int n = 1; n <= 8; n++) {
            t = abs(pp[1]);
            if (pp[0] < t) return;
            int r = div(t, pp[0]);
            if (pp[1] > 0) r = -r;
            larc[n - 1] = r;
            if (n == 8) return;
            pp[0] = sat(pp[0] + multR(pp[1], r));
            for (int m = 1; m <= 8 - n; m++) {
                int q = pp[m + 1];
                pp[m] = sat(q + multR(kk[m], r));
                kk[m] = sat(kk[m] + multR(q, r));
            }
        }
    }

    private void analyse(int[] rp, int von, int bis) {
        for (int k = von; k < bis; k++) {
            int di = so[k], sav = di;
            for (int i = 0; i < 8; i++) {
                int ui = u[i], rpi = rp[i];
                u[i] = sav;
                sav = sat(ui + multR(rpi, di));
                di = sat(di + multR(rpi, ui));
            }
            so[k] = di;
        }
    }

    private final int[] wl = new int[40];

    private void langzeit(int k, int d, int dp) {
        int dmax = 0;
        for (int i = 0; i < 40; i++) dmax = Math.max(dmax, abs(so[d + i]));
        int t = dmax == 0 ? 0 : norm(dmax << 16);
        int skal = dmax == 0 || t > 6 ? 0 : 6 - t;
        for (int i = 0; i < 40; i++) wl[i] = so[d + i] >> skal;
        long lmax = 0;
        int n = 40;
        for (int l = 40; l <= 120; l++) {
            long s = 0;
            for (int i = 0; i < 40; i++) s += wl[i] * dp0[dp + i - l];
            if (s > lmax) {
                lmax = s;
                n = l;
            }
        }
        nc[k] = n;
        lmax = (lmax << 1) >> (6 - skal);
        long kraft = 0;
        for (int i = 0; i < 40; i++) {
            int w = dp0[dp + i - n] >> 3;
            kraft += w * w;
        }
        kraft <<= 1;
        if (lmax <= 0) {
            bc[k] = 0;
            return;
        }
        if (lmax >= kraft) {
            bc[k] = 3;
            return;
        }
        t = norm((int) kraft);
        int r = (short) ((lmax << t) >> 16), s = (short) ((kraft << t) >> 16);
        int b = 0;
        while (b <= 2 && r > ((s * DLB[b]) >> 15)) b++;
        bc[k] = b;
    }

    private void rpe(int k) {
        for (int i = 0; i < 40; i++) {                      // Gewichtungsfilter
            int l = 4096 - 134 * (e[i] + e[i + 10]) - 374 * (e[i + 1] + e[i + 9])
                    + 2054 * (e[i + 3] + e[i + 7]) + 5741 * (e[i + 4] + e[i + 6]) + 8192 * e[i + 5];
            x[i] = sat(l >> 13);
        }
        int em = 0, m = 0;
        for (int g = 0; g < 4; g++) {                       // bestes Raster suchen
            int l = 0;
            for (int i = 0; i < 13; i++) {
                int w = x[g + 3 * i] >> 2;
                l += w * w;
            }
            l <<= 1;
            if (l > em) {
                em = l;
                m = g;
            }
        }
        mc[k] = m;
        int xmax = 0;
        for (int i = 0; i < 13; i++) {
            xm[i] = x[m + 3 * i];
            xmax = Math.max(xmax, abs(xm[i]));
        }
        int ex = 0, t = xmax >> 9;
        for (int i = 0; i < 6 && t > 0; i++, t >>= 1) ex++;
        xmaxc[k] = sat((xmax >> (ex + 5)) + (ex << 3));
        expMant(xmaxc[k]);
        int t1 = 6 - expo, t2 = NRFAC[mant];
        for (int i = 0; i < 13; i++) xmc[k * 13 + i] = ((((short) (xm[i] << t1)) * t2 >> 15) >> 12) + 4;
        invQuant(k * 13);
        gitter(m, e, 5);
    }
}
