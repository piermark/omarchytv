package com.omarchytv.home.link;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;

import java.net.InetAddress;
import java.net.Proxy;
import java.net.URI;
import java.util.Arrays;
import java.util.Collections;

import org.junit.After;
import org.junit.Test;

/** v2.24 offline mode and WireGuard networks. */
public class NetPolicyTest {
    @After
    public void reset() {
        NetPolicy.offline = false;
        NetPolicy.setWireGuard(false, Collections.<String>emptyList());
        Tailnet.allowed = false;
    }

    @Test
    public void houseHosts() {
        for (String h : new String[]{"192.168.1.50", "10.0.0.7", "172.16.4.1", "127.0.0.1", "169.254.1.2", "100.101.2.3",
                "localhost", "tv.local", "[fd00::5]", "fe80::1", "::1"}) {
            assertTrue(h, NetPolicy.localHost(h));
        }
        for (String h : new String[]{"api.open-meteo.com", "8.8.8.8", "172.32.0.1", "192.169.1.1", "2001:db8::1", "", null,
                "192.168.1.50.evil.example", "300.1.1.1"}) {
            assertFalse(String.valueOf(h), NetPolicy.localHost(h));
        }
    }

    @Test
    public void onlineChangesNothing() {
        assertTrue(NetPolicy.hostAllowed("api.github.com"));
        assertFalse(NetPolicy.blocked("https://api.github.com/x"));
        NetPolicy.Selector s = new NetPolicy.Selector(null);
        assertEquals(Proxy.NO_PROXY, s.select(URI.create("https://api.github.com/")).get(0));
    }

    @Test
    public void offlineStopsTheInternetOnly() {
        NetPolicy.offline = true;
        NetPolicy.Selector s = new NetPolicy.Selector(null);
        assertEquals(NetPolicy.Selector.DEAD, s.select(URI.create("https://api.open-meteo.com/v1/forecast")).get(0));
        assertEquals(Proxy.NO_PROXY, s.select(URI.create("http://192.168.1.20:8080/")).get(0));
        assertTrue(NetPolicy.blocked("https://www.youtube.com/embed/x"));
        assertTrue(NetPolicy.blocked("wss://example.com/socket"));
        assertFalse(NetPolicy.blocked("http://192.168.1.20/page"));
        assertFalse(NetPolicy.blocked("https://appassets.androidplatform.net/assets/pulse/index.html"));
        assertFalse(NetPolicy.blocked("data:text/html,hi"));
        assertFalse(NetPolicy.hostAllowed("radio.omarchy.org"));
    }

    @Test
    public void wireGuardNetworks() {
        assertEquals("10.6.0.0/24", NetPolicy.text(NetPolicy.parseNet("10.6.0.9/24")));
        assertEquals("fd42:0:0:0:0:0:0:0/64", NetPolicy.text(NetPolicy.parseNet("fd42::1/64")));   // Java writes IPv6 in full
        for (String bad : new String[]{"8.8.8.0/24", "10.0.0.0/8", "0.0.0.0/0", "100.64.0.0/16", "fd7a:115c:a1e0::/48",
                "2001:db8::/48", "fd00::/32", "10.6.0.0", "10.6.0.0/x", "vpn.example/24"}) {
            assertNull(bad, NetPolicy.parseNet(bad));
        }
        assertEquals(Arrays.asList("10.6.0.0/24"), texts(NetPolicy.parseNets(Arrays.asList("10.6.0.0/24", "10.6.0.1/24", "nope"))));
    }

    @Test
    public void wireGuardPeersNeedTheSwitch() throws Exception {
        InetAddress peer = InetAddress.getByName("10.6.0.2");
        byte[][] lan = {InetAddress.getByName("192.168.1.50").getAddress()};
        int[] bits = {24};
        NetPolicy.setWireGuard(false, Arrays.asList("10.6.0.0/24"));
        assertFalse(Tailnet.peerAllowed(peer, lan, bits));
        NetPolicy.setWireGuard(true, Arrays.asList("10.6.0.0/24"));
        assertTrue(Tailnet.peerAllowed(peer, lan, bits));
        assertFalse(Tailnet.peerAllowed(InetAddress.getByName("10.7.0.2"), lan, bits));
        assertTrue(Tailnet.peerAllowed(InetAddress.getByName("192.168.1.9"), lan, bits));   // the LAN as before
    }

    private static java.util.List<String> texts(java.util.List<byte[][]> nets) {
        java.util.List<String> out = new java.util.ArrayList<>();
        for (byte[][] n : nets) out.add(NetPolicy.text(n));
        return out;
    }
}
