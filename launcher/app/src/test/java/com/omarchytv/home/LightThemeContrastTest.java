package com.omarchytv.home;

import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertTrue;

import org.json.JSONObject;
import org.junit.Test;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;

/** Defect 9: verify light themes achieve readable WCAG AA contrast (>= 4.5:1) via Theme.readable. */
public class LightThemeContrastTest {
    private static final String[] LIGHT_THEMES = {"catppuccin-latte", "rose-pine", "white", "flexoki-light"};
    private static final String[] ROLES = {"accent", "cyan", "green", "yellow", "magenta", "red", "dark_foreground"};

    @Test
    public void allLightThemeTextRolesReachWcagAaContrast() throws Exception {
        String raw = new String(Files.readAllBytes(Paths.get("src/main/assets/omarchy_themes.json")), StandardCharsets.UTF_8);
        JSONObject themes = new JSONObject(raw).getJSONObject("themes");
        for (String name : LIGHT_THEMES) {
            JSONObject pal = themes.optJSONObject(name);
            assertNotNull("Missing light theme " + name, pal);
            int bg = Theme.parse(pal.getString("background"), 0xFFFFFFFF);
            int fg = Theme.parse(pal.getString("foreground"), 0xFF000000);
            for (String role : ROLES) {
                int rawCol = Theme.parse(pal.optString(role, pal.getString("foreground")), fg);
                int fixed = Theme.readable(rawCol, fg, bg);
                double cr = Surfaces.contrast(Surfaces.luminance(fixed & 0xFFFFFF), Surfaces.luminance(bg & 0xFFFFFF));
                assertTrue(name + "." + role + " contrast too low: " + cr, cr >= 4.5);
            }
        }
    }
}
