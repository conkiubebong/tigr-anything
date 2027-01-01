package com.demo;

import com.demo.util.Strings;
import static com.demo.util.Maths.sum;
import com.demo.model.*;
import java.util.List;

/* class Hidden { void nope() {} } */
@SuppressWarnings({"unchecked", "}"})
public class Sample<T extends Comparable<T>> extends Base implements Runnable {
    private final List<String> names = new java.util.ArrayList<>();
    private static final String BLOCK = """
        void fake() { \""" }
        """;
    private char brace = '{';

    public Sample(String name) {
        super(name);
    }

    @Override
    public void run() throws Exception {
        if (names.isEmpty()) {
            new Thread(() -> helper(Item.of(1))).start();
        }
        switch (brace) { default: break; }
    }

    static <K> List<K> helper(K key) { return List.of(key); }

    abstract int size();

    interface Visitor<R> {
        R visit(Sample<?> sample);
    }

    enum Mode {
        A(1), B(2) { int twice() { return 4; } };

        Mode(int value) {}
        int value() { return 1; }
    }

    record Point(int x, int y) {
        double length() { return Math.hypot(x, y); }
    }
}
