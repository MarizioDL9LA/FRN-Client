package de.dl9la.frn;

/** Farbmodi, gleich wie im PC-Client. */
final class Farben {
    static final String[] NAMEN = {"Türkisblau", "Mitternachtsblau", "Petrol", "Aubergine", "Waldgrün", "Kupfer",
            "Schiefer (mittel)", "Taubenblau (hell)", "Sand (hell)", "Mint (hell)", "Hell"};
    // hintergrund, flaeche, feld, rand, text, gedimmt, akzent, akzent2, akzentText, sprechen, senden, markierung
    private static final int[][] WERTE = {
            {0x121a24, 0x1a2430, 0x202d3c, 0x2c3b4e, 0xe6edf3, 0x8fa1b5, 0x22c3b0, 0x3a9bf5, 0xffffff, 0x16a34a, 0xdc2626, 0x1f4a55},
            {0x1b2333, 0x243047, 0x2c3a55, 0x3a4a6a, 0xe3e8f2, 0x8b97ad, 0x4f8cff, 0x7a6cff, 0xffffff, 0x2e9e5b, 0xd64545, 0x3d5a8f},
            {0x1c2a2e, 0x22363b, 0x2a4248, 0x38555c, 0xe2eeee, 0x88a3a6, 0x22b3a6, 0x2f8fb3, 0x06201d, 0x2e9e5b, 0xd64545, 0x2f6b66},
            {0x261f2e, 0x30273b, 0x3a2f48, 0x4d3f60, 0xece4f4, 0xa294b3, 0xb67cf0, 0xe07cc8, 0x1d1029, 0x2e9e5b, 0xd64545, 0x5a3f7d},
            {0x1e2822, 0x26332b, 0x2e3e34, 0x3e5245, 0xe4efe6, 0x8fa595, 0x6cc070, 0x3fae9a, 0x0f2412, 0x3a9e4f, 0xd64545, 0x3f6b48},
            {0x2a2320, 0x352c28, 0x403530, 0x56473f, 0xf2e9e3, 0xb0a094, 0xe08a4c, 0xd9657a, 0x2a1406, 0x2e9e5b, 0xd64545, 0x7a4e2e},
            {0x3b4656, 0x465366, 0x526077, 0x66758d, 0xf2f5fa, 0xc0c9d6, 0x7fb2ff, 0x9fd0ff, 0x10233f, 0x2e9e5b, 0xd64545, 0x5d7aa8},
            {0xd9e1ec, 0xe8eef5, 0xf6f9fc, 0xa9b7ca, 0x18212e, 0x566274, 0x2b67c9, 0x3a9bf5, 0xffffff, 0x2e8b57, 0xc62828, 0xbcd2f2},
            {0xece4d6, 0xf6f0e6, 0xfffbf4, 0xcdbfa6, 0x2b2419, 0x6f6453, 0xb8662a, 0xd08a3a, 0xffffff, 0x2e8b57, 0xc62828, 0xecd3b4},
            {0xdcebe4, 0xeaf5f0, 0xf7fcfa, 0xa8c7b9, 0x16261f, 0x52675d, 0x1f8a66, 0x2a9bb0, 0xffffff, 0x2e8b57, 0xc62828, 0xbfe3d3},
            {0xeef1f5, 0xffffff, 0xffffff, 0xc9d1dc, 0x1d2430, 0x66707f, 0x2f6fdf, 0x22a0c3, 0xffffff, 0x2e8b57, 0xc62828, 0xcfe0ff}};

    final int hintergrund, flaeche, feld, rand, text, gedimmt, akzent, akzent2, akzentText, sprechen, senden, markierung;
    final boolean hell;

    static final int GRUEN = 0xff3ccf6e, GELB = 0xfff2c230, GRAU = 0xff8a8f98, ROT = 0xffff4a4a;

    Farben(String name) {
        int i = java.util.Arrays.asList(NAMEN).indexOf(name);
        int[] w = WERTE[Math.max(0, i)];
        hintergrund = voll(w[0]);
        flaeche = voll(w[1]);
        feld = voll(w[2]);
        rand = voll(w[3]);
        text = voll(w[4]);
        gedimmt = voll(w[5]);
        akzent = voll(w[6]);
        akzent2 = voll(w[7]);
        akzentText = voll(w[8]);
        sprechen = voll(w[9]);
        senden = voll(w[10]);
        markierung = voll(w[11]);
        hell = i >= 7;
    }

    private static int voll(int c) {
        return 0xff000000 | c;
    }

    /** Mischung aus a und b; t = 0 ganz a, 1 ganz b. */
    static int misch(int a, int b, float t) {
        int r = 0;
        for (int s = 0; s <= 24; s += 8) {
            int x = a >>> s & 255, y = b >>> s & 255;
            r |= Math.round(x + (y - x) * t) << s;
        }
        return r;
    }

    static int alpha(int c, float a) {
        return (c & 0xffffff) | Math.round(255 * a) << 24;
    }
}
