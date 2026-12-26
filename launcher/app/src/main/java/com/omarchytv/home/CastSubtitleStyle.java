package com.omarchytv.home;

import java.util.EnumMap;
import java.util.Map;

/** Indices are local preferences. Append choices so existing selections stay valid. */
final class CastSubtitleStyle {
    enum Field {
        SIZE(2, 18, 22, 26, 30, 34, 38),
        TEXT(0, 0xFFFFFFFF, 0xFFFFDF66, 0xFF8DEBFF, 0xFFAAFFAA, 0xFF000000),
        BACKGROUND(0, 0xFF000000, 0xFF192C50, 0xFFFFFFFF),
        OPACITY(0, 0, 25, 50, 75, 100),
        POSITION(0, 0, 1, 2);

        final int initial;
        private final int[] values;

        Field(int initial, int... values) {
            this.initial = initial;
            this.values = values;
        }
    }

    private final EnumMap<Field, Integer> indices = new EnumMap<>(Field.class);

    CastSubtitleStyle(Map<String, ?> saved) {
        for (Field field : Field.values()) {
            Object value = saved.get(field.name());
            if (value instanceof Integer) {
                int i = (Integer) value;
                if (i >= 0 && i < field.values.length) indices.put(field, i);
            }
        }
    }

    int index(Field field) {
        Integer selected = indices.get(field);
        return selected == null ? field.initial : selected;
    }

    int value(Field field) {
        return field.values[index(field)];
    }

    int background() {
        int alpha = Math.round(value(Field.OPACITY) * 255f / 100);
        return (alpha << 24) | (value(Field.BACKGROUND) & 0xFFFFFF);
    }

    void step(Field field, int delta) {
        int count = field.values.length;
        indices.put(field, (index(field) + delta + count) % count);
    }

    void reset() {
        indices.clear();
    }
}
