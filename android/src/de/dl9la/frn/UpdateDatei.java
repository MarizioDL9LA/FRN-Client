package de.dl9la.frn;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.database.Cursor;
import android.database.MatrixCursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.provider.OpenableColumns;

import java.io.File;
import java.io.FileNotFoundException;

/** Gibt genau eine Datei nach aussen, das geladene Update, und nur dem Installer von Android. */
public class UpdateDatei extends ContentProvider {
    private static final String ART = "application/vnd.android.package-archive";

    static File datei(Context c) {
        return new File(c.getCacheDir(), "update.apk");
    }

    static Intent installer(Context c) {
        return new Intent(Intent.ACTION_VIEW)
                .setDataAndType(Uri.parse("content://" + c.getPackageName() + ".update/FRN-Client.apk"), ART)
                .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
    }

    @Override public boolean onCreate() {
        return true;
    }

    @Override public String getType(Uri u) {
        return ART;
    }

    @Override public ParcelFileDescriptor openFile(Uri u, String modus) throws FileNotFoundException {
        if (!"r".equals(modus)) throw new FileNotFoundException("nur lesen");
        return ParcelFileDescriptor.open(datei(getContext()), ParcelFileDescriptor.MODE_READ_ONLY);
    }

    @Override public Cursor query(Uri u, String[] spalten, String wo, String[] werte, String folge) {
        String[] s = spalten != null ? spalten : new String[]{OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE};
        Object[] w = new Object[s.length];
        for (int i = 0; i < s.length; i++)
            w[i] = s[i].equals(OpenableColumns.DISPLAY_NAME) ? "FRN-Client.apk"
                    : s[i].equals(OpenableColumns.SIZE) ? datei(getContext()).length() : null;
        MatrixCursor c = new MatrixCursor(s, 1);
        c.addRow(w);
        return c;
    }

    @Override public Uri insert(Uri u, ContentValues w) {
        return null;
    }

    @Override public int update(Uri u, ContentValues w, String wo, String[] werte) {
        return 0;
    }

    @Override public int delete(Uri u, String wo, String[] werte) {
        return 0;
    }
}
