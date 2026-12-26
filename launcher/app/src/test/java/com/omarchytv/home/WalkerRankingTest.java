package com.omarchytv.home;

import static org.junit.Assert.assertEquals;

import org.junit.Test;

import java.util.Arrays;
import java.util.List;

/** Omarchy 4.6.1 #21612 port: important menu entries win search ties. */
public class WalkerRankingTest {
    @Test
    public void higherPriorityWinsSameTierTie() {
        List<Walker.Item> items = Arrays.asList(
                new Walker.Item("Settings (Android)", "Settings", 0, () -> {}),
                new Walker.Item("Settings (Omarchy)", "Settings", 10, () -> {})
        );
        List<Walker.Item> ranked = Walker.rank(items, "set");
        assertEquals(2, ranked.size());
        assertEquals("Settings (Omarchy)", ranked.get(0).name);
    }

    @Test
    public void exactMatchBeatsPrefixEvenWithLowerPriority() {
        List<Walker.Item> items = Arrays.asList(
                new Walker.Item("Input Settings", "Settings", 10, () -> {}),
                new Walker.Item("Input", "Settings", 0, () -> {})
        );
        List<Walker.Item> ranked = Walker.rank(items, "input");
        assertEquals("Input", ranked.get(0).name);
        assertEquals("Input Settings", ranked.get(1).name);
    }

    @Test
    public void preservesOrderWhenPriorityTies() {
        List<Walker.Item> items = Arrays.asList(
                new Walker.Item("Alpha", "App", () -> {}),
                new Walker.Item("Alps", "App", () -> {})
        );
        List<Walker.Item> ranked = Walker.rank(items, "al");
        assertEquals("Alpha", ranked.get(0).name);
        assertEquals("Alps", ranked.get(1).name);
    }
}
