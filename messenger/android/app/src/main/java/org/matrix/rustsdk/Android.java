package org.matrix.rustsdk;

/** Android context entry point exported by the Matrix Rust SDK native library. */
public final class Android {
    static { System.loadLibrary("matrix_sdk_ffi"); }
    private Android() { }
    public static native void init(android.content.Context context);
}
