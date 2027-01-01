package org.sample;

public final class Engine {
    // static native void commented();
    static final String HINT = "native fake(";
    static native int start(int value);
    public native void reset_all();

    static final class Inner {
        static native void ping();
    }

    static native void missing();
    static native int nativeRequest(long handle);
    static native void drop_cache();
    static native void registered(long handle);
}
