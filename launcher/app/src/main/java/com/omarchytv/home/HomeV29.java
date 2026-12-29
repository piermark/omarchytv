package com.omarchytv.home;

import android.animation.ValueAnimator;
import android.app.Activity;
import android.content.Context;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Typeface;
import android.graphics.drawable.ColorDrawable;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.os.SystemClock;
import android.text.SpannableStringBuilder;
import android.text.TextUtils;
import android.text.style.ForegroundColorSpan;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import androidx.annotation.NonNull;
import androidx.recyclerview.widget.LinearLayoutManager;
import androidx.recyclerview.widget.RecyclerView;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.List;
import java.util.Locale;
import java.util.TimeZone;

/**
 * v2.9 home (spec "Omarchy TV", §3): Waybar top bar, fastfetch mini terminal, btop-style widgets, empty centre
 * for the wallpaper, bottom app window with 16:9 banner tiles. All sizes are the spec's px at 1080p scaled by
 * screen height / 1080 (same proportions at 4K). Every colour comes from the colors.toml keys in {@link Theme}.
 */
final class HomeV29 extends FrameLayout {

    interface Host {
        void openSettings(View anchor);
        void showWorkspace(int ws);
        void showInputs(View anchor);
        void screenPc(View anchor);
        void openWalker();
        void weatherMenu(View anchor);
        void aiMenu(View anchor);
        void launchApp(int position);
        String wifiName();
        // v2.10
        void wifiClick();
        void openBluetooth();
        void openTv();
        void tileMenu(int appPos, View anchor);
        void moveApp(int from, int to);
        void finishMove(boolean save);
        List<Source> sources();
        boolean pcPaired();
        void pairPc();
        void sys(String id);
        void savePanelPos(String id, int cx, int cy);
        /** ▶ past the last top-bar icon: select (arm) the floating companion; false when it is not shown. */
        boolean selectCompanion();
    }

    /** v2.10 workspace 2 tile: TV or an HDMI input (CEC name when known). */
    static final class Source {
        final String label, sub;
        final int icon;
        final Runnable open;

        Source(String label, String sub, int icon, Runnable open) {
            this.label = label;
            this.sub = sub;
            this.icon = icon;
            this.open = open;
        }
    }

    private final Activity act;
    private final Host host;
    final float s;
    private final Typeface tf, tfBold;
    private Theme t;
    private LauncherConfig cfg;
    private int uiAccent, uiAccent2;
    private boolean liveAccent;

    // bar
    private final FrameLayout bar;
    private final TextView clock;
    private TextView onAirPill;
    private final TextView[] ws = new TextView[5];
    private final View menuBtn;
    private final List<View> barIcons = new ArrayList<>();
    private final TextView tip;
    private int activeWs = 1;
    // terminal
    private final BoxView term;
    private final TextView termInfo, termLogo, termPrompt;
    // widgets
    private final LinearLayout widgets;
    private final ScrollView rightScroll;
    /** v2.22 #157 the widget grid and the widget page on screen (0 = the classic Home panels). */
    private final WidgetGrid wgrid;
    private int widgetPage;
    /** #208: keep the active widget page across genuine Activity.recreate() calls. */
    private static int savedWidgetPage = -1;
    /** #210: optional custom widgets marked classicHome=true, shown in the right column on Classic Home. */
    private LinearLayout classicCustomBox;
    /** v2.22 #159 the page navigator, and the last "show this page" from an agent already handled. */
    private final PageNavigator wnav;
    private long agentShowSeen = -1;
    private final BoxView wxBox, pcBox, macBox, depBox;
    private final LinearLayout statsColumn;
    private final ScrollView aiScroll;
    /** "racing": the remaining 2026 F1 and MotoGP weekends (Racing), the top row's first column, left of weather. */
    private final BoxView raceBox;
    private final LinearLayout raceBody;
    /** Bar countdown to the next F1 / MotoGP session, ticking every second while Home is attached. */
    private final TextView barRace;
    private final LinearLayout pcBody, macBody, aiBody, depBody;
    /** Up to 3 panes the TV fetches itself (RemotePanes), in their own row under the widgets. */
    private final LinearLayout remoteRow;
    private final BoxView[] remoteBox = new BoxView[3];
    private final LinearLayout[] remoteBody = new LinearLayout[3];
    /** "barWeather": icon + temperature in the bar, left of the status icons. */
    private final TextView barSpacex;
    private final TextView barRadio;
    private final BoxView grokbotBox;
    private final TextView grokbotEyes, grokbotText;
    private final GrokbotMark grokbotMark;
    private final LinearLayout barWx;
    private final ImageView barWxIcon;
    private final TextView barWxTemp;
    private final TextView wxTemp, wxLine1, wxLine2;
    private final LinearLayout wxForecastRow;
    private final LinearLayout[] wxForecastCells = new LinearLayout[5];
    private final TextView[] wxForecastDays = new TextView[5];
    private final ImageView[] wxForecastIcons = new ImageView[5];
    private final TextView[] wxForecastTemps = new TextView[5];
    // apps
    private final BoxView appWin;
    private final TextView appName, appHints;
    final RecyclerView row;
    private final TileAdapter rowAdapter;
    private AppAdapter apps;
    /** Adapter position in the home row (0 = TV tile). */
    int lastApp;
    // v2.10 workspaces 2-5
    private final BoxView tvWin, appsWin, pcWin, sysWin;
    private final LinearLayout tvBody, pcPaneBody, sysBody;
    final RecyclerView grid;
    private final TileAdapter gridAdapter;
    private final TextView gridName, gridHints;
    private final android.util.SparseArray<View> wsFocus = new android.util.SparseArray<>();
    /** Move mode (OK lungo → Sposta): app index being moved, or -1; which list (row / grid). */
    int movingApp = -1;
    private boolean movingInGrid;
    private SpannableStringBuilder promptText;
    private ForegroundColorSpan cursorSpan;
    private String logoFinal = "";
    private final android.os.Handler anim = new android.os.Handler(android.os.Looper.getMainLooper());

    HomeV29(Activity a, Host host) {
        super(a);
        this.act = a;
        this.host = host;
        android.util.DisplayMetrics dm = new android.util.DisplayMetrics();
        a.getWindowManager().getDefaultDisplay().getRealMetrics(dm);
        s = Math.min(dm.heightPixels / 1080f, dm.widthPixels / 1920f);
        tf = CastUi.font(a);
        tfBold = Typeface.create(tf, Typeface.BOLD);
        setClipChildren(false);

        // ---- 3.1 bar: 52 px, padding 32, three equal columns ----
        bar = new FrameLayout(a);
        addView(bar, new LayoutParams(-1, px(52)));
        LinearLayout left = hbox();
        left.setPadding(px(32), 0, 0, 0);
        bar.addView(left, new LayoutParams(-2, -1, Gravity.START));
        menuBtn = iconButton(R.drawable.omarchy_icon, 44, 24);   // Omarchy's small logo, as on Omarchy's Waybar
        // Native pixel size of the 27x26-cell icon (viewport 54x52): one cell = 1 px at 1080p, so it stays crisp.
        ImageView menuIcon = (ImageView) ((ViewGroup) menuBtn).getChildAt(0);
        menuIcon.setScaleType(ImageView.ScaleType.FIT_XY);   // drawable is declared 18x18dp (square); keep the 54:52 shape
        menuIcon.setLayoutParams(new LayoutParams(px(27), px(26), Gravity.CENTER));
        left.addView(menuBtn);
        menuBtn.setOnClickListener(v -> host.openSettings(v));
        for (int i = 0; i < 5; i++) {
            final int n = i + 1;
            TextView w = text(String.valueOf(n), 20, false);
            w.setGravity(Gravity.CENTER);
            w.setFocusable(true);
            w.setPadding(px(10), 0, px(10), 0);
            w.setOnClickListener(v -> host.showWorkspace(cfg != null ? cfg.workspaceAt(n) : n));   // n = bar position
            w.setBackground(new Underline());
            ws[i] = w;
            left.addView(w, new LinearLayout.LayoutParams(-2, -1));
        }
        barRace = text("", 20, false);
        barRace.setSingleLine(true);
        barRace.setGravity(Gravity.CENTER_VERTICAL);
        barRace.setVisibility(GONE);   // read-only: not focusable, the D-pad path along the bar stays as it was
        LinearLayout.LayoutParams brl = new LinearLayout.LayoutParams(-2, -1);
        brl.leftMargin = px(24);
        left.addView(barRace, brl);
        clock = text("", 22, false);
        bar.addView(clock, new LayoutParams(-2, -2, Gravity.CENTER));
        onAirPill = text("", 16, true);
        onAirPill.setPadding(px(12), px(4), px(12), px(4));
        onAirPill.setVisibility(GONE);
        LayoutParams oal = new LayoutParams(-2, -2, Gravity.CENTER_VERTICAL | Gravity.END);
        oal.rightMargin = px(320);
        bar.addView(onAirPill, oal);
        LinearLayout right = hbox();
        right.setPadding(0, 0, px(32) - px(13), 0);
        bar.addView(right, new LayoutParams(-2, -1, Gravity.END));
        // v2.20: what Radiomarchy is playing, in the bar; OK opens the music app again
        barRadio = text("", 18, false);
        barRadio.setFocusable(true);
        barRadio.setClickable(true);
        barRadio.setGravity(Gravity.CENTER_VERTICAL);
        barRadio.setSingleLine(true);
        barRadio.setEllipsize(TextUtils.TruncateAt.END);
        barRadio.setPadding(px(12), 0, px(12), 0);
        barRadio.setBackground(new Underline());
        barRadio.setVisibility(GONE);
        barRadio.setOnClickListener(v -> {   // v2.22 #162: with the Radio plugin the pill opens the mini panel
            if (cfg != null && cfg.pluginRadio) RadioMini.show(act);
            else host.sys("radio");
        });
        LinearLayout.LayoutParams rdl = new LinearLayout.LayoutParams(-2, px(44));
        rdl.gravity = Gravity.CENTER_VERTICAL;
        rdl.rightMargin = px(8);
        right.addView(barRadio, rdl);
        barSpacex = text("🚀 SpaceX TV", 18, true);
        barSpacex.setFocusable(true);
        barSpacex.setClickable(true);
        barSpacex.setGravity(Gravity.CENTER);   // same row as the icons: centred in a 44 px box like iconButton
        barSpacex.setSingleLine(true);
        barSpacex.setPadding(px(12), 0, px(12), 0);
        barSpacex.setBackground(new Underline());
        barSpacex.setOnClickListener(v -> host.sys("spacex-tv"));
        LinearLayout.LayoutParams sxl = new LinearLayout.LayoutParams(-2, px(44));
        sxl.gravity = Gravity.CENTER_VERTICAL;
        sxl.rightMargin = px(16);
        right.addView(barSpacex, sxl);
        barWx = hbox();
        barWxIcon = new ImageView(a);
        barWx.addView(barWxIcon, new LinearLayout.LayoutParams(px(24), px(24)));
        barWxTemp = text("", 22, false);
        LinearLayout.LayoutParams btl = new LinearLayout.LayoutParams(-2, -2);
        btl.leftMargin = px(8);
        barWx.addView(barWxTemp, btl);
        LinearLayout.LayoutParams bwl = new LinearLayout.LayoutParams(-2, -1);
        bwl.rightMargin = px(20);
        right.addView(barWx, bwl);
        barWx.setVisibility(GONE);
        // v2.10: no gear (the menu is the Omarchy logo on the left).
        int[] icons = {R.drawable.ln_cinemarchy, R.drawable.ln_music, R.drawable.ln_arcade, R.drawable.ln_wifi, R.drawable.ln_bt, R.drawable.ln_vol, R.drawable.ln_input, R.drawable.ln_monitor};
        for (int ic : icons) {
            View b = iconButton(ic, 24 + 26, 24);
            right.addView(b);
            barIcons.add(b);
        }
        barIcons.get(0).setOnClickListener(v -> host.sys("cinemarchy"));
        barIcons.get(1).setOnClickListener(v -> host.sys("radio"));    // v2.20: Radiomarchy next to Cinemarchy
        barIcons.get(2).setOnClickListener(v -> host.sys("arcade"));   // v2.14: the Arcade next to Cinemarchy
        barIcons.get(3).setOnClickListener(v -> host.wifiClick());
        barIcons.get(4).setOnClickListener(v -> host.openBluetooth());
        barIcons.get(5).setOnClickListener(v -> {
            android.media.AudioManager am = act.getSystemService(android.media.AudioManager.class);
            if (am != null) am.adjustStreamVolume(android.media.AudioManager.STREAM_MUSIC, android.media.AudioManager.ADJUST_SAME, android.media.AudioManager.FLAG_SHOW_UI);
        });
        barIcons.get(6).setOnClickListener(host::showInputs);
        barIcons.get(7).setOnClickListener(host::screenPc);
        tip = text("", 19, false);
        tip.setVisibility(GONE);
        tip.setPadding(px(14), px(8), px(14), px(8));
        tip.setElevation(20f);
        addView(tip, new LayoutParams(-2, -2));
        for (int i = 0; i < barIcons.size(); i++) {
            final int k = i;
            barIcons.get(i).setOnFocusChangeListener((v, f) -> showTip(f ? v : null, k));
        }

        // ---- 3.2 fastfetch: x 32, y 76, w 640, padding 18×22 ----
        term = new BoxView(a, s, tf);
        LayoutParams tl = new LayoutParams(px(640), -2);
        tl.leftMargin = px(32);
        tl.topMargin = px(76);
        addView(term, tl);
        termPrompt = text("", 20, false);
        termLogo = text(logoText(), 8, false);
        termLogo.setLineSpacing(0, 1.15f);
        termLogo.setHorizontallyScrolling(true);
        termInfo = text("", 20, false);
        termInfo.setMaxLines(3);   // v2.10: one item per line (the single line was cut to "up" on the TV)
        termInfo.setLineSpacing(px(4), 1f);
        term.addView(termPrompt);
        LinearLayout.LayoutParams ll = new LinearLayout.LayoutParams(-1, -2);
        ll.topMargin = px(12);
        ll.bottomMargin = px(12);
        term.addView(termLogo, ll);
        term.addView(termInfo);

        // ---- 3.3 widgets: right 32, y 76, w 1200 (widgetsWidth), 3 columns, gap 16 ----
        widgets = new LinearLayout(a);
        widgets.setOrientation(LinearLayout.VERTICAL);
        // The row runs from the term box gutter to the right margin: Weather takes the 80 px beside the terminal
        // widget (#126), so the three columns add up to 1200, never 1120. apply() sets this width again from
        // widgetsWidth(), which must agree, or the AI panel ends up past the right edge of the screen.
        LayoutParams wl = new LayoutParams(px(widgetsWidth(false)), -2, Gravity.END | Gravity.TOP);
        wl.rightMargin = px(32);
        FrameLayout rightContent = new FrameLayout(a);
        rightContent.setClipChildren(false);
        classicCustomBox = new LinearLayout(a);
        classicCustomBox.setOrientation(LinearLayout.VERTICAL);
        classicCustomBox.setVisibility(GONE);
        rightContent.addView(widgets, wl);
        rightScroll = new ScrollView(a) {
            @Override protected void dispatchDraw(android.graphics.Canvas canvas) {
                int saved = canvas.save();
                canvas.clipRect(getScrollX(), getScrollY(), getScrollX() + getWidth(), getScrollY() + getHeight());
                super.dispatchDraw(canvas);
                canvas.restoreToCount(saved);
            }
        };
        rightScroll.setClipChildren(true);
        rightScroll.setClipToPadding(true);
        rightScroll.setFillViewport(true);
        rightScroll.setDescendantFocusability(ViewGroup.FOCUS_BEFORE_DESCENDANTS);
        rightScroll.setFocusable(false);
        rightScroll.setContentDescription("home widgets");
        rightScroll.setBackground(new Underline());
        rightScroll.addView(rightContent, new ScrollView.LayoutParams(-1, -2));
        LayoutParams rightLp = new LayoutParams(-1, -2, Gravity.TOP);
        rightLp.topMargin = px(76);
        addView(rightScroll, rightLp);
        // v2.22 #157: the widget grid (12 x 6 cells between the bar and the dock); shown instead of the classic Home
        // panels while a widget page is on screen (widgetPage > 0), never built while there are no widgets.
        wgrid = new WidgetGrid(a, s, tf, tfBold, new WidgetGrid.Host() {
            @Override public void runShortcut(LauncherConfig.Shortcut x) {
                if (act instanceof MainActivity) ((MainActivity) act).onShortcutClick(x);
            }
            @Override public void openPage(String url, String title) {
                if (AgentPageActivity.allowed(url)) act.startActivity(AgentPageActivity.intent(act, url));
            }
            @Override public void openQr(String url, String label) {
                act.startActivity(QrActivity.intent(act, label, url, url, true));
            }
            @Override public void changed() {
                LauncherConfig fresh = LauncherConfig.get(act);
                if (fresh != null) {
                    cfg = fresh;
                    wgrid.set(fresh.gridWidgets, t);
                    if (widgetPage > 0 && !WidgetGrid.pages(fresh.gridWidgets).contains(widgetPage)) showWidgetPage(0);
                }
            }
        });
        wgrid.setVisibility(GONE);
        LayoutParams wgl = new LayoutParams(-1, -1);
        wgl.topMargin = px(76);
        wgl.leftMargin = wgl.rightMargin = px(24);
        wgl.bottomMargin = px(320);
        addView(wgrid, wgl);
        wnav = new PageNavigator(a, s, tf, tfBold, new PageNavigator.Host() {
            @Override public void show(int page) {
                showWidgetPage(page, "remote");
            }
            @Override public String name(int page) {
                return cfg != null && page > 0 ? com.omarchytv.home.link.HomePages.name(cfg.pagesRoot, page) : "";
            }
        });
        wnav.setVisibility(GONE);
        addView(wnav, new LayoutParams(-2, -2, Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL));
        LinearLayout r1 = hbox(), r2 = hbox();
        r1.setGravity(Gravity.TOP);
        // v2.10 "Disponi riquadri": panels are offset with translations, so their rows must not clip them.
        widgets.setClipChildren(false);
        r1.setClipChildren(false);
        r2.setClipChildren(false);
        setClipChildren(false);
        r1.setBaselineAligned(false);
        widgets.addView(r1, new LinearLayout.LayoutParams(-1, -2));
        widgets.addView(classicCustomBox, new LinearLayout.LayoutParams(-1, -2));
        LinearLayout.LayoutParams r2l = new LinearLayout.LayoutParams(-1, -2);
        r2l.topMargin = px(16);
        widgets.addView(r2, r2l);
        // "racing" is an extra first column, in a fixed-width slot. The row never grows past the
        // term box (widgetsWidth): weather, pc and ai share what remains, racing sits left of weather.
        raceBox = widget(r1, "racing", 0);
        raceBody = vbox();
        raceBox.addView(raceBody, new LinearLayout.LayoutParams(-1, -2));
        wxBox = widget(r1, act.getString(R.string.v29_weather), 16);
        statsColumn = vbox();
        statsColumn.setClipChildren(false);
        LinearLayout.LayoutParams statsLp = new LinearLayout.LayoutParams(px(sideColWidth(false)), -2);
        statsLp.leftMargin = px(16);
        r1.addView(statsColumn, statsLp);
        pcBox = widget(statsColumn, "omarchy · pc", 0);
        macBox = widget(statsColumn, "omarchy · mac", 0);
        macBox.setFocusable(false);
        ((LinearLayout.LayoutParams) macBox.getLayoutParams()).topMargin = px(16);
        macBox.addOnLayoutChangeListener((v, l, top, r, bottom, ol, ot, or, ob) -> {
            if (bottom - top != ob - ot && cfg != null && editPanel == null) post(() -> applyPanelPos(cfg));
        });
        BoxView ai = new BoxView(a, s, tf);
        ai.setLegend("ai credits · pc", px(14), px(18));
        ai.setFocusable(true);
        ai.focusBorder = true;
        LayoutParams aiLp = new LayoutParams(px(640), -2);
        aiLp.leftMargin = px(32);
        aiLp.topMargin = px(360);
        addView(ai, aiLp);
        // Keep the PC and Mac panels one column wide beside Weather.
        float colWidth = sideColWidth(false);
        LinearLayout.LayoutParams wxl = (LinearLayout.LayoutParams) wxBox.getLayoutParams();
        wxl.width = px(weatherColWidth(false));
        wxl.weight = 0f;
        for (View col : new View[]{raceBox, pcBox, macBox}) {
            LinearLayout.LayoutParams cl = (LinearLayout.LayoutParams) col.getLayoutParams();
            cl.width = px(colWidth);
            cl.weight = 0f;
        }
        r2.addView(new View(a), new LinearLayout.LayoutParams(0, 1, 2f));
        View gap = new View(a);
        r2.addView(gap, new LinearLayout.LayoutParams(px(32), 1));
        depBox = widget(r2, "deploys · pc", 0);
        ((LinearLayout.LayoutParams) depBox.getLayoutParams()).weight = 1f;
        // 2 columns + 1 gap left of the third column: weights 2 : 1 with a 32 px spacer ≈ 3 equal columns, 16 gaps
        this.aiBoxRef = ai;
        wxTemp = text("", 50, false);
        wxLine1 = line("");
        wxLine2 = line("");
        wxForecastRow = hbox();
        wxForecastRow.setGravity(Gravity.CENTER_VERTICAL);
        wxForecastRow.setBaselineAligned(false);
        wxBox.addView(wxTemp);
        wxBox.addView(wxLine1);
        wxBox.addView(wxLine2);
        LinearLayout.LayoutParams forecastRowLp = new LinearLayout.LayoutParams(-1, -2);
        forecastRowLp.topMargin = px(9);
        for (int i = 0; i < wxForecastCells.length; i++) {
            LinearLayout cell = vbox();
            cell.setGravity(Gravity.CENTER);
            TextView day = text("", 16, false);
            day.setGravity(Gravity.CENTER);
            ImageView icon = new ImageView(act);
            icon.setScaleType(ImageView.ScaleType.FIT_CENTER);
            TextView temps = text("", 16, false);
            temps.setGravity(Gravity.CENTER);
            LinearLayout.LayoutParams iconLp = new LinearLayout.LayoutParams(px(22), px(22));
            iconLp.gravity = Gravity.CENTER_HORIZONTAL;
            iconLp.topMargin = px(2);
            iconLp.bottomMargin = px(2);
            cell.addView(day, new LinearLayout.LayoutParams(-1, -2));
            cell.addView(icon, iconLp);
            cell.addView(temps, new LinearLayout.LayoutParams(-1, -2));
            wxForecastRow.addView(cell, new LinearLayout.LayoutParams(0, -2, 1f));
            wxForecastCells[i] = cell;
            wxForecastDays[i] = day;
            wxForecastIcons[i] = icon;
            wxForecastTemps[i] = temps;
        }
        wxForecastRow.setVisibility(GONE);
        wxBox.addView(wxForecastRow, forecastRowLp);
        pcBody = vbox();
        pcBox.addView(pcBody, new LinearLayout.LayoutParams(-1, -2));
        macBody = vbox();
        macBox.addView(macBody, new LinearLayout.LayoutParams(-1, -2));
        aiBody = vbox();
        aiScroll = new ScrollView(a);
        aiScroll.setFocusable(false);
        aiScroll.setDescendantFocusability(ViewGroup.FOCUS_BLOCK_DESCENDANTS);
        aiScroll.addView(aiBody, new ScrollView.LayoutParams(-1, -2));
        ai.addView(aiScroll, new LinearLayout.LayoutParams(-1, -2));
        ai.addOnLayoutChangeListener((v, l, top, r, bottom, ol, ot, or, ob) -> {
            if ((l != ol || top != ot || bottom != ob) && cfg != null && editPanel == null)
                post(() -> applyPanelPos(cfg));
        });
        term.addOnLayoutChangeListener((v, l, top, r, bottom, ol, ot, or, ob) -> {
            if (bottom != ob) post(this::positionLeftWidgets);
        });
        depBody = vbox();
        depBox.addView(depBody, new LinearLayout.LayoutParams(-1, -2));
        remoteRow = hbox();
        remoteRow.setGravity(Gravity.TOP);
        remoteRow.setBaselineAligned(false);
        remoteRow.setClipChildren(false);
        LinearLayout.LayoutParams r3l = new LinearLayout.LayoutParams(-1, -2);
        r3l.topMargin = px(16);
        widgets.addView(remoteRow, r3l);
        widgets.addOnLayoutChangeListener((v, l, top, r, bottom, ol, ot, or, ob) -> {
            if (bottom - top != ob - ot) post(() -> {
                positionRightWidgets();
                if (cfg != null && editPanel == null) applyPanelPos(cfg);
            });
        });
        for (int i = 0; i < remoteBox.length; i++) {
            remoteBox[i] = widget(remoteRow, "", i == 0 ? 0 : 16);
            remoteBox[i].setFocusable(false);   // read-only data: keep the D-pad path as it was
            remoteBody[i] = vbox();
            remoteBox[i].addView(remoteBody[i], new LinearLayout.LayoutParams(-1, -2));
        }
        remoteRow.setVisibility(GONE);
        wxBox.setOnClickListener(host::weatherMenu);
        ai.setOnClickListener(host::aiMenu);

        // ---- 3.4 app window: margins 32, padding 20×28 ----
        appWin = new BoxView(a, s, tf);
        appWin.addOnLayoutChangeListener((v, l, top, r, bottom, ol, ot, or, ob) -> {
            if (top != ot) post(() -> { positionLeftWidgets(); positionRightWidgets(); fitGrid(); });
        });
        addOnLayoutChangeListener((v, l, top, r, bottom, ol, ot, or, ob) -> {
            if (bottom - top != ob - ot && appWin.getVisibility() != VISIBLE) {
                post(() -> { positionLeftWidgets(); positionRightWidgets(); fitGrid(); });
            }
        });
        LayoutParams al = new LayoutParams(-1, -2, Gravity.BOTTOM);
        al.leftMargin = al.rightMargin = al.bottomMargin = px(32);
        addView(appWin, al);
        appWin.setClipChildren(false);
        appWin.setClipToPadding(false);
        FrameLayout head = new FrameLayout(a);
        appName = text("", 30, true);
        appName.setSingleLine(true);
        appName.setEllipsize(TextUtils.TruncateAt.END);
        head.addView(appName, new LayoutParams(-2, -2, Gravity.START | Gravity.CENTER_VERTICAL));
        appHints = text("", 18, false);
        head.addView(appHints, new LayoutParams(-2, -2, Gravity.END | Gravity.CENTER_VERTICAL));
        appWin.addView(head, new LinearLayout.LayoutParams(-1, -2));
        row = new RecyclerView(a);
        row.setClipChildren(false);
        row.setClipToPadding(false);
        row.setOverScrollMode(OVER_SCROLL_NEVER);
        row.setItemAnimator(null);
        row.setLayoutManager(new LinearLayoutManager(a, LinearLayoutManager.HORIZONTAL, false));
        rowAdapter = new TileAdapter(true, rowCols(0), row);   // bind() applies Layout → App size
        row.setAdapter(rowAdapter);
        LinearLayout.LayoutParams rl = new LinearLayout.LayoutParams(-1, -2);
        rl.topMargin = px(16);
        appWin.addView(row, rl);

        // ---- v2.13 Agent Desktop companion (io.github.tcballard.grokbot-desktop, MIT) ----
        grokbotBox = new BoxView(a, s, tf);
        grokbotBox.setLegend("grokbot", px(10), px(14));
        grokbotBox.setFocusable(true);
        grokbotBox.setClickable(true);
        grokbotBox.focusBorder = true;
        LinearLayout gbRow = hbox();
        gbRow.setGravity(Gravity.CENTER_VERTICAL);
        grokbotMark = new GrokbotMark(a);
        grokbotMark.setVisibility(GONE);
        grokbotEyes = text("[ ◉ ◉ ]", 20, true);
        grokbotText = text(" companion · ask", 18, false);
        grokbotText.setSingleLine(true);
        grokbotText.setEllipsize(TextUtils.TruncateAt.END);
        grokbotText.setMaxWidth(px(620));
        gbRow.addView(grokbotMark, new LinearLayout.LayoutParams(px(34), px(34)));
        gbRow.addView(grokbotEyes);
        gbRow.addView(grokbotText);
        grokbotBox.addView(gbRow);
        grokbotBox.setOnClickListener(v -> host.sys("grokbot-companion"));
        LayoutParams gbl = new LayoutParams(-2, -2, Gravity.END | Gravity.BOTTOM);
        gbl.rightMargin = px(36);
        gbl.bottomMargin = px(296);
        addView(grokbotBox, gbl);

        // ---- v2.10 workspaces 2-5: same v2.9 windows (square boxes, titles in the border) ----
        tvWin = window("tv");
        tvBody = vbox();
        tvWin.addView(tvBody, new LinearLayout.LayoutParams(-1, -2));
        appsWin = window("app");
        FrameLayout gh = new FrameLayout(a);
        gridName = text("", 30, true);
        gridName.setSingleLine(true);
        gh.addView(gridName, new LayoutParams(-2, -2, Gravity.START | Gravity.CENTER_VERTICAL));
        gridHints = text("", 18, false);
        gh.addView(gridHints, new LayoutParams(-2, -2, Gravity.END | Gravity.CENTER_VERTICAL));
        appsWin.addView(gh, new LinearLayout.LayoutParams(-1, -2));
        grid = new RecyclerView(a);
        grid.setClipChildren(false);
        grid.setClipToPadding(false);
        grid.setPadding(px(8), px(12), px(8), px(12));
        grid.setOverScrollMode(OVER_SCROLL_NEVER);
        grid.setItemAnimator(null);
        grid.setLayoutManager(new androidx.recyclerview.widget.GridLayoutManager(a, 7));
        gridAdapter = new TileAdapter(false, 7, grid);
        grid.setAdapter(gridAdapter);
        LinearLayout.LayoutParams gl = new LinearLayout.LayoutParams(-1, 0, 1f);
        gl.topMargin = px(8);
        appsWin.addView(grid, gl);
        ((LayoutParams) appsWin.getLayoutParams()).height = -1;
        pcWin = window("pc");
        pcPaneBody = vbox();
        pcWin.addView(pcPaneBody, new LinearLayout.LayoutParams(-1, -2));
        sysWin = window(act.getString(R.string.v29_system));
        sysBody = vbox();
        sysWin.addView(sysBody, new LinearLayout.LayoutParams(-1, -2));
    }

    /** A full-width v2.9 window under the bar for workspaces 2-5 (hidden until its workspace is shown). */
    private BoxView window(String title) {
        BoxView b = new BoxView(act, s, tf);
        b.setLegend(title, px(20), px(28));
        b.setClipChildren(false);
        b.setClipToPadding(false);
        LayoutParams l = new LayoutParams(-1, -2);
        l.leftMargin = l.rightMargin = l.bottomMargin = px(32);
        l.topMargin = px(76);
        b.setVisibility(GONE);
        addView(b, l);
        return b;
    }

    private BoxView aiBoxRef;

    // ---------------------------------------------------------------------------------------------------------

    int px(float v) {
        return Math.round(v * s);
    }

    private LinearLayout hbox() {
        LinearLayout l = new LinearLayout(act);
        l.setOrientation(LinearLayout.HORIZONTAL);
        l.setGravity(Gravity.CENTER_VERTICAL);
        return l;
    }

    private LinearLayout vbox() {
        LinearLayout l = new LinearLayout(act);
        l.setOrientation(LinearLayout.VERTICAL);
        return l;
    }

    /** Text scale for the large workspace-4 widgets (1 elsewhere). */
    private float big = 1f;

    private TextView text(String v, float sizePx, boolean bold) {
        TextView tv = new TextView(act);
        tv.setText(v);
        tv.setTypeface(bold ? tfBold : tf);
        tv.setTextSize(TypedValue.COMPLEX_UNIT_PX, sizePx * s * big);
        tv.setIncludeFontPadding(false);
        return tv;
    }

    private TextView line(String v) {
        TextView tv = text(v, 19, false);
        tv.setSingleLine(true);
        tv.setEllipsize(TextUtils.TruncateAt.END);
        LinearLayout.LayoutParams l = new LinearLayout.LayoutParams(-1, -2);
        l.topMargin = px(6);
        tv.setLayoutParams(l);
        return tv;
    }

    private BoxView widget(LinearLayout parent, String title, int gapLeft) {
        BoxView b = new BoxView(act, s, tf);
        b.setLegend(title, px(14), px(18));
        b.setFocusable(true);
        b.focusBorder = true;
        LinearLayout.LayoutParams l = new LinearLayout.LayoutParams(0, -2, 1f);
        l.leftMargin = px(gapLeft);
        parent.addView(b, l);
        return b;
    }

    private View iconButton(int res, int boxPx, int iconPx) {
        FrameLayout f = new FrameLayout(act);
        f.setFocusable(true);
        f.setClickable(true);
        ImageView iv = new ImageView(act);
        iv.setImageResource(res);
        f.addView(iv, new LayoutParams(px(iconPx), px(iconPx), Gravity.CENTER));
        f.setLayoutParams(new LinearLayout.LayoutParams(px(boxPx), px(44)));
        f.setBackground(new Underline());
        return f;
    }

    /** Waybar focus/active marker: 3 px accent underline (no rounding). */
    private final class Underline extends Drawable {
        private final Paint p = new Paint();

        @Override
        public void draw(@NonNull android.graphics.Canvas c) {
            int[] st = getState();
            boolean on = false;
            for (int x : st) if (x == android.R.attr.state_focused) on = true;
            if (!on) return;
            p.setColor(t != null ? accent() : Color.WHITE);
            android.graphics.Rect b = getBounds();
            c.drawRect(b.left + px(4), b.bottom - px(3), b.right - px(4), b.bottom, p);
        }

        @Override
        public boolean isStateful() {
            return true;
        }

        @Override
        protected boolean onStateChange(int[] state) {
            invalidateSelf();
            return true;
        }

        @Override
        public void setAlpha(int a) {
        }

        @Override
        public void setColorFilter(android.graphics.ColorFilter cf) {
        }

        @Override
        public int getOpacity() {
            return android.graphics.PixelFormat.TRANSLUCENT;
        }
    }

    private void open(android.content.Intent i) {
        try {
            act.startActivity(i.addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK));
        } catch (Exception ignored) {
        }
    }

    private String logoText() {
        try (InputStream in = act.getAssets().open("saver/screensaver-tv.txt")) {
            byte[] b = new byte[in.available()];
            int n = in.read(b);
            String txt = new String(b, 0, Math.max(0, n), StandardCharsets.UTF_8);
            return txt.replaceAll("\\s+$", "");
        } catch (Exception e) {
            return "OMARCHY TV";
        }
    }

    // ---- alpha rules (spec §2): windows = opacity, bar = +0.10 (max 0.95), tiles = −0.15 (min 0.30); no blur
    // below Android 12 → +0.10 everywhere. ----

    static float opacity(LauncherConfig c) {
        return 1f - Math.max(5, Math.min(60, c.transparency)) / 100f;
    }

    static float noBlur() {
        return Build.VERSION.SDK_INT < 31 ? 0.10f : 0f;
    }

    // ---------------------------------------------------------------------------------------------------------

    private int accent() {
        return liveAccent ? uiAccent : (t != null ? t.accent : 0xFFFFFFFF);
    }

    private int accent2() {
        return liveAccent ? uiAccent2 : (t != null ? t.accent2 : 0xFFFFFFFF);
    }

    /** Accents from the Radiomarchy fractals wallpaper (already contrast-adjusted). */
    void applyFractalAccent(int a, int a2) {
        if (t == null) return;
        if (liveAccent && a == uiAccent && a2 == uiAccent2) return;
        liveAccent = true;
        uiAccent = a;
        uiAccent2 = a2;
        colorizeAccents();
    }

    void clearFractalAccent() {
        if (!liveAccent) return;
        liveAccent = false;
        if (t != null) colorizeAccents();
    }

    /** Top bar, widget borders/titles, tile focus: the live (or theme) accent. */
    private void colorizeAccents() {
        if (t == null || cfg == null) return;
        float op = opacity(cfg), nb = noBlur();
        int winBg = Theme.withAlpha(t.bg, Math.min(0.98f, op + nb));
        int acc = accent(), acc2 = accent2();
        if (ws != null) {
            for (int i = 0; i < ws.length; i++) {
                if (ws[i] == null || cfg == null) continue;
                boolean on = cfg.workspaceAt(i + 1) == activeWs;
                ws[i].setTextColor(on ? acc : t.fg);
            }
        }
        for (BoxView b : new BoxView[]{term, wxBox, pcBox, macBox, aiBoxRef, depBox, raceBox, appWin, tvWin, appsWin, pcWin, sysWin, grokbotBox}) {
            if (b != null) b.setColors(winBg, t.muted, acc, t.readableText(t.cyan));
        }
        if (barSpacex != null) barSpacex.setTextColor(acc2);
        if (grokbotEyes != null) grokbotEyes.setTextColor(acc);
        if (remoteBox != null) for (BoxView b : remoteBox) if (b != null) b.setColors(winBg, t.muted, acc, t.readableText(t.cyan));
        if (gridName != null) gridName.setTextColor(acc);
        if (termLogo != null) termLogo.setTextColor(acc);
        if (appName != null) appName.setTextColor(acc);
        if (wxTemp != null) wxTemp.setTextColor(acc);
        invalidate();
    }

        /** Re-reads config and theme and redraws everything (resume, theme push, settings change). */
    void bind(LauncherConfig c, AppAdapter apps) {
        cfg = c;
        t = Theme.cur();
        wgrid.set(c != null ? c.gridWidgets : null, t);
        if (c != null) {
            int totalPages = com.omarchytv.home.link.HomePages.total(c.pagesRoot);
            if (savedWidgetPage >= 0) {
                widgetPage = savedWidgetPage <= totalPages ? savedWidgetPage : 0;
            } else if (widgetPage == 0 && c.homeStartPage > 0 && hasWidgetPages() && c.homeStartPage <= totalPages) {
                widgetPage = c.homeStartPage;
                savedWidgetPage = widgetPage;
                com.omarchytv.home.link.HomePages.shown = widgetPage;
            }
            if (widgetPage > 0 && widgetPage > totalPages) widgetPage = 0;
            renderClassicCustomWidgets(c);
        }
        if (c != null) {   // #158 tv_page_show: an agent asked for a page (once per request; not the old one at start)
            if (agentShowSeen < 0) agentShowSeen = c.widgetPageShowAt;
            else if (c.widgetPageShowAt > agentShowSeen) {
                agentShowSeen = c.widgetPageShowAt;
                int p = c.widgetPageCurrent;
                post(() -> {
                    if (activeWs != 1) host.showWorkspace(1);
                    showWidgetPage(p, "agent");
                });
            }
        }
        if (c == null || !FractalLayer.is(c.wallpaper)) liveAccent = false;
        this.apps = apps;
        float op = opacity(c), nb = noBlur();
        int winBg = Theme.withAlpha(t.bg, Math.min(0.98f, op + nb));
        bar.setBackgroundColor(Theme.withAlpha(t.bg, Math.min(0.95f, op + 0.10f) + nb > 0.98f ? 0.98f : Math.min(0.95f, op + 0.10f) + nb));
        clock.setTextColor(t.fgBright);
        for (int i = 0; i < 5; i++) {
            boolean on = c.workspaceAt(i + 1) == activeWs;
            ws[i].setTextColor(on ? accent() : t.fg);
            ws[i].setTypeface(on ? tfBold : tf);
            ws[i].setPaintFlags(on ? ws[i].getPaintFlags() | Paint.UNDERLINE_TEXT_FLAG : ws[i].getPaintFlags() & ~Paint.UNDERLINE_TEXT_FLAG);
            ws[i].setVisibility(c.workspaceAt(i + 1) > 0 ? VISIBLE : GONE);
            ws[i].setText(c.workspaceNamesInBar && c.workspaceAt(i + 1) > 0 ? c.workspaceName(c.workspaceAt(i + 1)) : String.valueOf(i + 1));
        }
        tint(menuBtn, t.fgBright);
        for (View b : barIcons) tint(b, t.fgBright);
        tip.setBackgroundColor(Theme.withAlpha(t.bg, 0.98f));
        tip.setTextColor(t.fgBright);
        for (BoxView b : new BoxView[]{term, wxBox, pcBox, macBox, aiBoxRef, depBox, raceBox, appWin, tvWin, appsWin, pcWin, sysWin, grokbotBox}) b.setColors(winBg, t.muted, accent(), t.readableText(t.cyan));
        barSpacex.setTextColor(accent2());
        barSpacex.setVisibility(c.pluginSpacexTv ? VISIBLE : GONE);
        grokbotEyes.setTextColor(accent());
        grokbotText.setTextColor(t.fgBright);
        boolean mirrored = c.grokbotBotName != null && !c.grokbotBotName.isEmpty();
        grokbotMark.setVisibility(VISIBLE);   // v2.13: Grok Bot's ball when nothing is mirrored
        grokbotEyes.setVisibility(GONE);
        grokbotMark.set(mirrored ? c.grokbotBotShape : "orb", mirrored && c.grokbotBotFill != 0 ? c.grokbotBotFill : GrokbotMark.GROKBOT_ORANGE);
        String gbMsg = c.grokbotMessage != null && !c.grokbotMessage.isEmpty() ? c.grokbotMessage : null;
        grokbotText.setText(mirrored ? "  " + c.grokbotBotName + (gbMsg != null ? ": " + gbMsg : " · ask")
                : gbMsg != null ? " " + gbMsg : " companion · ask");
        // The floating face is the one companion: this "companion · ask" tile only stands in when it is off.
        grokbotBox.setVisibility(activeWs == 1 && c.wGrokbot && CompanionPlacement.homeTile(c.pluginGrokbot, c.companionOverlay) ? VISIBLE : GONE);
        for (BoxView b : remoteBox) b.setColors(winBg, t.muted, accent(), t.readableText(t.cyan));
        // v2.10: every home widget can be switched off (Settings → Widgets); the clock lives only in the bar.
        wxBox.setVisibility(c.wWeather ? VISIBLE : GONE);
        pcBox.setVisibility(c.wPc ? VISIBLE : GONE);
        aiBoxRef.setVisibility(showAiNow(activeWs, c) ? VISIBLE : GONE);   // #192 + unpaired hiding
        raceBox.setVisibility(c.wRacing ? VISIBLE : GONE);
        // weather is the row's first panel when racing is off: no gap in front of it then
        LinearLayout.LayoutParams wxl = (LinearLayout.LayoutParams) wxBox.getLayoutParams();
        wxl.leftMargin = c.wRacing ? px(16) : 0;
        wxBox.setLayoutParams(wxl);
        LayoutParams wl = (LayoutParams) widgets.getLayoutParams();
        wl.width = px(widgetsWidth(c.wRacing));
        widgets.setLayoutParams(wl);
        applyRaceColumns(c.wRacing);
        term.setVisibility(classicPanel(activeWs, widgetPage, c.wTerm) ? VISIBLE : GONE);   // #192
        appWin.setVisibility(activeWs == 1 && c.wApps ? VISIBLE : GONE);
        if (!c.wApps && zone(act.getCurrentFocus()) == 2) focusDefault();
        post(() -> { positionLeftWidgets(); positionRightWidgets(); fitGrid(); });
        if (editPanel == null) post(() -> applyPanelPos(c));
        gridName.setTextColor(accent());
        gridHints.setTextColor(t.fg);
        gridHints.setText(gridHintsText());
        term.setLegend(null, px(18), px(22));
        appWin.setLegend(null, px(20), px(28));
        // fastfetch
        SpannableStringBuilder p = new SpannableStringBuilder();
        span(p, c.promptUser + "@" + c.promptHost, t.readableText(t.green));
        span(p, ":", t.fg);
        span(p, "~", t.accent);
        span(p, "$ ", t.fg);
        int cs = p.length();
        p.append("█");
        cursorSpan = new ForegroundColorSpan(t.fg);
        p.setSpan(cursorSpan, cs, p.length(), android.text.Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        promptText = p;
        termPrompt.setText(p, TextView.BufferType.SPANNABLE);
        termLogo.setTextColor(t.accent);
        appName.setTextColor(t.accent);
        appHints.setTextColor(t.fg);
        updateRowHeader();
        rowAdapter.cols = rowCols(c.columns);
        // grokbot sits just above the app window: follow its height (296 px fits the 6-per-row tiles)
        LayoutParams gbl = (LayoutParams) grokbotBox.getLayoutParams();
        gbl.bottomMargin = px(296) + rowAdapter.tileH(rowAdapter.cols) - rowAdapter.tileH(6);
        grokbotBox.setLayoutParams(gbl);
        rowAdapter.notifyDataSetChanged();
        gridAdapter.notifyDataSetChanged();
        refresh();
        buildWorkspace();
    }

    private static void tint(View b, int color) {
        View iv = ((ViewGroup) b).getChildAt(0);
        if (iv instanceof ImageView) ((ImageView) iv).setColorFilter(color);
    }

    private static void span(SpannableStringBuilder b, String s, int color) {
        int st = b.length();
        b.append(s);
        b.setSpan(new ForegroundColorSpan(color), st, b.length(), 0);
    }

    /**
     * v2.15 (#80): the PC pushed new data (AI credits, link panes) without changing the layout: take the new config and
     * redraw the widgets in place. Before, the ai credits pane kept the old numbers until Home was pressed.
     */
    void data(LauncherConfig c) {
        if (c == null) return;
        cfg = c;
        wgrid.set(c.gridWidgets, t);
        int totalPages = com.omarchytv.home.link.HomePages.total(c.pagesRoot);
        if (widgetPage > 0 && widgetPage > totalPages) showWidgetPage(0, "remote");
        else {
            wnav.set(widgetPages(), widgetPage, t);
            if (widgetPage > 0) fitGrid();
        }
        if (agentShowSeen < 0) agentShowSeen = c.widgetPageShowAt;
        else if (c.widgetPageShowAt > agentShowSeen) {
            agentShowSeen = c.widgetPageShowAt;
            int p = c.widgetPageCurrent;
            post(() -> {
                if (activeWs != 1) host.showWorkspace(1);
                showWidgetPage(p, "agent");
            });
        }
        renderClassicCustomWidgets(c);
        refresh();
    }

    /** #210: render custom grid widgets marked classicHome=true neatly in the Classic Home column. */
    private void renderClassicCustomWidgets(LauncherConfig c) {
        if (classicCustomBox == null || t == null) return;
        classicCustomBox.removeAllViews();
        JSONArray cw = com.omarchytv.home.link.HomeWidgets.classicHomeWidgets(c != null ? c.gridWidgets : null);
        if (cw.length() == 0) {
            classicCustomBox.setVisibility(GONE);
            return;
        }
        classicCustomBox.setVisibility(VISIBLE);
        for (int i = 0; i < cw.length(); i++) {
            JSONObject w = cw.optJSONObject(i);
            if (w == null) continue;
            JSONObject d = w.optJSONObject("data");
            if (d == null) d = new JSONObject();
            BoxView card = new BoxView(act, s, tf);
            String title = w.optString("title", w.optString("id", "widget"));
            String icon = w.optString("icon", "");
            card.setLegend(icon.isEmpty() ? title : icon + " " + title, px(14), px(18));
            card.setColors(Color.argb(224, Color.red(t.bg), Color.green(t.bg), Color.blue(t.bg)), t.muted, accent(), t.readableText(t.cyan));
            String type = w.optString("type", "");
            String bodyText = "";
            if ("stat".equals(type)) {
                bodyText = d.optString("value", "") + (d.optString("unit", "").isEmpty() ? "" : " " + d.optString("unit", ""));
                if (!d.optString("delta", "").isEmpty()) bodyText += "  (" + d.optString("delta") + ")";
            } else if ("text".equals(type)) {
                bodyText = d.optString("text", "");
            } else if ("list".equals(type)) {
                JSONArray items = d.optJSONArray("items");
                StringBuilder sb = new StringBuilder();
                for (int k = 0; items != null && k < items.length() && k < 4; k++) {
                    JSONObject it = items.optJSONObject(k);
                    if (it == null) continue;
                    if (sb.length() > 0) sb.append("\n");
                    sb.append(it.optString("label", "")).append("  ").append(it.optString("value", ""));
                }
                bodyText = sb.toString();
            } else {
                bodyText = type;
            }
            TextView tv = text(bodyText, 18, "stat".equals(type));
            tv.setTextColor("stat".equals(type) ? t.fgBright : t.fg);
            tv.setSingleLine(false);
            tv.setMaxLines(4);
            card.addView(tv);
            LinearLayout.LayoutParams cl = new LinearLayout.LayoutParams(px(weatherColWidth(c.wRacing)), -2);
            cl.topMargin = px(16);
            classicCustomBox.addView(card, cl);
        }
    }

    /** Clock, fastfetch line, widgets; cheap (in-memory reads + small cached files). */
    void refresh() {
        if (cfg == null) return;
        Locale loc = !"auto".equals(cfg.language) && !cfg.language.isEmpty() ? new Locale(cfg.language) : Locale.getDefault();
        String d = new SimpleDateFormat("EEE d MMM", loc).format(new Date()).replace(".", "").toLowerCase(loc);
        String h = new SimpleDateFormat(android.text.format.DateFormat.is24HourFormat(act) ? "HH:mm" : "h:mm a", loc).format(new Date());
        clock.setText(d + "  " + h);
        if (onAirPill != null) {
            boolean showAir = cfg.onAir && OnAir.isActive();
            onAirPill.setVisibility(showAir ? VISIBLE : GONE);
            if (showAir) {
                onAirPill.setText(OnAir.bannerText(true, OnAir.isMic(), OnAir.isCamera(), act.getString(R.string.on_air_banner)));
                onAirPill.setTextColor(0xFFFFFFFF);
                GradientDrawable pillBg = new GradientDrawable();
                pillBg.setColor(0xFFD32F2F);
                pillBg.setCornerRadius(px(6));
                onAirPill.setBackground(pillBg);
            }
        }
        int[] shift = OledCare.pixelShift(System.currentTimeMillis(), cfg.oledPanel);
        clock.setTranslationX(px(shift[0]));
        clock.setTranslationY(px(shift[1]));
        if (editPanel == null) {
            widgets.setTranslationX(px(shift[0]));
            widgets.setTranslationY(px(shift[1]));
        }
        long up = SystemClock.elapsedRealtime() / 60_000L;
        SpannableStringBuilder info = new SpannableStringBuilder();
        span(info, act.getString(R.string.v29_theme) + " ", t.accent);
        span(info, t.name + "\n", t.fg);
        span(info, act.getString(R.string.v29_net) + " ", t.accent);
        span(info, host.wifiName() + "\n", t.fg);
        span(info, act.getString(R.string.v29_up) + " ", t.accent);
        span(info, (up / 60 > 0 ? (up / 60) + " h " : "") + (up % 60) + " min", t.fg);
        termInfo.setText(info);
        updateWeather();
        updatePc(pcBody, depBody, depBox, cfg.wDeploys);
        nativeDetails(pcBody, nativePane("native-pc-details"), false);
        JSONObject mac = nativePane("native-mac");
        macBox.setVisibility(cfg.wPc && mac != null ? VISIBLE : GONE);
        macBody.removeAllViews();
        nativeMac(mac);
        if (mac != null && macBody.getChildCount() == 0) macBody.addView(line(act.getString(R.string.native_unavailable)));
        aiBoxRef.setVisibility(showAiNow(activeWs, cfg) ? VISIBLE : GONE);
        updateAi(aiBody);
        post(this::positionLeftWidgets);
        updateRacing();
        updateRemote();
        if (activeWs == 4) buildWorkspace();
    }

    /** Y coordinate of the bottom dock's top edge, or the bottom margin when the Home app bar is hidden. */
    static int dockTop(boolean visible, int appTop, float appTranslationY, int homeHeight, int bottomInset) {
        if (visible) return appTop > 0 ? Math.round(appTop + appTranslationY) : 0;
        return homeHeight > 0 ? Math.max(0, homeHeight - bottomInset) : 0;
    }

    private int dockTop() {
        return dockTop(appWin.getVisibility() == VISIBLE, appWin.getTop(), appWin.getTranslationY(), getHeight(), px(16));
    }

    private void positionLeftWidgets() {
        if (cfg == null) return;
        int termTop = Math.round(term.getTop() + term.getTranslationY());
        int top = term.isShown() && term.getBottom() > 0
                ? Math.round(term.getBottom() + term.getTranslationY()) + px(16) : px(76);
        int left = term.isShown() ? Math.round(term.getLeft() + term.getTranslationX()) : px(32);
        left = Math.max(0, Math.min(Math.max(0, getWidth() - px(640)), left));
        int dockTop = dockTop();
        int padding = aiBoxRef.getPaddingTop() + aiBoxRef.getPaddingBottom();
        boolean above = term.isShown() && dockTop > 0
                && dockTop - px(16) - top < padding + px(30);
        if (above) top = Math.max(barHeight() + px(16), termTop - px(16) - padding - aiContentHeight());
        LayoutParams lp = (LayoutParams) aiBoxRef.getLayoutParams();
        if (lp.topMargin != top || lp.leftMargin != left) {
            lp.topMargin = top; lp.leftMargin = left; aiBoxRef.setLayoutParams(lp);
        }
        if (dockTop <= 0) return;
        int bottom = above ? termTop : dockTop;
        int available = Math.max(0, bottom - px(16) - top
                - Math.round(aiBoxRef.getTranslationY())
                - aiBoxRef.getPaddingTop() - aiBoxRef.getPaddingBottom());
        int height = aiContentHeight() > available ? available : -2;
        LinearLayout.LayoutParams bodyLp = (LinearLayout.LayoutParams) aiScroll.getLayoutParams();
        if (bodyLp.height != height) { bodyLp.height = height; aiScroll.setLayoutParams(bodyLp); }
    }

    private int aiContentHeight() {
        int width = Math.max(0, px(640) - aiBoxRef.getPaddingLeft() - aiBoxRef.getPaddingRight());
        aiBody.measure(MeasureSpec.makeMeasureSpec(width, MeasureSpec.EXACTLY),
                MeasureSpec.makeMeasureSpec(0, MeasureSpec.UNSPECIFIED));
        return aiBody.getMeasuredHeight();
    }

    private void positionRightWidgets() {
        int dockTop = dockTop();
        if (cfg == null || !rightScroll.isShown() || dockTop <= 0 || widgets.getWidth() <= 0) return;
        int available = Math.max(0, dockTop - rightScroll.getTop() - px(16));
        boolean overflow = widgets.getHeight() > available;
        LayoutParams lp = (LayoutParams) rightScroll.getLayoutParams();
        int height = available;
        if (lp.height != height) { lp.height = height; rightScroll.setLayoutParams(lp); }
        if (!overflow && rightScroll.isFocused()) focusApp(lastApp);
        rightScroll.setFocusable(overflow && available > 0);
    }

    static boolean reservedPane(String id) {
        return "native-pc-details".equals(id) || "native-mac".equals(id) || "native-ai".equals(id);
    }

    private JSONObject nativePane(String id) {
        JSONObject cache = RemotePanes.cached(act, cfg.remotePanesUrl);
        JSONArray panes = cache != null ? cache.optJSONArray("panes") : null;
        long now = System.currentTimeMillis() / 1000L;
        for (int i = 0; panes != null && i < panes.length(); i++) {
            JSONObject p = panes.optJSONObject(i);
            if (p != null && id.equals(p.optString("id"))
                    && now - RemotePanes.paneAt(cache, p) <= 2L * p.optInt("ttl", 180)) return p;
        }
        return null;
    }

    private float nativeAlpha(JSONObject pane) {
        JSONObject cache = RemotePanes.cached(act, cfg.remotePanesUrl);
        if (pane == null || cache == null) return 1f;
        return System.currentTimeMillis() / 1000L - RemotePanes.paneAt(cache, pane) > pane.optInt("ttl", 180) ? 0.55f : 1f;
    }

    /**
     * A fresh native-ai pane with no rows must not hide the AI credits a connected PC paired over Link: those
     * still show, and "unavailable" is only for a PC with nothing paired.
     */
    static boolean pairedAiBehindEmptyPane(int nativeRows, boolean connected, boolean pairedCredits) {
        return nativeRows == 0 && connected && pairedCredits;
    }

    /**
     * AI credits sit below the terminal, outside the widget rows: Down from it goes to Deploys whenever Deploys is
     * on screen and can take focus, else to the dock.
     */
    static boolean aiDownToDeploys(boolean fromAi, boolean deploysShown, boolean deploysFocusable) {
        return fromAi && deploysShown && deploysFocusable;
    }

    static double nativePercent(String value) {
        String number = value.split("\\|", 2)[0].trim();
        if (!number.matches("[0-9]+(?:\\.[0-9]+)?%?")) return -1;
        if (number.endsWith("%")) number = number.substring(0, number.length() - 1);
        try {
            double n = Double.parseDouble(number);
            return Double.isFinite(n) && n >= 0 && n <= 100 ? n : -1;
        } catch (NumberFormatException e) { return -1; }
    }

    private void nativeMac(JSONObject pane) { nativeDetails(macBody, pane, true); }

    private void nativeDetails(LinearLayout body, JSONObject pane, boolean mac) {
        int first = body.getChildCount();
        JSONArray lines = pane != null ? pane.optJSONArray("lines") : null;
        for (int i = 0; lines != null && i < lines.length(); i++) {
            JSONObject entry = lines.optJSONObject(i);
            if (entry == null) continue;
            String label = entry.optString("label"), value = entry.optString("value");
            if (mac && ("cpu".equals(label) || "ram".equals(label))) {
                double percent = nativePercent(value);
                if (percent >= 0) {
                    body.addView(barRow(label, 4, percent / 100, "cpu".equals(label) ? t.green : t.yellow,
                            12, Math.round(percent) + "%"));
                    continue;
                }
            }
            SpannableStringBuilder detail = new SpannableStringBuilder();
            span(detail, String.format(Locale.ROOT, "%-8s  ", label), t.accent);
            span(detail, value, t.fg);
            TextView detailRow = line("");
            detailRow.setText(detail);
            body.addView(detailRow);
        }
        float alpha = nativeAlpha(pane);
        for (int i = first; i < body.getChildCount(); i++) body.getChildAt(i).setAlpha(alpha);
    }

    /** v2.15 (#115): a fetched pane's picture, decoded down to the pane's width; false when it can't be read. */
    private boolean remoteImage(LinearLayout body, java.io.File f) {
        if (!f.isFile() || f.length() > RemotePanes.MAX_IMAGE) return false;
        try {
            android.graphics.BitmapFactory.Options o = new android.graphics.BitmapFactory.Options();
            o.inJustDecodeBounds = true;
            android.graphics.BitmapFactory.decodeFile(f.getPath(), o);
            int want = px(360), s = 1;
            while (o.outWidth / (s * 2) >= want) s *= 2;
            o = new android.graphics.BitmapFactory.Options();
            o.inSampleSize = s;
            android.graphics.Bitmap bm = android.graphics.BitmapFactory.decodeFile(f.getPath(), o);
            if (bm == null) return false;
            ImageView iv = new ImageView(act);
            iv.setImageBitmap(bm);
            iv.setAdjustViewBounds(true);
            iv.setScaleType(ImageView.ScaleType.FIT_CENTER);
            body.addView(iv, new LinearLayout.LayoutParams(-1, -2));
            return true;
        } catch (Throwable e) {   // a broken or huge picture never takes Home down
            return false;
        }
    }

    /** Fetched panes (RemotePanes): "label … value" rows, value green/red by tone; dim after ttl, gone after 2 x ttl. */
    private void updateRemote() {
        JSONObject cache = RemotePanes.cached(act, cfg.remotePanesUrl);
        JSONArray panes = cache != null ? cache.optJSONArray("panes") : null;
        long now = System.currentTimeMillis() / 1000L;
        // v2.21: the panes the PC pushes (PUT /v1/widgets: rooms, widgets.json) share this row after the fetched ones;
        // the "pc" pane is the PC box above, so it is not repeated here.
        List<JSONObject> list = new ArrayList<>();
        List<Long> ages = new ArrayList<>();
        for (int i = 0; panes != null && i < panes.length(); i++) {
            JSONObject p = panes.optJSONObject(i);
            if (p == null || reservedPane(p.optString("id"))) continue;
            list.add(p);
            ages.add(now - RemotePanes.paneAt(cache, p));
        }
        for (JSONObject p : pcPaneObjects(cfg)) {
            list.add(p);
            long at = p.optLong("at", 0L);
            ages.add(at > 0 ? now - at : 0L);
        }
        int shown = 0, next = 0;
        for (int i = 0; i < remoteBox.length; i++) {
            JSONObject p = null;
            long age = 0;
            while (next < list.size()) {   // the first panes still fresh enough fill the 3 boxes
                JSONObject c = list.get(next);
                long a = ages.get(next++);
                if (a <= 2L * c.optInt("ttl", 180)) {
                    p = c;
                    age = a;
                    break;
                }
            }
            boolean show = p != null && activeWs == 1;
            remoteBox[i].setVisibility(show ? VISIBLE : GONE);
            remoteBody[i].removeAllViews();
            if (!show) continue;
            shown++;
            remoteBox[i].setLegend(p.optString("title", p.optString("id")).toLowerCase(Locale.getDefault()), px(14), px(18));
            remoteBody[i].setAlpha(age > p.optInt("ttl", 180) ? 0.55f : 1f);
            if (!p.optString("image").isEmpty() && remoteImage(remoteBody[i], new java.io.File(act.getFilesDir(), p.optString("image")))) continue;
            JSONArray lines = p.optJSONArray("lines");
            for (int k = 0; lines != null && k < lines.length(); k++) {
                JSONObject l = lines.optJSONObject(k);
                if (l == null) continue;
                LinearLayout r = hbox();
                TextView n = text(l.optString("label"), REMOTE_TEXT, false);
                n.setTextColor(t.fg);
                n.setSingleLine(true);
                n.setEllipsize(TextUtils.TruncateAt.END);
                r.addView(n, new LinearLayout.LayoutParams(0, -2, 1f));
                String tone = l.optString("tone");
                TextView v = text(l.optString("value"), REMOTE_TEXT, false);
                v.setTextColor("up".equals(tone) ? t.green : "down".equals(tone) ? t.red : t.fgBright);
                v.setSingleLine(true);
                LinearLayout.LayoutParams vl = new LinearLayout.LayoutParams(-2, -2);
                vl.leftMargin = px(12);
                r.addView(v, vl);
                LinearLayout.LayoutParams ll = new LinearLayout.LayoutParams(-1, -2);
                ll.topMargin = px(k == 0 ? 0 : 8);
                remoteBody[i].addView(r, ll);
            }
        }
        remoteRow.setVisibility(shown > 0 ? VISIBLE : GONE);
        // With the widgets above switched off, the row moves up to the top (aligned with the fastfetch box).
        View row2 = (View) depBox.getParent();
        row2.setVisibility(depBox.getVisibility());
        boolean above = raceBox.getVisibility() == VISIBLE || wxBox.getVisibility() == VISIBLE || pcBox.getVisibility() == VISIBLE
                || aiBoxRef.getVisibility() == VISIBLE || depBox.getVisibility() == VISIBLE;
        LinearLayout.LayoutParams rl = (LinearLayout.LayoutParams) remoteRow.getLayoutParams();
        int top = above ? px(16) : 0;
        if (rl.topMargin != top) {
            rl.topMargin = top;
            remoteRow.setLayoutParams(rl);
        }
        post(this::positionRightWidgets);
    }

    /** v2.21 the PC's pushed panes as the same JSON shape as fetched ones (id, title, ttl, at, lines[label,value]). */
    static List<JSONObject> pcPaneObjects(LauncherConfig cfg) {
        List<JSONObject> out = new ArrayList<>();
        if (!cfg.pcPanesOn) return out;
        for (LauncherConfig.PcPane pp : cfg.pcPanes) {
            if ("pc".equals(pp.id) || reservedPane(pp.id) || cfg.hiddenPcPanes.contains(pp.id)) continue;
            try {
                JSONArray ls = new JSONArray();
                for (String[] l : pp.lines) ls.put(new JSONObject().put("label", l[0]).put("value", l[1]));
                out.add(new JSONObject().put("id", pp.id).put("title", pp.title).put("ttl", pp.ttl)
                        .put("at", pp.at > 0 ? pp.at : cfg.widgetsAt).put("lines", ls));
            } catch (org.json.JSONException ignored) {
            }
        }
        return out;
    }

    /** Fetched panes are read from across the room: larger than the 19 px widget text. */
    private static final float REMOTE_TEXT = 24;

    // ---- racing: remaining 2026 F1 / MotoGP weekends (widget) and a countdown to the next session (bar) ----

    /** What the bar counts down to; recomputed on refresh() and when the session it shows is over. */
    private Racing.Next nextRace;

    private final Runnable raceTick = new Runnable() {
        @Override
        public void run() {
            tickRaceBar();
            tickRadioBar();
            tickRaceNext();
            postDelayed(this, 1000 - System.currentTimeMillis() % 1000 + 5);   // on the second, like a clock
        }
    };

    /**
     * #192: the classic Home panels (the terminal and "ai credits · pc") show on workspace 1 only on its classic page.
     * A widget page hides them; bind() used to show them again because it checked the workspace only.
     */
    /** Hide PC-dependent AI credits while no PC is paired (unless a native-ai pane or cached credits exist). */
    static boolean showAiPanel(int ws, int page, boolean wAi, boolean pcPaired, boolean hasNativeAi, boolean hasAiData) {
        if (!classicPanel(ws, page, wAi)) return false;
        return pcPaired || hasNativeAi || hasAiData;
    }

    /** Public pairing QR payload for this TV (repository skill page + optional LAN fragment, never a token). */
    static String pairingQrPayload(String baseUrl, String lanIp, int port) {
        String base = baseUrl == null || baseUrl.isEmpty() ? SkillQr.BASE : baseUrl;
        return SkillQr.thisTv(base, lanIp, port);
    }

    private boolean showAiNow(int ws, LauncherConfig c) {
        return c != null && showAiPanel(ws, widgetPage, c.wAi, host.pcPaired(),
                nativePane("native-ai") != null, !c.ai.isEmpty());
    }

    private String pairingQrUrl() {
        return pairingQrPayload(SkillQr.url(act), OmarchyLink.lanIp(), MainActivity.LINK_PORT);
    }

    static boolean classicPanel(int activeWs, int widgetPage, boolean enabled) {
        return enabled && activeWs == 1 && widgetPage == 0;
    }

    @Override
    protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        removeCallbacks(raceTick);
        post(raceTick);
    }

    @Override
    protected void onDetachedFromWindow() {
        removeCallbacks(raceTick);
        super.onDetachedFromWindow();
    }

    @Override
    protected void onLayout(boolean changed, int l, int t, int r, int b) {
        super.onLayout(changed, l, t, r, b);
        if (barRadio.getText().length() != 0) layoutRadioBar();
    }

    private static String raceZoneLabel(java.util.TimeZone tz) {
        return Racing.zoneLabel(tz);
    }

    private static String shortName(Racing.Meeting m) {
        return m.name.endsWith(" GP") ? m.name.substring(0, m.name.length() - 3) : m.name;
    }

    /** 2.15 the followed series (racing.series), each one's meetings. */
    private java.util.LinkedHashMap<String, List<Racing.Meeting>> racingNow() {
        java.util.LinkedHashMap<String, List<Racing.Meeting>> all = new java.util.LinkedHashMap<>();
        for (String id : cfg.racingSeries) all.put(id, Racing.meetings(act, id));
        return all;
    }

    private void updateRacing() {
        long now = System.currentTimeMillis();
        java.util.LinkedHashMap<String, List<Racing.Meeting>> all = racingNow();
        nextRace = Racing.soonest(all, now);
        tickRaceBar();
        raceBody.removeAllViews();
        if (!cfg.wRacing) return;
        java.util.TimeZone tz = Racing.zone(cfg.racingTz);
        raceBox.setLegend("racing · " + raceZoneLabel(tz), px(14), px(18));
        // 2.15.1 the countdown to the next session of any followed series, at the top of the panel (it was only in the bar)
        raceNext = line("");
        raceNext.setTypeface(tfBold);
        raceNextClock = line("");
        raceNextClock.setTextSize(TypedValue.COMPLEX_UNIT_PX, 30 * s * big);
        raceNextClock.setTypeface(tfBold);
        ((LinearLayout.LayoutParams) raceNextClock.getLayoutParams()).topMargin = px(4);
        raceBody.addView(raceNext);
        raceBody.addView(raceNextClock);
        tickRaceNext();
        // two series: every weekend left; more: the next two of each, so all of them fit in the column
        int rows = all.size() <= 2 ? Integer.MAX_VALUE : all.size() <= 4 ? 2 : 1, top = nextRace != null ? 14 : 0;
        for (java.util.Map.Entry<String, List<Racing.Meeting>> e : all.entrySet()) {
            raceSeries(Racing.label(e.getKey()).toLowerCase(Locale.ROOT), Racing.upcoming(e.getValue(), now), now, tz, top, rows);
            top = 14;
        }
    }

    /** "f1  4 left", then one row per remaining weekend: name … race day and time; this weekend also its next session. */
    private void raceSeries(String label, List<Racing.Meeting> left, long now, java.util.TimeZone tz, int top, int rows) {
        SpannableStringBuilder h = new SpannableStringBuilder();
        span(h, label, t.accent);
        span(h, left.isEmpty() ? "" : "  " + left.size() + " left", t.fg);
        TextView head = line("");
        head.setText(h);
        head.setTypeface(tfBold);
        ((LinearLayout.LayoutParams) head.getLayoutParams()).topMargin = px(top);
        raceBody.addView(head);
        if (left.isEmpty()) {
            TextView v = line("season complete");
            v.setTextColor(t.fg);
            raceBody.addView(v);
            return;
        }
        for (int i = 0; i < left.size() && i < rows; i++) {
            Racing.Meeting m = left.get(i);
            int col = i == 0 ? t.fgBright : t.fg;
            Racing.Session rs = Racing.race(m);
            raceBody.addView(raceRow(shortName(m), rs.dateOnly ? Racing.day(rs.start, Locale.ENGLISH) : Racing.when(rs.start, tz, Locale.ENGLISH), col, col));
            if (i > 0) continue;
            Racing.Session s = Racing.current(m, now);
            if (s == null || s == Racing.race(m) && !s.live(now)) continue;
            boolean live = s.live(now);
            raceBody.addView(raceRow("  " + (live ? "● live " : "▸ ") + s.code.toLowerCase(Locale.ROOT),
                    live ? "until " + Racing.when(s.endOrDefault(), tz, Locale.ENGLISH).replaceAll(".* ", "")
                            : Racing.when(s.start, tz, Locale.ENGLISH),
                    live ? t.green : t.accent2, live ? t.green : t.fg));
        }
    }

    private View raceRow(String name, String when, int nameCol, int whenCol) {
        LinearLayout r = hbox();
        LinearLayout.LayoutParams l = new LinearLayout.LayoutParams(-1, -2);
        l.topMargin = px(6);
        r.setLayoutParams(l);
        TextView n = text(name, 19, false);
        n.setTextColor(nameCol);
        n.setSingleLine(true);
        n.setEllipsize(TextUtils.TruncateAt.END);
        r.addView(n, new LinearLayout.LayoutParams(0, -2, 1f));
        TextView w = text(when, 19, false);
        w.setTextColor(whenCol);
        w.setSingleLine(true);
        LinearLayout.LayoutParams wl = new LinearLayout.LayoutParams(-2, -2);
        wl.leftMargin = px(10);
        r.addView(w, wl);
        return r;
    }

    private TextView raceNext, raceNextClock;

    /** Panel: "next · f1 fp3 · São Paulo" and under it "02:14:09" (or "● live"), every second, from raceTick. */
    private void tickRaceNext() {
        if (cfg == null || !cfg.wRacing || raceNext == null || raceNext.getParent() != raceBody) return;
        long now = System.currentTimeMillis();
        Racing.Next n = nextRace;
        if (n != null && now >= n.session.endOrDefault()) n = nextRace = Racing.soonest(racingNow(), now);
        raceNext.setVisibility(n != null ? VISIBLE : GONE);
        raceNextClock.setVisibility(n != null ? VISIBLE : GONE);
        if (n == null) return;
        SpannableStringBuilder b = new SpannableStringBuilder();
        span(b, "next · ", t.fg);
        span(b, Racing.label(n.series).toLowerCase(Locale.ROOT) + " " + n.session.code.toLowerCase(Locale.ROOT), t.accent);
        span(b, " · " + shortName(n.meeting), t.fgBright);
        raceNext.setText(b);
        boolean live = n.session.live(now);
        raceNextClock.setText(live ? "● live" : Racing.clock(n.session.start - now));
        raceNextClock.setTextColor(live ? t.green : t.fgBright);
    }

    /** v2.20 Bar: "♫ Still Licensed — Michel Krapf" while Radiomarchy plays ("‖" paused); gone when it stops. */
    private void tickRadioBar() {
        RadioPlayer rp = RadioPlayer.peek();
        RadioCatalog.Track tr = rp != null ? rp.current() : null;
        if (tr == null) {
            if (cfg != null && cfg.pluginRadio) {   // v2.22 #162: the plugin keeps the pill, ready to play
                if (!"♪ Radio".equals(barRadio.getText().toString())) {
                    SpannableStringBuilder idle = new SpannableStringBuilder();
                    span(idle, "♪ Radio", t.readableText(t.magenta));
                    barRadio.setText(idle);
                }
                layoutRadioBar();
                return;
            }
            if (barRadio.getVisibility() != GONE) barRadio.setVisibility(GONE);
            if (barRadio.getText().length() != 0) barRadio.setText("");
            return;
        }
        SpannableStringBuilder b = new SpannableStringBuilder();
        span(b, rp.playing() ? "♫ " : "‖ ", t.readableText(t.magenta));
        span(b, tr.title, t.fgBright);
        String second = rp.stationId() != null ? rp.icyTitle() : tr.artist;   // a station: its ICY title
        if (!second.isEmpty()) span(b, " — " + second, t.fg);
        if (!b.toString().equals(barRadio.getText().toString())) barRadio.setText(b);
        layoutRadioBar();
    }

    /**
     * The now-playing label sits to the right of the centred clock and to the left of SpaceX,
     * weather and the icons. Its max width is the gap that is left; if that is below RADIO_BAR_MIN
     * the label is hidden rather than drawn over the date.
     */
    private void layoutRadioBar() {
        if (barRadio.getText().length() == 0) return;
        int clockW = clock.getWidth() != 0 ? clock.getWidth() : measureUnspecified(clock);
        if (bar.getWidth() == 0 || clockW == 0) {
            if (isAttachedToWindow()) post(this::layoutRadioBar);
            return;
        }
        ViewGroup right = (ViewGroup) barRadio.getParent();
        int rest = right.getPaddingLeft() + right.getPaddingRight();
        LinearLayout.LayoutParams rp = (LinearLayout.LayoutParams) barRadio.getLayoutParams();
        rest += rp.leftMargin + rp.rightMargin;
        for (int i = 0; i < right.getChildCount(); i++) {
            View c = right.getChildAt(i);
            if (c == barRadio || c.getVisibility() == GONE) continue;
            LinearLayout.LayoutParams lp = (LinearLayout.LayoutParams) c.getLayoutParams();
            int w = c.getWidth() != 0 ? c.getWidth() : measureUnspecified(c);
            rest += w + lp.leftMargin + lp.rightMargin;
        }
        int max = radioBarMaxWidth(bar.getWidth(), clockW, rest, px(RADIO_BAR_GAP), px(RADIO_BAR_MIN));
        if (max == 0) {
            if (barRadio.hasFocus()) {
                View next = barSpacex.getVisibility() == VISIBLE ? barSpacex : (!barIcons.isEmpty() ? barIcons.get(0) : null);
                if (next != null) next.requestFocus();
            }
            if (barRadio.getVisibility() != GONE) barRadio.setVisibility(GONE);
            return;
        }
        if (barRadio.getMaxWidth() != max) barRadio.setMaxWidth(max);
        if (barRadio.getVisibility() != VISIBLE) barRadio.setVisibility(VISIBLE);
    }

    private static int measureUnspecified(View v) {
        v.measure(View.MeasureSpec.makeMeasureSpec(0, View.MeasureSpec.UNSPECIFIED),
                View.MeasureSpec.makeMeasureSpec(0, View.MeasureSpec.UNSPECIFIED));
        return v.getMeasuredWidth();
    }

    /** Bar: "F1 fp3 · São Paulo  02:14:09", or "● live" while it runs. Every second, from raceTick. */
    private void tickRaceBar() {
        if (cfg == null || !cfg.barRacing) {
            barRace.setVisibility(GONE);
            return;
        }
        long now = System.currentTimeMillis();
        Racing.Next n = nextRace;
        if (n != null && now >= n.session.endOrDefault())
            n = nextRace = Racing.soonest(racingNow(), now);
        if (n == null) {
            barRace.setVisibility(GONE);
            return;
        }
        SpannableStringBuilder b = new SpannableStringBuilder();
        span(b, Racing.label(n.series) + " ", t.accent);
        span(b, n.session.code.toLowerCase(Locale.ROOT) + " · " + shortName(n.meeting) + "  ", t.fg);
        if (n.session.live(now)) span(b, "● live", t.green);
        else span(b, Racing.clock(n.session.start - now), t.fgBright);
        barRace.setText(b);
        barRace.setVisibility(VISIBLE);
    }

    private void updateWeather() {
        wxTemp.setTextColor(accent());
        wxLine1.setTextColor(t.fg);
        wxLine2.setTextColor(t.fg);
        for (int i = 0; i < wxForecastCells.length; i++) {
            wxForecastDays[i].setTextColor(t.fg);
            wxForecastIcons[i].setColorFilter(t.fgBright);
            wxForecastTemps[i].setTextColor(t.fgBright);
        }
        JSONObject w = Weather.cached(act);
        JSONObject cur = w != null ? w.optJSONObject("current") : null;
        barWx.setVisibility(cfg.barWeather && cur != null ? VISIBLE : GONE);
        if (cfg.barWeather && cur != null) {
            barWxIcon.setImageResource(Weather.icon(cur.optInt("weather_code")));
            barWxIcon.setColorFilter(t.fgBright);
            barWxTemp.setTextColor(t.fgBright);
            barWxTemp.setText(Weather.temp(cur.optDouble("temperature_2m"), cfg.tempF) + (cfg.tempF ? "°F" : "°"));
            barWx.setContentDescription(act.getString(Weather.describe(cur.optInt("weather_code"))));
        }
        if (cur == null) {
            wxTemp.setText("--°");
            wxLine1.setText(Weather.where(act, cfg) == null ? act.getString(R.string.v29_wx_locating) : act.getString(R.string.weather_loading));
            wxLine2.setText("");
            wxForecastRow.setVisibility(GONE);
            return;
        }
        wxTemp.setText(Weather.temp(cur.optDouble("temperature_2m"), cfg.tempF) + (cfg.tempF ? "°F" : "°"));
        String place = Weather.place(act, cfg);
        String cond = act.getString(Weather.describe(cur.optInt("weather_code"))).toLowerCase(Locale.getDefault());
        wxLine1.setText(place.isEmpty() ? cond : place + " · " + cond);
        JSONObject daily = w.optJSONObject("daily");
        JSONArray mn = daily != null ? daily.optJSONArray("temperature_2m_min") : null, mx = daily != null ? daily.optJSONArray("temperature_2m_max") : null;
        wxLine2.setText(mn != null && mx != null ? "min " + Weather.temp(mn.optDouble(0), cfg.tempF) + "° · max " + Weather.temp(mx.optDouble(0), cfg.tempF) + "°" : "");
        updateForecast(daily);
    }

    /** Show the five days after today beneath the current conditions and today's min/max. */
    private void updateForecast(JSONObject daily) {
        JSONArray dates = daily != null ? daily.optJSONArray("time") : null;
        JSONArray codes = daily != null ? daily.optJSONArray("weather_code") : null;
        JSONArray mins = daily != null ? daily.optJSONArray("temperature_2m_min") : null;
        JSONArray maxs = daily != null ? daily.optJSONArray("temperature_2m_max") : null;
        if (dates == null || codes == null || mins == null || maxs == null) {
            wxForecastRow.setVisibility(GONE);
            return;
        }
        int available = Math.min(Math.min(dates.length(), codes.length()), Math.min(mins.length(), maxs.length()));
        int count = Math.min(wxForecastCells.length, Math.max(0, available - 1));
        if (count == 0) {
            wxForecastRow.setVisibility(GONE);
            return;
        }
        for (int i = 0; i < wxForecastCells.length; i++) {
            if (i >= count) {
                wxForecastCells[i].setVisibility(GONE);
                continue;
            }
            int day = i + 1; // index 0 is today, already represented above
            int code = codes.optInt(day, 3);
            long min = Weather.temp(mins.optDouble(day), cfg.tempF);
            long max = Weather.temp(maxs.optDouble(day), cfg.tempF);
            String weekday = shortForecastDay(dates.optString(day, ""));
            wxForecastDays[i].setText(weekday);
            wxForecastIcons[i].setImageResource(Weather.icon(code));
            wxForecastTemps[i].setText(min + "°/" + max + "°");
            wxForecastCells[i].setContentDescription(weekday + ", " + act.getString(Weather.describe(code))
                    + ", min " + min + "° max " + max + "°");
            wxForecastCells[i].setVisibility(VISIBLE);
        }
        wxForecastRow.setVisibility(VISIBLE);
    }

    private String shortForecastDay(String isoDate) {
        if (isoDate == null || isoDate.length() < 10) return "";
        try {
            Locale locale = act.getResources().getConfiguration().getLocales().get(0);
            SimpleDateFormat parser = new SimpleDateFormat("yyyy-MM-dd", Locale.ROOT);
            parser.setTimeZone(TimeZone.getTimeZone("UTC"));
            Date date = parser.parse(isoDate.substring(0, 10));
            if (date == null) return "";
            SimpleDateFormat label = new SimpleDateFormat("EEE", locale);
            label.setTimeZone(TimeZone.getTimeZone("UTC"));
            return label.format(date).replace(".", "");
        } catch (Exception ignored) {
            return "";
        }
    }

    private TextView offline() {
        TextView v = line(act.getString(R.string.v29_pc_off));
        v.setTextColor(t.fg);
        return v;
    }

    /** "label  [bar]  NN%": bar 12 px (CPU/RAM) or 10 px (AI), fill colour given, track = selection. */
    private View barRow(String label, int labelCols, double frac, int fill, int barH, String right) {
        return barRow(label, labelCols, frac, fill, barH, right, false);
    }

    private View barRow(String label, int labelCols, double frac, int fill, int barH, String right, boolean wideRight) {
        LinearLayout r = hbox();
        LinearLayout.LayoutParams l = new LinearLayout.LayoutParams(-1, -2);
        l.topMargin = px(6);
        r.setLayoutParams(l);
        TextView a = text(label, 19, false);
        a.setTextColor(t.fg);
        a.setSingleLine(true);
        a.setEllipsize(TextUtils.TruncateAt.END);
        float cw = a.getPaint().measureText("M");
        r.addView(a, new LinearLayout.LayoutParams(Math.round(cw * labelCols), -2));
        BarView b = new BarView(act, t.selection, fill, frac);
        LinearLayout.LayoutParams bl = new LinearLayout.LayoutParams(0, px(barH), 1f);
        bl.leftMargin = px(8);
        bl.rightMargin = px(10);
        r.addView(b, bl);
        TextView pct = text(right, 19, false);
        pct.setTextColor(t.fg);
        pct.setGravity(Gravity.END);
        r.addView(pct, new LinearLayout.LayoutParams(Math.round(wideRight ? Math.max(cw * 4, pct.getPaint().measureText(right)) : cw * 4), -2));
        return r;
    }

    private void updatePc(LinearLayout pcBody, LinearLayout depBody, View depBox, boolean depOn) {
        pcBody.removeAllViews();
        depBody.removeAllViews();
        JSONObject st = OmarchyLink.connected() ? com.omarchytv.home.link.LinkServer.stats() : null;
        if (pcBody == this.pcBody) pcBox.setOnClickListener(host.pcPaired() ? null : v -> host.pairPc());
        if (!host.pcPaired()) {
            LinearLayout row = hbox();
            row.setGravity(Gravity.CENTER_VERTICAL);
            QrView qr = new QrView(act, pairingQrUrl());
            LinearLayout.LayoutParams ql = new LinearLayout.LayoutParams(px(84), px(84));
            ql.rightMargin = px(14);
            row.addView(qr, ql);
            LinearLayout col = vbox();
            TextView title = text(act.getString(R.string.v210_pc_link), 18, true);
            title.setTextColor(t.fgBright);
            title.setSingleLine(false);
            col.addView(title);
            TextView hint = text(act.getString(R.string.pc_pair_home_hint), 16, false);
            hint.setTextColor(t.fg);
            hint.setSingleLine(false);
            LinearLayout.LayoutParams hl = new LinearLayout.LayoutParams(-1, -2);
            hl.topMargin = px(4);
            col.addView(hint, hl);
            row.addView(col, new LinearLayout.LayoutParams(0, -2, 1f));
            pcBody.addView(row, new LinearLayout.LayoutParams(-1, -2));
        } else if (!OmarchyLink.connected()) {
            pcBody.addView(offline());
        } else if (st == null) {
            pcBody.addView(line("…"));
        } else {
            if (st.has("cpu")) pcBody.addView(barRow("cpu", 4, st.optInt("cpu") / 100.0, t.green, 12, st.optInt("cpu") + "%"));
            if (st.has("ram")) pcBody.addView(barRow("ram", 4, st.optInt("ram") / 100.0, t.yellow, 12, st.optInt("ram") + "%"));
            JSONObject np = st.optJSONObject("nowPlaying");
            if (np != null) {
                LinearLayout r = hbox();
                LinearLayout.LayoutParams l = new LinearLayout.LayoutParams(-1, -2);
                l.topMargin = px(8);
                ImageView ic = new ImageView(act);
                ic.setImageResource(R.drawable.ln_music);
                ic.setColorFilter(t.magenta);
                r.addView(ic, new LinearLayout.LayoutParams(px(19), px(19)));
                String a = np.optString("artist", "");
                TextView tx = text((a.isEmpty() ? "" : a + " — ") + np.optString("title"), 19, false);
                tx.setTextColor(t.fg);
                tx.setSingleLine(true);
                tx.setEllipsize(TextUtils.TruncateAt.END);
                LinearLayout.LayoutParams txl = new LinearLayout.LayoutParams(0, -2, 1f);
                txl.leftMargin = px(8);
                r.addView(tx, txl);
                pcBody.addView(r, l);
            }
        }
        JSONArray d = st != null ? st.optJSONArray("deploys") : null;
        depBox.setVisibility(depOn && d != null && d.length() > 0 ? VISIBLE : GONE);
        for (int i = 0; d != null && i < d.length(); i++) {
            JSONObject x = d.optJSONObject(i);
            String stt = x.optString("status");
            int col = "green".equals(stt) || "ok".equals(stt) ? t.green : "yellow".equals(stt) || "building".equals(stt) ? t.yellow : t.red;
            LinearLayout r = hbox();
            TextView n = text(x.optString("name"), 19, false);
            n.setTextColor(t.fg);
            n.setSingleLine(true);
            n.setEllipsize(TextUtils.TruncateAt.END);
            r.addView(n, new LinearLayout.LayoutParams(0, -2, 1f));
            TextView v = text(stt, 19, false);
            v.setTextColor(col);
            v.setSingleLine(true);
            LinearLayout.LayoutParams vl = new LinearLayout.LayoutParams(-2, -2);
            vl.leftMargin = px(12);
            r.addView(v, vl);
            LinearLayout.LayoutParams l = new LinearLayout.LayoutParams(-1, -2);
            l.topMargin = px(i == 0 ? 0 : 6);
            depBody.addView(r, l);
        }
    }

    private void updateAi(LinearLayout aiBody) {
        int width = aiBody.getWidth();   // before removeAllViews: the room the rows had last time (0 the first time)
        aiBody.removeAllViews();
        BoxView box = aiBody == this.aiBody ? aiBoxRef : aiBody.getParent() instanceof BoxView ? (BoxView) aiBody.getParent() : null;
        if (box != null) box.setLegend(AI_LEGEND + "pc", px(14), px(18));
        JSONObject pane = nativePane("native-ai");
        aiBody.setAlpha(nativeAlpha(pane));
        if (pane != null) {
            JSONArray lines = pane.optJSONArray("lines");
            for (int i = 0; lines != null && i < lines.length(); i++) {
                JSONObject entry = lines.optJSONObject(i);
                if (entry == null) continue;
                String label = entry.optString("label"), value = entry.optString("value");
                String[] parts = value.split("\\|", 2);
                double percent = nativePercent(value);
                if (percent >= 0) {
                    double f = percent / 100;
                    int col = f < 0.1 ? t.red : f <= 0.3 ? t.yellow : t.green;
                    String reset = parts.length > 1 ? parts[1].trim() : "";
                    aiBody.addView(barRow(label, 16, f, col, 10, Math.round(percent) + "%"
                            + (reset.isEmpty() ? "" : " · " + reset), true));
                } else aiBody.addView(line(label + "  " + value));
            }
            if (!pairedAiBehindEmptyPane(aiBody.getChildCount(), OmarchyLink.connected(), !cfg.ai.isEmpty())) {
                if (aiBody.getChildCount() == 0) aiBody.addView(line(act.getString(R.string.native_unavailable)));
                return;
            }
            aiBody.setAlpha(1f);   // the paired credits below are live, not the stale pane's
        }
        if (!OmarchyLink.connected() && cfg.aiAt > 0 || cfg.ai.isEmpty() && !OmarchyLink.connected()) {
            aiBody.addView(offline());
            return;
        }
        if (cfg.ai.isEmpty()) {
            aiBody.addView(line(act.getString(R.string.ai_empty)));
            return;
        }
        // Words they all start with ("Claude" in "Claude session" / "Claude week") go to
        // the legend, so each row keeps what tells it apart; the label column takes the room the widget has.
        List<LauncherConfig.AiEntry> rows = cfg.ai;
        List<String> names = new ArrayList<>();
        for (LauncherConfig.AiEntry a : rows) names.add(a.name);
        String prefix = AiLabels.commonPrefix(names);
        if (box != null && !prefix.isEmpty()) box.setLegend(AI_LEGEND + prefix.toLowerCase(Locale.getDefault()), px(14), px(18));
        List<String> labels = new ArrayList<>();
        for (String n : names) labels.add(AiLabels.strip(n, prefix));
        float cw = text("M", 19, false).getPaint().measureText("M");
        int nameW = AiLabels.labelCols(labels, width > 0 ? (int) (width / cw) : 0);
        for (int i = 0; i < rows.size(); i++) {
            LauncherConfig.AiEntry a = rows.get(i);
            double f = a.fraction();
            if (f >= 0) {
                int col = f > 0.9 ? t.red : f >= 0.7 ? t.yellow : t.green;
                aiBody.addView(barRow(labels.get(i), nameW, f, col, 10, Math.round(f * 100) + "%"));
            } else {
                TextView v = line(labels.get(i) + "  " + (a.usedUnknown() ? "?" : MainActivity.amountText(a.used, a.unit)));
                v.setTextColor(t.fg);
                aiBody.addView(v);
            }
        }
    }

    private static final String AI_LEGEND = "ai credits · ";

    // ---- bar tooltip (network name only in the menu shown while the icon is focused) ----

    private void showTip(View anchor, int k) {
        if (anchor == null) {
            tip.setVisibility(GONE);
            return;
        }
        String[] labels = {"cinemarchy", "radiomarchy", "arcade", host.wifiName(), "bluetooth", act.getString(R.string.v29_volume), act.getString(R.string.inputs),
                act.getString(R.string.v29_screen_pc)};
        if (k == 1 && RadioPlayer.peek() != null && RadioPlayer.peek().current() != null) labels[1] += " · " + RadioPlayer.peek().current().line();
        if (k == 5) {
            android.media.AudioManager am = act.getSystemService(android.media.AudioManager.class);
            if (am != null) labels[5] += " " + Math.round(100f * am.getStreamVolume(3) / Math.max(1, am.getStreamMaxVolume(3))) + "%";
        }
        tip.setText(labels[k]);
        tip.setVisibility(VISIBLE);
        tip.measure(MeasureSpec.UNSPECIFIED, MeasureSpec.UNSPECIFIED);
        int[] loc = new int[2], me = new int[2];
        anchor.getLocationInWindow(loc);
        getLocationInWindow(me);
        LayoutParams l = (LayoutParams) tip.getLayoutParams();
        l.topMargin = px(56);
        l.leftMargin = Math.max(px(32), Math.min(getWidth() - px(32) - tip.getMeasuredWidth(), loc[0] - me[0] + anchor.getWidth() / 2 - tip.getMeasuredWidth() / 2));
        tip.setLayoutParams(l);
    }

    // ---- workspaces (v2.10: 1 home · 2 tv · 3 app · 4 pc · 5 sistema, all inside this view) ----

    int workspace() {
        return activeWs;
    }

    /** The bar number of the active workspace ("workspaces": {"order"} decides its position). */
    private TextView activeWsButton() {
        int pos = cfg != null ? cfg.positionOf(activeWs) : activeWs;
        return ws[Math.max(1, pos) - 1];
    }

    /** Page transition duration (170 ms), or 0 when light mode or low-RAM disables transitions. */
    static int transitionMs(boolean lightMode, boolean lowRam) {
        return (lightMode || lowRam) ? 0 : 170;
    }

    private boolean isLowRamDevice() {
        try {
            android.app.ActivityManager am = act.getSystemService(android.app.ActivityManager.class);
            if (am == null) return false;
            android.app.ActivityManager.MemoryInfo mi = new android.app.ActivityManager.MemoryInfo();
            am.getMemoryInfo(mi);
            return LightMode.smallTv(am.isLowRamDevice(), mi.totalMem);
        } catch (Throwable ignored) {
            return false;
        }
    }

    void setWorkspace(int n) {
        if (n < 1 || n > 5) return;
        int prev = activeWs;
        View f = act.getCurrentFocus();
        if (f != null && zone(f) >= 1) wsFocus.put(prev, f);
        if (movingApp >= 0) host.finishMove(false);
        activeWs = n;
        boolean home = n == 1;
        boolean classic = home && widgetPage == 0;   // v2.22: a widget page hides the classic panels
        wgrid.setVisibility(home && widgetPage > 0 ? VISIBLE : GONE);
        wnav.setVisibility(home && hasWidgetPages() ? VISIBLE : GONE);
        if (home && hasWidgetPages()) {
            wnav.set(widgetPages(), widgetPage, t);
            post(this::fitGrid);
        }
        term.setVisibility(classicPanel(n, widgetPage, cfg == null || cfg.wTerm) ? VISIBLE : GONE);
        aiBoxRef.setVisibility(showAiNow(n, cfg) ? VISIBLE : GONE);
        rightScroll.setVisibility(classic ? VISIBLE : GONE);
        appWin.setVisibility(home && (cfg == null || cfg.wApps) ? VISIBLE : GONE);
        grokbotBox.setVisibility(home && cfg != null && cfg.wGrokbot && CompanionPlacement.homeTile(cfg.pluginGrokbot, cfg.companionOverlay) ? VISIBLE : GONE);
        tvWin.setVisibility(n == 2 ? VISIBLE : GONE);
        appsWin.setVisibility(n == 3 ? VISIBLE : GONE);
        pcWin.setVisibility(n == 4 ? VISIBLE : GONE);
        sysWin.setVisibility(n == 5 ? VISIBLE : GONE);
        if (cfg != null) bind(cfg, apps);
        // Horizontal slide, 170 ms (150-200 ms); automatically off in light mode or on low-RAM TVs.
        int dur = transitionMs(LightMode.active(act), isLowRamDevice());
        if (prev != n && dur > 0) {
            boolean right = cfg != null ? cfg.positionOf(n) > cfg.positionOf(prev) : n > prev;
            float dx = (right ? 1 : -1) * px(80);
            android.view.animation.DecelerateInterpolator interp = new android.view.animation.DecelerateInterpolator();
            for (View v : new View[]{term, rightScroll, appWin, tvWin, appsWin, pcWin, sysWin, wgrid}) {
                if (v.getVisibility() != VISIBLE) continue;
                v.setTranslationX(dx);
                v.setAlpha(0.35f);
                v.animate().translationX(0).alpha(1f).setDuration(dur).setInterpolator(interp).start();
            }
        }
        if (home) stopLogo();
        post(this::restoreFocus);
    }

    /** Focus the view this workspace had, else its default (TV tile on home, first tile / row elsewhere). */
    void restoreFocus() {
        View v = wsFocus.get(activeWs);
        if (v != null && v.isAttachedToWindow() && v.isShown() && v.requestFocus()) return;
        focusDefault();
    }

    void focusDefault() {
        switch (activeWs) {
            case 1:
                focusApp(0);
                break;
            case 3:
                focusGrid(0);
                break;
            default: {
                ViewGroup g = activeWs == 2 ? tvBody : activeWs == 4 ? pcPaneBody : sysBody;
                if (!focusFirst(g)) activeWsButton().requestFocus();
            }
        }
    }

    private static boolean focusFirst(ViewGroup g) {
        for (int i = 0; i < g.getChildCount(); i++) {
            View v = g.getChildAt(i);
            if (v.getVisibility() != VISIBLE) continue;
            if (v.isFocusable() && v.requestFocus()) return true;
            if (v instanceof ViewGroup && focusFirst((ViewGroup) v)) return true;
        }
        return false;
    }

    /** Called by MainActivity on resume: home always comes back on the TV tile (spec: default focus). */
    void onHomeShown() {
        wsFocus.remove(1);
        lastApp = 0;
        if (activeWs == 1) {
            focusApp(0);
            startLogo();
        } else restoreFocus();
    }

    /** Blinking prompt cursor on the home (driven by MainActivity's blink tick while resumed). */
    void blink(boolean on) {
        if (cursorSpan == null || promptText == null || activeWs != 1 || t == null) return;
        int st = promptText.getSpanStart(cursorSpan), en = promptText.getSpanEnd(cursorSpan);
        if (st < 0) return;
        promptText.removeSpan(cursorSpan);
        cursorSpan = new ForegroundColorSpan(on ? t.fg : Color.TRANSPARENT);
        promptText.setSpan(cursorSpan, st, en, android.text.Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        termPrompt.setText(promptText, TextView.BufferType.SPANNABLE);
        if (grokbotBox.getVisibility() == VISIBLE) {
            grokbotEyes.setText(on ? "[ ◉ ◉ ]" : "[ ▬ ▬ ]");
            grokbotEyes.setTextColor(on ? t.accent : t.accent2);
            grokbotMark.blink(on || SystemClock.uptimeMillis() % 4000 > 600);
        }
    }

    private void buildWorkspace() {
        if (t == null) return;
        if (activeWs == 2) buildTv();
        else if (activeWs == 4) buildPc();
        else if (activeWs == 5) buildSys();
    }

    // ---- 2 · tv: TV + connected HDMI inputs as large 16:9 tiles (no channels, no guide) ----

    private void buildTv() {
        View had = act.getCurrentFocus();
        int hadIdx = -1;
        tvBody.removeAllViews();
        List<Source> src = host.sources();
        int cols = 4, gap = px(24);
        int inner = Math.round(1920 * s) - px(64) - px(56);
        int w = (inner - gap * (cols - 1)) / cols;
        LinearLayout r = null;
        for (int i = 0; i < src.size(); i++) {
            if (i % cols == 0) {
                r = hbox();
                r.setClipChildren(false);
                LinearLayout.LayoutParams rl = new LinearLayout.LayoutParams(-1, -2);
                rl.topMargin = i == 0 ? px(12) : gap;
                tvBody.addView(r, rl);
            }
            Source x = src.get(i);
            FrameLayout f = bigTile(x.icon, x.label, x.sub);
            LinearLayout.LayoutParams l = new LinearLayout.LayoutParams(w, w * 9 / 16);
            l.rightMargin = (i % cols) == cols - 1 ? 0 : gap;
            r.addView(f, l);
            f.setOnClickListener(v -> x.open.run());
        }
        if (src.isEmpty()) {
            TextView v = line(act.getString(R.string.no_inputs));
            v.setTextColor(t.fg);
            tvBody.addView(v);
        }
    }

    private FrameLayout bigTile(int icon, String label, String sub) {
        FrameLayout f = new FrameLayout(act);
        f.setFocusable(true);
        f.setClickable(true);
        LinearLayout col = vbox();
        col.setGravity(Gravity.CENTER);
        ImageView iv = new ImageView(act);
        iv.setImageResource(icon);
        iv.setColorFilter(t.accent);
        col.addView(iv, new LinearLayout.LayoutParams(px(72), px(72)));
        TextView tv = text(label, 30, true);
        tv.setTextColor(t.fgBright);
        tv.setGravity(Gravity.CENTER);
        tv.setSingleLine(true);
        tv.setEllipsize(TextUtils.TruncateAt.END);
        LinearLayout.LayoutParams tl = new LinearLayout.LayoutParams(-2, -2);
        tl.topMargin = px(12);
        col.addView(tv, tl);
        if (sub != null && !sub.isEmpty()) {
            TextView sv = text(sub, 20, false);
            sv.setTextColor(t.fg);
            sv.setSingleLine(true);
            sv.setEllipsize(TextUtils.TruncateAt.END);
            col.addView(sv, new LinearLayout.LayoutParams(-2, -2));
        }
        f.addView(col, new LayoutParams(-1, -1));
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(t.bgLight);
        f.setBackground(bg);
        f.setForeground(new FocusRing());
        styleTile(f, false, false);
        f.setOnFocusChangeListener((v, has) -> {
            styleTile((FrameLayout) v, has, true);
            if (has) FractalLayer.yieldForUi();
        });
        return f;
    }

    // ---- 4 · pc: pairing prompt, or the omarchy · pc / ai credits / deploys widgets in large ----

    private void buildPc() {
        boolean keep = pcWin.hasFocus();
        pcPaneBody.removeAllViews();
        if (!host.pcPaired()) {
            LinearLayout hero = hbox();
            hero.setGravity(Gravity.CENTER_VERTICAL);
            LinearLayout.LayoutParams herol = new LinearLayout.LayoutParams(-1, -2);
            herol.topMargin = px(20);
            QrView qr = new QrView(act, pairingQrUrl());
            LinearLayout.LayoutParams ql = new LinearLayout.LayoutParams(px(148), px(148));
            ql.rightMargin = px(28);
            hero.addView(qr, ql);
            LinearLayout textCol = vbox();
            TextView m = text(act.getString(R.string.v210_pc_link), 34, true);
            m.setTextColor(t.fgBright);
            textCol.addView(m);
            TextView h = line(act.getString(R.string.v210_pc_link_hint));
            h.setTextColor(t.fg);
            h.setSingleLine(false);
            LinearLayout.LayoutParams hl = new LinearLayout.LayoutParams(-1, -2);
            hl.topMargin = px(8);
            textCol.addView(h, hl);
            hero.addView(textCol, new LinearLayout.LayoutParams(0, -2, 1f));
            pcPaneBody.addView(hero, herol);
            LinearLayout actions = hbox();
            LinearLayout.LayoutParams al = new LinearLayout.LayoutParams(-2, -2);
            al.topMargin = px(28);
            al.bottomMargin = px(16);
            TextView b = button(act.getString(R.string.v210_pc_pair), () -> host.pairPc());
            TextView bGrok = button(act.getString(R.string.grok_bot_hub), () -> host.sys("grok-bot"));
            TextView bCine = button("Cinemarchy", () -> host.sys("cinemarchy"));
            LinearLayout.LayoutParams gl = new LinearLayout.LayoutParams(-2, -2);
            gl.leftMargin = px(18);
            LinearLayout.LayoutParams cl = new LinearLayout.LayoutParams(-2, -2);
            cl.leftMargin = px(18);
            actions.addView(b);
            actions.addView(bGrok, gl);
            actions.addView(bCine, cl);
            pcPaneBody.addView(actions, al);
            if (keep) b.requestFocus();
            return;
        }
        big = 1.35f;
        LinearLayout r = hbox();
        r.setGravity(Gravity.TOP);
        r.setBaselineAligned(false);
        pcPaneBody.addView(r, new LinearLayout.LayoutParams(-1, -2));
        BoxView pc = widget(r, "omarchy · pc", 0), ai = widget(r, "ai credits · pc", 24), dep = widget(r, "deploys · pc", 24);
        int winBg = Theme.withAlpha(t.bg, Math.min(0.98f, opacity(cfg) + noBlur()));
        for (BoxView b : new BoxView[]{pc, ai, dep}) b.setColors(winBg, t.muted, t.accent, t.readableText(t.cyan));
        LinearLayout pb = vbox(), ab = vbox(), db = vbox();
        pc.addView(pb, new LinearLayout.LayoutParams(-1, -2));
        ai.addView(ab, new LinearLayout.LayoutParams(-1, -2));
        dep.addView(db, new LinearLayout.LayoutParams(-1, -2));
        updatePc(pb, db, dep, true);
        if (dep.getVisibility() != VISIBLE) {
            dep.setVisibility(VISIBLE);
            TextView v = line("—");
            v.setTextColor(t.fg);
            db.addView(v);
        }
        updateAi(ab);
        ai.setOnClickListener(host::aiMenu);
        big = 1f;
        LinearLayout actions = hbox();
        LinearLayout.LayoutParams al = new LinearLayout.LayoutParams(-2, -2);
        al.topMargin = px(20);
        TextView bGrok = button(act.getString(R.string.grok_bot_hub), () -> host.sys("grok-bot"));
        TextView bCine = button("Cinemarchy", () -> host.sys("cinemarchy"));
        TextView bAsk = button(act.getString(R.string.ask_entry), () -> host.sys("ask"));
        TextView bAgents = button("> agents", () -> host.sys("agents"));
        LinearLayout.LayoutParams sl0 = new LinearLayout.LayoutParams(-2, -2);
        sl0.leftMargin = px(16);
        LinearLayout.LayoutParams sl1 = new LinearLayout.LayoutParams(-2, -2);
        sl1.leftMargin = px(16);
        LinearLayout.LayoutParams sl2 = new LinearLayout.LayoutParams(-2, -2);
        sl2.leftMargin = px(16);
        actions.addView(bGrok);
        actions.addView(bCine, sl0);
        actions.addView(bAsk, sl1);
        actions.addView(bAgents, sl2);
        pcPaneBody.addView(actions, al);
        if (keep) pc.requestFocus();
    }

    private TextView button(String label, Runnable r) {
        TextView b = text("[ " + label + " ]", 26, true);
        b.setFocusable(true);
        b.setClickable(true);
        b.setPadding(px(18), px(10), px(18), px(10));
        b.setTextColor(t.fgBright);
        b.setBackground(new Underline());
        b.setOnClickListener(v -> r.run());
        return b;
    }

    // ---- 5 · sistema: Android settings, themes, transparency, screensaver, info and the v2.10 options ----

    private void buildSys() {
        int had = -1;
        View f = act.getCurrentFocus();
        if (f != null && f.getParent() == sysBody) had = sysBody.indexOfChild(f);
        sysBody.removeAllViews();
        String idle = cfg.screensaverIdleSec <= 0 ? act.getString(R.string.ss_never)
                : cfg.screensaverIdleSec % 60 == 0 ? (cfg.screensaverIdleSec / 60) + " min"
                : String.format(Locale.getDefault(), "%.1f min", cfg.screensaverIdleSec / 60f);
        String on = act.getString(R.string.on), off = act.getString(R.string.off);
        sysRow(R.string.v210_sys_android, null, "android");
        sysRow(R.string.v210_sys_themes, t.name, "themes");
        sysRow(R.string.v210_sys_transparency, cfg.transparency + "%", "layout");
        sysRow(R.string.v210_sys_widgets, null, "widgets");
        sysRow(R.string.v210_arrange, null, "arrange");
        sysRow(R.string.menu_screensaver, null, "screensaver");
        sysRow(R.string.v210_ss_after, idle, "idle");
        sysRow(R.string.v210_logo_anim, cfg.logoAnim ? on : off, "logoAnim");
        sysRow(R.string.v210_text_tiles, cfg.textTiles ? on : off, "textTiles");
        sysRow(R.string.cinemarchy_hub, null, "cinemarchy");
        sysRow(R.string.grok_bot_hub, null, "grok-bot");
        sysRow(R.string.set_hidden, String.valueOf(cfg.hidden.size()), "hidden");
        sysRow(R.string.v210_sys_all, null, "menu");
        sysRow(R.string.menu_about, null, "about");
        if (had >= 0 && had < sysBody.getChildCount()) sysBody.getChildAt(had).requestFocus();
    }

    private void sysRow(int label, String value, String id) {
        FrameLayout r = new FrameLayout(act);
        r.setFocusable(true);
        r.setClickable(true);
        r.setPadding(px(16), px(10), px(16), px(10));
        TextView a = text(act.getString(label), 24, false);
        a.setTextColor(t.fgBright);
        r.addView(a, new LayoutParams(-2, -2, Gravity.START | Gravity.CENTER_VERTICAL));
        TextView b = text(value != null ? value : "›", 24, false);
        b.setTextColor(t.accent);
        r.addView(b, new LayoutParams(-2, -2, Gravity.END | Gravity.CENTER_VERTICAL));
        r.setBackground(new Underline());
        r.setOnClickListener(v -> host.sys(id));
        LinearLayout.LayoutParams l = new LinearLayout.LayoutParams(px(900), -2);
        l.topMargin = px(4);
        sysBody.addView(r, l);
    }

    // ---- v2.10 "Disponi riquadri": move home panels on a 12x8 grid (fractions of the screen: same at 1080p and 4K) ----
    static final int GRID_X = 12, GRID_Y = 8;
    static final String[] PANEL_IDS = {"term", "weather", "pc", "ai", "deploys", "racing"};
    private View editPanel;
    private String editId;
    private int editCx, editCy, editOldCx, editOldCy;

    View panelView(String id) {
        switch (id) {
            case "term": return term;
            case "weather": return wxBox;
            case "pc": return pcBox;
            case "ai": return aiBoxRef;
            case "deploys": return depBox;
            case "racing": return raceBox;
            default: return null;
        }
    }

    private float cellW() { return getWidth() / (float) GRID_X; }
    private float cellH() { return getHeight() / (float) GRID_Y; }

    void applyPanelPos(LauncherConfig c) {
        for (String id : PANEL_IDS) {
            View v = panelView(id);
            int[] p = c.panelPos.get(id);
            setPanelTranslation(v, p != null ? p[0] * cellW() : 0, p != null ? p[1] * cellH() : 0);
        }
        int[] savedAi = c.panelPos.get("ai");
        if (savedAi != null && aiBoxRef.isShown() && getWidth() > 0 && !fits(aiBoxRef, savedAi[0], savedAi[1]))
            setPanelTranslation(aiBoxRef, 0, 0);
        int[] saved = c.panelPos.get("pc");
        if (saved != null && pcBox.isShown() && getWidth() > 0 && !fits(pcBox, saved[0], saved[1])) {
            int bx = saved[0], by = saved[1], distance = Integer.MAX_VALUE;
            for (int y = -GRID_Y; y <= GRID_Y; y++) for (int x = -GRID_X; x <= GRID_X; x++) {
                int d = Math.abs(x - saved[0]) + Math.abs(y - saved[1]);
                if (d < distance && fits(pcBox, x, y)) { bx = x; by = y; distance = d; }
            }
            setPanelTranslation(pcBox, distance != Integer.MAX_VALUE ? bx * cellW() : 0,
                    distance != Integer.MAX_VALUE ? by * cellH() : 0);
        }
        positionLeftWidgets();
    }

    private void setPanelTranslation(View v, float x, float y) {
        v.setTranslationX(x);
        v.setTranslationY(y);
        if (v == pcBox) { macBox.setTranslationX(x); macBox.setTranslationY(y); }
    }

    /** View rect in this layout's coordinates, with an offset of (cx, cy) cells instead of its translation. */
    private android.graphics.RectF rectAt(View v, float tx, float ty) {
        float x = v.getLeft() + tx, y = v.getTop() + ty;
        for (android.view.ViewParent p = v.getParent(); p instanceof View && p != this; p = p.getParent()) {
            View pv = (View) p;
            x += pv.getLeft() + pv.getTranslationX() - pv.getScrollX();
            y += pv.getTop() + pv.getTranslationY() - pv.getScrollY();
        }
        android.graphics.RectF rect = new android.graphics.RectF(x, y, x + v.getWidth(), y + v.getHeight());
        if (v == pcBox && macBox.isShown()) rect.union(rectAt(macBox, tx, ty));
        return rect;
    }

    /** True if the panel at (cx, cy) stays on screen, below the bar, above the app row and off every other panel. */
    private boolean fits(View v, int cx, int cy) {
        android.graphics.RectF r = rectAt(v, cx * cellW(), cy * cellH());
        if (v == aiBoxRef) r.bottom = Math.max(r.bottom, r.top + aiBoxRef.getPaddingTop()
                + aiContentHeight() + aiBoxRef.getPaddingBottom());
        if (r.left < 0 || r.right > getWidth() || r.top < barHeight() || r.bottom > getHeight()) return false;
        if (appWin.getVisibility() == VISIBLE && android.graphics.RectF.intersects(r, rectAt(appWin, appWin.getTranslationX(), appWin.getTranslationY()))) return false;
        if (remoteRow.isShown() && android.graphics.RectF.intersects(r, rectAt(remoteRow, 0, 0))) return false;
        for (String id : PANEL_IDS) {
            View o = panelView(id);
            if (o == v || o.getVisibility() != VISIBLE) continue;
            if (android.graphics.RectF.intersects(r, rectAt(o, o.getTranslationX(), o.getTranslationY()))) return false;
        }
        return true;
    }

    boolean editPanel(String id) {
        View v = panelView(id);
        if (v == null || v.getVisibility() != VISIBLE || activeWs != 1) return false;
        editPanel = v;
        editId = id;
        editCx = editOldCx = Math.round(v.getTranslationX() / cellW());
        editCy = editOldCy = Math.round(v.getTranslationY() / cellH());
        v.setAlpha(0.8f);
        if (v == pcBox) macBox.setAlpha(0.8f);
        v.setFocusable(true);
        v.requestFocus();
        return true;
    }

    private boolean panelKey(KeyEvent e) {
        int k = e.getKeyCode();
        if (e.getAction() != KeyEvent.ACTION_DOWN) return true;
        int dx = 0, dy = 0;
        switch (k) {
            case KeyEvent.KEYCODE_DPAD_LEFT: dx = -1; break;
            case KeyEvent.KEYCODE_DPAD_RIGHT: dx = 1; break;
            case KeyEvent.KEYCODE_DPAD_UP: dy = -1; break;
            case KeyEvent.KEYCODE_DPAD_DOWN: dy = 1; break;
            case KeyEvent.KEYCODE_DPAD_CENTER:
            case KeyEvent.KEYCODE_ENTER:
                endPanelEdit(true);
                return true;
            case KeyEvent.KEYCODE_BACK:
                endPanelEdit(false);
                return true;
            default:
                return true;
        }
        // Collision prevention: skip over cells that would overlap, stop at the edge.
        for (int step = 1; step <= Math.max(GRID_X, GRID_Y); step++) {
            int nx = editCx + dx * step, ny = editCy + dy * step;
            android.graphics.RectF r = rectAt(editPanel, nx * cellW(), ny * cellH());
            if (r.left < 0 || r.right > getWidth() || r.top < barHeight() || r.bottom > getHeight()) break;
            if (fits(editPanel, nx, ny)) {
                editCx = nx;
                editCy = ny;
                editPanel.animate().translationX(nx * cellW()).translationY(ny * cellH()).setDuration(80).start();
                if (editPanel == term) editPanel.animate().withEndAction(this::positionLeftWidgets);
                if (editPanel == pcBox) macBox.animate().translationX(nx * cellW()).translationY(ny * cellH()).setDuration(80).start();
                break;
            }
        }
        android.util.Log.i("OmarchyTV", "panel " + editId + " -> " + editCx + "," + editCy);
        return true;
    }

    private void endPanelEdit(boolean save) {
        View v = editPanel;
        editPanel = null;
        v.setAlpha(1f);
        if (v == pcBox) macBox.setAlpha(1f);
        if (save) {
            host.savePanelPos(editId, editCx, editCy);
        } else {
            v.animate().cancel();
            if (v == pcBox) macBox.animate().cancel();
            setPanelTranslation(v, editOldCx * cellW(), editOldCy * cellH());
        }
        focusApp(lastApp);
        positionLeftWidgets();
    }

    int barHeight() {
        return px(52);
    }

    // ---- animated OMARCHY TV logo (v2.10): 1-2 s "decrypt" or "print" when the home opens, then still ----

    private static final String GLYPHS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789@#$%&*<>[]{}/\\|=+";
    private long logoStart;
    private boolean logoPrint;
    private final java.util.Random rnd = new java.util.Random();
    private float[] logoAt;

    private final Runnable logoTick = new Runnable() {
        @Override
        public void run() {
            float p = Math.min(1f, (SystemClock.uptimeMillis() - logoStart) / 1500f);
            if (p >= 1f || !isShown() || activeWs != 1) {
                termLogo.setText(logoFinal);
                return;
            }
            termLogo.setText(logoPrint ? printFrame(p) : decryptFrame(p));
            anim.postDelayed(this, 40);
        }
    };

    void startLogo() {
        anim.removeCallbacks(logoTick);
        logoFinal = logoText();
        if (cfg == null || !cfg.logoAnim || activeWs != 1) {
            termLogo.setText(logoFinal);
            return;
        }
        logoPrint = rnd.nextBoolean();
        logoAt = new float[logoFinal.length()];
        for (int i = 0; i < logoAt.length; i++) logoAt[i] = 0.15f + rnd.nextFloat() * 0.8f;
        logoStart = SystemClock.uptimeMillis();
        android.util.Log.i("OmarchyTV", "logo: effetto " + (logoPrint ? "print" : "decrypt"));
        anim.post(logoTick);
    }

    /** No timers while the home is not visible. */
    void stopLogo() {
        anim.removeCallbacks(logoTick);
        if (!logoFinal.isEmpty()) termLogo.setText(logoFinal);
    }

    private String decryptFrame(float p) {
        char[] out = logoFinal.toCharArray();
        for (int i = 0; i < out.length; i++) {
            char c = out[i];
            if (c == '\n' || c == ' ') continue;
            if (p < logoAt[i]) out[i] = GLYPHS.charAt(rnd.nextInt(GLYPHS.length()));
        }
        return new String(out);
    }

    private String printFrame(float p) {
        String[] lines = logoFinal.split("\n", -1);
        float pos = p * lines.length;
        int full = (int) pos;
        StringBuilder b = new StringBuilder();
        for (int i = 0; i < lines.length; i++) {
            if (i > 0) b.append('\n');
            if (i < full) b.append(lines[i]);
            else if (i == full) {
                int n = Math.round((pos - full) * lines[i].length());
                b.append(lines[i], 0, Math.min(n, lines[i].length()));
                if (n < lines[i].length()) b.append('█');
            }
        }
        return b.toString();
    }

    // ---- D-pad (spec §3.5) ----

    private int zone(View f) {
        for (View v = f; v != null; v = v.getParent() instanceof View ? (View) v.getParent() : null) {
            if (v == bar) return 0;
            if (v == rightScroll || v == aiBoxRef) return 1;
            if (v == row) return 2;
            if (v == grid) return 3;
            if (v == tvWin || v == pcWin || v == sysWin) return 4;
            if (v == this) break;
        }
        return -1;
    }

    /** Called before the default dispatch while the home is shown. True = consumed. */
    // ---------------------------------------------------------------- v2.22 #157 / #158 widget pages

    /** True once there is any widget or named page: then the navigator shows and CH+/CH- page through them. */
    boolean hasWidgetPages() {
        return cfg != null && (cfg.gridWidgets.length() > 0 || cfg.pagesRoot.optJSONArray("widgetPages") != null
                && cfg.pagesRoot.optJSONArray("widgetPages").length() > 0);
    }

    /** The visible widget pages, ascending (hidden ones only by an agent); empty without widgets. */
    java.util.List<Integer> widgetPages() {
        return hasWidgetPages() ? com.omarchytv.home.link.HomePages.visible(cfg.pagesRoot) : new java.util.ArrayList<>();
    }

    int widgetPage() {
        return widgetPage;
    }

    /** Shows widget page p (0 = the classic Home panels); by: "remote", "agent" or "rotate" (for the event). */
    void showWidgetPage(int p) {
        showWidgetPage(p, "remote");
    }

    void showWidgetPage(int p, String by) {
        if (cfg == null || p < 0 || p > 0 && (!hasWidgetPages() || p > com.omarchytv.home.link.HomePages.total(cfg.pagesRoot))) return;
        boolean changed = widgetPage != p;
        widgetPage = p;
        savedWidgetPage = p;
        if (activeWs == 1) setWorkspace(1);
        if (p > 0) {
            wgrid.showPage(p);
            fitGrid();
        }
        wnav.set(widgetPages(), p, t);
        com.omarchytv.home.link.HomePages.shown = p;
        if (changed) OmarchyLink.widgetPageChanged(p, p == 0 ? "home" : pageId(p), by);
        scheduleRotate();
    }

    private String pageId(int p) {
        org.json.JSONArray m = cfg.pagesRoot.optJSONArray("widgetPages");
        for (int i = 0; m != null && i < m.length(); i++) {
            org.json.JSONObject o = m.optJSONObject(i);
            if (o != null && o.optInt("index") == p) return o.optString("id", "");
        }
        return "";
    }

    /** #158 "rotate": pages marked rotate take turns every widgetPageRotateSec while the Home is shown. */
    private final Runnable rotate = this::rotateTick;

    private void rotateTick() {
        if (cfg == null || activeWs != 1 || !isShown() || wgrid.editing()) {
            scheduleRotate();
            return;
        }
        java.util.List<Integer> turn = new java.util.ArrayList<>();
        for (int pg : widgetPages()) {
            org.json.JSONArray m = cfg.pagesRoot.optJSONArray("widgetPages");
            for (int i = 0; m != null && i < m.length(); i++) {
                org.json.JSONObject o = m.optJSONObject(i);
                if (o != null && o.optInt("index") == pg && o.optBoolean("rotate")) turn.add(pg);
            }
        }
        if (turn.size() >= 1) {
            int i = turn.indexOf(widgetPage);
            showWidgetPage(turn.get((i + 1) % turn.size()), "rotate");
        } else scheduleRotate();
    }

    private void scheduleRotate() {
        removeCallbacks(rotate);
        if (cfg != null && cfg.widgetPageRotateSec > 0 && hasWidgetPages()) postDelayed(rotate, cfg.widgetPageRotateSec * 1000L);
    }

    /**
     * CH+ / CH- on the Home: through the classic Home and the widget pages, in order. False at either end (or with no
     * widgets), so the key goes on to the workspaces as before.
     */
    boolean widgetStep(int dir) {
        if (activeWs != 1) return false;
        java.util.List<Integer> pages = widgetPages();
        if (pages.isEmpty()) return false;
        java.util.List<Integer> order = new java.util.ArrayList<>();
        order.add(0);
        order.addAll(pages);
        int i = order.indexOf(widgetPage) + dir;
        if (i < 0 || i >= order.size()) return false;
        showWidgetPage(order.get(i));
        return true;
    }

    Runnable pageListener;

    /** The grid sits between the bar and the dock, the navigator above the dock (or under the bar with "top"). */
    private void fitGrid() {
        int dockTop = dockTop();
        if (dockTop <= 0) return;
        boolean top = cfg != null && "top".equals(cfg.widgetNavPosition);
        int navH = wnav.getVisibility() == VISIBLE ? px(48) : 0;
        int dock = appWin.getVisibility() == VISIBLE ? getHeight() - dockTop : px(16);
        LayoutParams nl = (LayoutParams) wnav.getLayoutParams();
        nl.gravity = (top ? Gravity.TOP : Gravity.BOTTOM) | Gravity.CENTER_HORIZONTAL;
        nl.topMargin = top ? px(76) : 0;
        nl.bottomMargin = top ? 0 : dock + px(8);
        wnav.setLayoutParams(nl);
        LayoutParams wgl = (LayoutParams) wgrid.getLayoutParams();
        wgl.topMargin = px(76) + (top ? navH : 0);
        wgl.bottomMargin = Math.max(px(32), dock + px(16) + (top ? 0 : navH));
        wgrid.setLayoutParams(wgl);
    }

    boolean onKey(KeyEvent e) {
        int k = e.getKeyCode();
        if (wgrid.editing()) return wgrid.onKey(e);   // v2.22: moving or resizing a widget
        if (movingApp >= 0) return moveKey(e);
        if (editPanel != null) return panelKey(e);
        if (e.getAction() != KeyEvent.ACTION_DOWN) return false;
        if (k == KeyEvent.KEYCODE_C) {
            host.sys("cinemarchy");
            return true;
        }
        View f = act.getCurrentFocus();
        int z = zone(f);
        boolean arrow = k == KeyEvent.KEYCODE_DPAD_UP || k == KeyEvent.KEYCODE_DPAD_DOWN || k == KeyEvent.KEYCODE_DPAD_LEFT || k == KeyEvent.KEYCODE_DPAD_RIGHT;
        if (z == -1) {
            if (arrow) {
                focusDefault();
                return true;
            }
            return false;
        }
        if (z == 0) {
            if (k == KeyEvent.KEYCODE_DPAD_UP) return true;
            if (k == KeyEvent.KEYCODE_DPAD_DOWN) {
                if (activeWs == 1) {
                    if (!focusFirstVisible(widgets)) focusApp(lastApp);
                } else restoreFocus();
                return true;
            }
            if (k == KeyEvent.KEYCODE_DPAD_LEFT || k == KeyEvent.KEYCODE_DPAD_RIGHT) {
                boolean r = k == KeyEvent.KEYCODE_DPAD_RIGHT;
                List<View> order = new ArrayList<>();
                order.add(menuBtn);
                for (TextView w : ws) order.add(w);
                order.add(barRadio);
                order.add(barSpacex);
                order.addAll(barIcons);
                // hidden workspaces (and SpaceX TV when off) are GONE: skip them, or focus gets stuck
                int to = BarFocus.next(order, f, r, v -> v.getVisibility() == VISIBLE && v.isFocusable());
                if (to >= 0) order.get(to).requestFocus();
                else {
                    // Off either end the bar loops. ▶ past the last icon still stops at the floating companion first
                    // when it is on screen; with no companion (or going ◀ off the menu logo) it wraps to the other end.
                    boolean companion = BarFocus.pastEnd(order, f, r, v -> v.getVisibility() == VISIBLE && v.isFocusable()) && host.selectCompanion();
                    if (!companion) {
                        int w = BarFocus.wrap(order, f, r, v -> v.getVisibility() == VISIBLE && v.isFocusable());
                        if (w >= 0) order.get(w).requestFocus();
                    }
                }
                return true;
            }
            return false;
        }
        if (z == 3) {   // 3 · app grid: up from the first row goes to the bar
            if (k == KeyEvent.KEYCODE_DPAD_UP) {
                int pos = grid.getChildAdapterPosition(grid.findContainingItemView(f));
                if (pos >= 0 && pos < 7) {
                    wsFocus.put(3, f);
                    activeWsButton().requestFocus();
                    return true;
                }
                if (pos >= 7) {
                    focusGrid(pos - 7);
                    return true;
                }
            }
            if (k == KeyEvent.KEYCODE_DPAD_DOWN) {
                int pos = grid.getChildAdapterPosition(grid.findContainingItemView(f));
                if (pos >= 0) {
                    int to = Math.min(gridAdapter.getItemCount() - 1, pos + 7);
                    if (to / 7 > pos / 7) focusGrid(to);
                    return true;
                }
            }
            if (k == KeyEvent.KEYCODE_DPAD_LEFT || k == KeyEvent.KEYCODE_DPAD_RIGHT) {
                int pos = grid.getChildAdapterPosition(grid.findContainingItemView(f));
                int to = pos + (k == KeyEvent.KEYCODE_DPAD_RIGHT ? 1 : -1);
                if (pos >= 0 && to >= 0 && to < gridAdapter.getItemCount()) focusGrid(to);
                return true;
            }
            return false;
        }
        if (z == 4) {   // 2 / 4 / 5: default focus search inside the window; nothing above = the bar
            if (k == KeyEvent.KEYCODE_DPAD_UP) {
                View nx = f.focusSearch(FOCUS_UP);
                if (nx == null || zone(nx) != 4) {
                    wsFocus.put(activeWs, f);
                    activeWsButton().requestFocus();
                    return true;
                }
            }
            if (arrow) {
                int dir = k == KeyEvent.KEYCODE_DPAD_DOWN ? FOCUS_DOWN : k == KeyEvent.KEYCODE_DPAD_LEFT ? FOCUS_LEFT : k == KeyEvent.KEYCODE_DPAD_RIGHT ? FOCUS_RIGHT : FOCUS_UP;
                View nx = f.focusSearch(dir);
                if (nx != null && zone(nx) == 4) nx.requestFocus();
                return true;
            }
            return false;
        }
        switch (k) {
            case KeyEvent.KEYCODE_DPAD_UP:
                if (f == aiBoxRef && aiScroll.canScrollVertically(-1)) {
                    aiScroll.scrollBy(0, -Math.max(px(30), aiScroll.getHeight() / 2));
                    return true;
                }
                if (f == rightScroll) {
                    if (rightScroll.canScrollVertically(-1))
                        rightScroll.scrollBy(0, -Math.max(px(30), rightScroll.getHeight() / 2));
                    else if (!focusFirstVisible(widgets) || act.getCurrentFocus() == rightScroll) activeWsButton().requestFocus();
                    return true;
                }
                if (z == 2) {
                    if (!focusFirstVisible(widgets)) ws[0].requestFocus();
                } else if (z == 1) activeWsButton().requestFocus();
                return true;
            case KeyEvent.KEYCODE_DPAD_DOWN:
                if (f == aiBoxRef && aiScroll.canScrollVertically(1)) {
                    aiScroll.scrollBy(0, Math.max(px(30), aiScroll.getHeight() / 2));
                    return true;
                }
                if (f == rightScroll && rightScroll.canScrollVertically(1)) {
                    rightScroll.scrollBy(0, Math.max(px(30), rightScroll.getHeight() / 2));
                    return true;
                }
                if (z == 1) {
                    // Before the overflow scroll: focusing Deploys scrolls it into view, and Down from Deploys still reaches the scroll.
                    if (aiDownToDeploys(f == aiBoxRef, depBox.isShown(), depBox.isFocusable()) && depBox.requestFocus()) return true;
                    if (f != rightScroll && rightScroll.isShown() && rightScroll.isFocusable()
                            && rightScroll.requestFocus()) return true;
                    if (appWin.getVisibility() == VISIBLE) focusApp(lastApp);   // #181: no dock, stay
                    return true;
                }
                return true;
            case KeyEvent.KEYCODE_DPAD_LEFT:
            case KeyEvent.KEYCODE_DPAD_RIGHT: {
                boolean r = k == KeyEvent.KEYCODE_DPAD_RIGHT;
                if (z == 2) {
                    int pos = row.getChildAdapterPosition(row.findContainingItemView(f));
                    int to = pos + (r ? 1 : -1);
                    if (to >= 0 && to < rowAdapter.getItemCount()) focusApp(to);
                    return true;
                }
                View next = f.focusSearch(r ? FOCUS_RIGHT : FOCUS_LEFT);
                if (next != null && zone(next) == 1) next.requestFocus();
                return true;
            }
            default:
                return false;
        }
    }

    private boolean focusFirstVisible(ViewGroup g) {
        for (View v : new View[]{raceBox, wxBox, aiBoxRef, pcBox, depBox, rightScroll})
            if (v.isShown() && v.isFocusable() && v.requestFocus()) return true;
        return false;
    }

    /** The TV tile is the first item of the home row unless "tv.enabled" is false. */
    boolean tvShown() {
        return cfg == null || cfg.tvEnabled;
    }

    int tvOffset() {
        return tvShown() ? 1 : 0;
    }

    void focusApp(int pos) {
        if (appWin.getVisibility() != VISIBLE) {
            if (!focusFirstVisible(widgets)) activeWsButton().requestFocus();
            return;
        }
        focusIn(row, rowAdapter, pos, true);
    }

    void focusGrid(int pos) {
        focusIn(grid, gridAdapter, pos, false);
    }

    private void focusIn(RecyclerView rv, TileAdapter ad, int pos, boolean horizontal) {
        int n = ad.getItemCount();
        if (n == 0) {
            activeWsButton().requestFocus();
            return;
        }
        final int p = Math.max(0, Math.min(n - 1, pos));
        RecyclerView.ViewHolder h = rv.findViewHolderForAdapterPosition(p);
        if (h != null && fullyVisible(rv, h.itemView)) {
            h.itemView.requestFocus();
            return;
        }
        rv.scrollToPosition(p);
        rv.post(() -> {
            RecyclerView.ViewHolder h2 = rv.findViewHolderForAdapterPosition(p);
            if (h2 != null) {
                h2.itemView.requestFocus();
                if (horizontal) {
                    int l = h2.itemView.getLeft(), r = h2.itemView.getRight(), w = rv.getWidth();
                    if (r > w) rv.scrollBy(r - w + px(6), 0);
                    else if (l < 0) rv.scrollBy(l - px(6), 0);
                } else {
                    int tp = h2.itemView.getTop(), b = h2.itemView.getBottom(), hh = rv.getHeight();
                    if (b > hh) rv.scrollBy(0, b - hh + px(12));
                    else if (tp < 0) rv.scrollBy(0, tp - px(12));
                }
            }
        });
    }

    private static boolean fullyVisible(RecyclerView rv, View v) {
        return v.getLeft() >= 0 && v.getRight() <= rv.getWidth() && v.getTop() >= 0 && v.getBottom() <= rv.getHeight();
    }

    View focusedTile() {
        View f = act.getCurrentFocus();
        int z = zone(f);
        return z == 2 || z == 3 ? f : null;
    }

    // ---- move mode (OK lungo → Sposta): ◀▶ (▲▼ in the grid) move the app, OK saves, Back cancels ----

    void startMove(int appPos) {
        movingApp = appPos;
        movingInGrid = activeWs == 3;
        updateRowHeader();
        if (movingInGrid) {
            gridName.setText(act.getString(R.string.move_hint));
            focusGrid(appPos);
        } else focusApp(appPos + tvOffset());
    }

    /** The app grid's key hints; the workspace keys run 1..n, n = the workspaces in the bar. */
    private String gridHintsText() {
        return getContext().getString(R.string.v210_grid_hints, cfg != null ? cfg.workspaceOrder.size() : 5);
    }

    void endMove() {
        movingApp = -1;
        updateRowHeader();
        gridHints.setText(gridHintsText());
    }

    private boolean moveKey(KeyEvent e) {
        int k = e.getKeyCode();
        boolean down = e.getAction() == KeyEvent.ACTION_DOWN;
        int n = apps != null ? apps.getItemCount() : 0;
        int to = -1;
        switch (k) {
            case KeyEvent.KEYCODE_DPAD_LEFT:
                if (down && movingApp > 0) to = movingApp - 1;
                break;
            case KeyEvent.KEYCODE_DPAD_RIGHT:
                if (down && movingApp < n - 1) to = movingApp + 1;
                break;
            case KeyEvent.KEYCODE_DPAD_UP:
                if (down && movingInGrid && movingApp - 7 >= 0) to = movingApp - 7;
                break;
            case KeyEvent.KEYCODE_DPAD_DOWN:
                if (down && movingInGrid && movingApp + 7 < n) to = movingApp + 7;
                break;
            case KeyEvent.KEYCODE_DPAD_CENTER:
            case KeyEvent.KEYCODE_ENTER:
            case KeyEvent.KEYCODE_NUMPAD_ENTER:
                if (!down) host.finishMove(true);
                return true;
            case KeyEvent.KEYCODE_BACK:
            case KeyEvent.KEYCODE_ESCAPE:
                if (!down) host.finishMove(false);
                return true;
            default:
                return true;
        }
        if (to >= 0) {
            host.moveApp(movingApp, to);
            movingApp = to;
            rowAdapter.notifyDataSetChanged();
            gridAdapter.notifyDataSetChanged();
            if (movingInGrid) focusGrid(to);
            else focusApp(to + tvOffset());
        }
        return true;
    }

    private void updateRowHeader() {
        if (t == null) return;
        if (movingApp >= 0 && !movingInGrid) {
            appHints.setText(R.string.move_hint);
            return;
        }
        boolean tvFocused = lastApp == 0 && tvShown();
        appHints.setText(tvFocused ? R.string.v210_tv_hints : R.string.v210_app_hints);
        if (tvFocused) appName.setText("TV");
    }

    /** Home row tiles visible at once: Layout → App size (4..7); 0 (no config yet) gives the v2.9 six. */
    static int rowCols(int columns) {
        return columns <= 0 ? 6 : Math.max(4, Math.min(7, columns));
    }

    /** 16:9 tile width that fits cols tiles and cols - 1 gaps in inner px. */
    static int tileW(int inner, int gap, int cols) {
        return (inner - gap * (cols - 1)) / cols;
    }

    /** Design-px gap left between the centred clock and the now-playing label; below RADIO_BAR_MIN the label hides. */
    static final int RADIO_BAR_GAP = 16, RADIO_BAR_MIN = 80;

    /**
     * Max width for the now-playing label to the right of the centred clock and to the left of
     * the remaining right-hand bar (SpaceX, weather, icons; on LG/Samsung also the racing countdown).
     * {@code rightRestW} is that cluster plus the bar's right padding and the label's own side margins.
     * Returns 0 when the space is below {@code minW}, so the label should be hidden.
     */
    static int radioBarMaxWidth(int barW, int clockW, int rightRestW, int gap, int minW) {
        int avail = (barW - rightRestW) - (barW + clockW) / 2 - gap;
        return avail < minW ? 0 : avail;
    }

    // Home is designed at 1920×1080. The term box is 32+640; a 16 px gutter stays between it and the widgets.
    // Racing is wide enough for a full Grand Prix name plus the session time at 19 px Caskaydia Mono
    // ("United States" + 10 px + "sun 22 nov 05:00", 18 px pad each side). 382 leaves a little slack;
    // (1200 - 382 - 3*16 - 80) is divisible by 3 so weather/pc/ai still fill the 1200 row exactly.
    static final int HOME_W = 1920, HOME_MARGIN = 32, TERM_W = 640, WIDGET_GAP = 16, WIDGETS_W = 1120, RACE_COL_W = 382;

    /**
     * Right-aligned widgets row width in design px: the space from the term box gutter to the right margin (1200),
     * never the term box. Weather and the paired devices share this space.
     */
    static int widgetsWidth(boolean racing) {
        return HOME_W - HOME_MARGIN - (HOME_MARGIN + TERM_W + WIDGET_GAP);
    }

    /** Racing column: a fixed slot, only when the widget is on. */
    static int raceColWidth() { return RACE_COL_W; }

    /** PC / AI column; when racing is on, weather keeps an extra 80 px and these three share the rest. */
    static int sideColWidth(boolean racing) {
        if (!racing) return (WIDGETS_W - 32) / 3;
        return (widgetsWidth(true) - RACE_COL_W - 3 * WIDGET_GAP - 80) / 3;
    }

    static int weatherColWidth(boolean racing) {
        if (racing) return sideColWidth(true) + 80;
        // The weather card starts just beyond the terminal. Mirror that left edge around the screen center.
        return HOME_W - 2 * widgetsLeft(false);
    }

    /** Left edge of the right-aligned widgets row; must stay to the right of the term box. */
    static int widgetsLeft(boolean racing) {
        return HOME_W - HOME_MARGIN - widgetsWidth(racing);
    }

    private void applyRaceColumns(boolean racing) {
        float raceW = raceColWidth(), side = sideColWidth(racing), weather = weatherColWidth(racing);
        LinearLayout.LayoutParams rl = (LinearLayout.LayoutParams) raceBox.getLayoutParams();
        rl.width = px(raceW);
        rl.weight = 0f;
        raceBox.setLayoutParams(rl);
        LinearLayout.LayoutParams wxl = (LinearLayout.LayoutParams) wxBox.getLayoutParams();
        wxl.width = px(weather);
        wxl.weight = 0f;
        wxBox.setLayoutParams(wxl);
        wxTemp.setTextSize(TypedValue.COMPLEX_UNIT_PX, px(racing ? 50 : 60));
        LinearLayout.LayoutParams statsLp = (LinearLayout.LayoutParams) statsColumn.getLayoutParams();
        statsLp.width = px(side);
        statsColumn.setLayoutParams(statsLp);
        for (View col : new View[]{pcBox, macBox}) {
            LinearLayout.LayoutParams cl = (LinearLayout.LayoutParams) col.getLayoutParams();
            cl.width = px(side);
            cl.weight = 0f;
            col.setLayoutParams(cl);
        }
    }

    // ---- tiles: home row (TV + apps, App size per row, 16:9) and the 7-per-row grid of workspace 3 ----
    // Focus (spec): 4 px accent border + 2 px dark outer outline + scale 1.05; unfocused: 2 px muted border.

    private final class TileAdapter extends RecyclerView.Adapter<RecyclerView.ViewHolder> {
        private final boolean tvFirst;
        int cols;
        private final RecyclerView rv;

        TileAdapter(boolean tvFirst, int cols, RecyclerView rv) {
            this.tvFirst = tvFirst;
            this.cols = cols;
            this.rv = rv;
        }

        /** Home row with the TV tile shown ("tv.enabled": false hides it). */
        boolean tvOn() {
            return tvFirst && tvShown();
        }

        int appIndex(int pos) {
            return tvOn() ? pos - 1 : pos;
        }

        @Override
        public int getItemCount() {
            return (apps != null ? apps.getItemCount() : 0) + (tvOn() ? 1 : 0);
        }

        @Override
        public int getItemViewType(int position) {
            return tvOn() && position == 0 ? 1 : 0;
        }

        @NonNull
        @Override
        public RecyclerView.ViewHolder onCreateViewHolder(@NonNull ViewGroup parent, int viewType) {
            FrameLayout f = new FrameLayout(act);
            f.setFocusable(true);
            f.setClickable(true);
            if (viewType == 1) {   // TV tile: line TV icon (accent, ~56 px) over "TV" mono bold 28 px
                LinearLayout col = vbox();
                col.setGravity(Gravity.CENTER);
                ImageView iv = new ImageView(act);
                iv.setImageResource(R.drawable.ln_monitor);
                col.addView(iv, new LinearLayout.LayoutParams(px(56), px(56)));
                TextView tv = text("TV", 28, true);
                LinearLayout.LayoutParams tl = new LinearLayout.LayoutParams(-2, -2);
                tl.topMargin = px(8);
                col.addView(tv, tl);
                f.addView(col, new LayoutParams(-1, -1));
            } else {
                ImageView iv = new ImageView(act);
                iv.setScaleType(ImageView.ScaleType.CENTER_CROP);
                f.addView(iv, new LayoutParams(-1, -1));
                TextView tv = text("", 24, false);
                tv.setGravity(Gravity.CENTER);
                tv.setPadding(px(10), 0, px(10), 0);
                tv.setMaxLines(2);
                tv.setEllipsize(TextUtils.TruncateAt.END);
                f.addView(tv, new LayoutParams(-1, -1));
            }
            f.setForeground(new FocusRing());
            return new RecyclerView.ViewHolder(f) {
            };
        }

        private int inner() {
            return rv.getWidth() > 0 ? rv.getWidth() - rv.getPaddingLeft() - rv.getPaddingRight()
                    : Math.round(1920 * s) - px(64) - px(56) - px(4) - (tvFirst ? 0 : px(16));
        }

        /** Tile height with n per row (the row's height follows it). */
        int tileH(int n) {
            return tileW(inner(), px(20), n) * 9 / 16;
        }

        @Override
        public void onBindViewHolder(@NonNull RecyclerView.ViewHolder h, int pos) {
            FrameLayout f = (FrameLayout) h.itemView;
            int inner = inner();
            int gap = px(20);
            int w = tileW(inner, gap, cols);
            RecyclerView.LayoutParams lp = new RecyclerView.LayoutParams(tvFirst ? w : (inner / cols), w * 9 / 16);
            if (tvFirst) lp.rightMargin = pos == getItemCount() - 1 ? 0 : gap;
            else {
                lp.width = w;
                lp.leftMargin = gap / 2;
                lp.rightMargin = gap / 2;
                lp.bottomMargin = gap;
            }
            f.setLayoutParams(lp);
            boolean tvTile = tvOn() && pos == 0;
            final int app = appIndex(pos);
            if (tvTile) {
                LinearLayout col = (LinearLayout) f.getChildAt(0);
                ((ImageView) col.getChildAt(0)).setColorFilter(t.accent);
                ((TextView) col.getChildAt(1)).setTextColor(t.fgBright);
                GradientDrawable bg = new GradientDrawable();
                bg.setColor(t.bgLight);
                f.setBackground(bg);
            } else {
                ImageView iv = (ImageView) f.getChildAt(0);
                TextView tv = (TextView) f.getChildAt(1);
                Drawable banner = cfg.textTiles ? null : apps.bannerAt(app);
                boolean iconArt = false;
                if (banner == null && !cfg.textTiles) {   // no TV banner: show the app's icon instead of a bare text tile
                    Drawable ic = apps.iconAt(app);
                    if (ic != null) { banner = ic; iconArt = true; }
                }
                iv.setScaleType(iconArt ? ImageView.ScaleType.FIT_CENTER : ImageView.ScaleType.CENTER_CROP);
                iv.setImageDrawable(banner);
                iv.setVisibility(banner != null ? VISIBLE : GONE);
                // #184: an app icon keeps its name under it (a banner already carries the name)
                if (iconArt) iv.setPadding(px(8), px(6), px(8), px(30));
                else iv.setPadding(px(2), px(2), px(2), px(2));
                tv.setText(apps.labelAt(app));
                tv.setVisibility(banner != null && !iconArt ? GONE : VISIBLE);
                tv.setGravity(iconArt ? Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL : Gravity.CENTER);
                tv.setMaxLines(iconArt ? 1 : 2);
                tv.setTextSize(TypedValue.COMPLEX_UNIT_PX, (iconArt ? 17 : 24) * s * big);
                tv.setPadding(px(10), 0, px(10), iconArt ? px(6) : 0);
                tv.setTextColor(cfg.textTiles ? t.fg : t.fgBright);
                GradientDrawable bg = new GradientDrawable();
                bg.setColor(cfg.textTiles ? t.bgLight : Theme.withAlpha(t.bgLight, Math.max(0.30f, opacity(cfg) + noBlur() - 0.15f)));
                f.setBackground(bg);
            }
            f.setAlpha(movingApp >= 0 && app == movingApp && (movingInGrid != tvFirst) ? 0.85f : 1f);
            styleTile(f, f.isFocused(), false);
            f.setOnFocusChangeListener((v, has) -> {
                styleTile((FrameLayout) v, has, true);
                if (has) {
                    int p = rv.getChildAdapterPosition(v);
                    if (p < 0) return;
                    if (tvFirst) {
                        lastApp = p;
                        if (movingApp < 0) {
                            appName.setText(tvOn() && p == 0 ? "TV" : apps.labelAt(appIndex(p)));
                            updateRowHeader();
                        }
                    } else if (movingApp < 0) gridName.setText(apps.labelAt(p));
                }
            });
            f.setOnClickListener(v -> {
                int p = rv.getChildAdapterPosition(v);
                if (p < 0) return;
                if (tvOn() && p == 0) host.openTv();
                else host.launchApp(appIndex(p));
            });
            f.setOnLongClickListener(v -> {
                int p = rv.getChildAdapterPosition(v);
                if (p < 0) return true;
                if (tvOn() && p == 0) host.openWalker();   // the TV tile cannot be moved or hidden
                else host.tileMenu(appIndex(p), v);
                return true;
            });
            if (tvFirst && pos == lastApp && appName.getText().length() == 0) appName.setText(tvTile ? "TV" : apps.labelAt(app));
        }
    }

    /** Focused tile scale-up (clearer remote focus; calmer in light mode). */
    static float focusScale(boolean focused, boolean lightMode) {
        if (!focused) return 1f;
        return lightMode ? 1.03f : 1.07f;
    }

    private void styleTile(FrameLayout f, boolean focused, boolean animate) {
        Drawable d = f.getForeground();
        if (d instanceof FocusRing) ((FocusRing) d).set(focused);
        View label = f.getChildAt(f.getChildCount() - 1);
        if (label instanceof TextView && cfg != null && cfg.textTiles) {
            ((TextView) label).setTypeface(focused ? tfBold : tf);
            ((TextView) label).setTextColor(focused ? t.fgBright : t.fg);
        }
        boolean light = LightMode.active(act);
        float sc = focusScale(focused, light);
        f.setZ(focused ? 6f : 0f);
        if (animate && !light) f.animate().scaleX(sc).scaleY(sc).setDuration(120).start();
        else {
            f.setScaleX(sc);
            f.setScaleY(sc);
        }
    }

    /** Tile border: unfocused 2 px muted; focused 2 px dark outer outline + 4 px accent inside it. */
    private final class FocusRing extends Drawable {
        private final Paint p = new Paint();
        private boolean on;

        FocusRing() {
            p.setStyle(Paint.Style.STROKE);
        }

        void set(boolean focused) {
            if (on != focused) {
                on = focused;
                invalidateSelf();
            }
        }

        @Override
        public void draw(@NonNull android.graphics.Canvas c) {
            if (t == null) return;
            android.graphics.Rect b = getBounds();
            if (!on) {
                float w = px(2);
                p.setStrokeWidth(w);
                p.setColor(t.muted);
                c.drawRect(b.left + w / 2, b.top + w / 2, b.right - w / 2, b.bottom - w / 2, p);
                return;
            }
            int acc = accent();
            float glow = px(6), o = px(2), a = px(4);
            p.setStrokeWidth(glow);
            p.setColor(Theme.withAlpha(acc, 0.36f));
            c.drawRect(b.left + glow / 2, b.top + glow / 2, b.right - glow / 2, b.bottom - glow / 2, p);
            p.setStrokeWidth(o);
            p.setColor(t.light ? Theme.withAlpha(t.fg, 0.45f) : 0xE6000000);
            c.drawRect(b.left + o / 2, b.top + o / 2, b.right - o / 2, b.bottom - o / 2, p);
            p.setStrokeWidth(a);
            p.setColor(t.readableText(acc));
            c.drawRect(b.left + o + a / 2, b.top + o + a / 2, b.right - o - a / 2, b.bottom - o - a / 2, p);
        }

        @Override
        public void setAlpha(int alpha) {
        }

        @Override
        public void setColorFilter(android.graphics.ColorFilter cf) {
        }

        @Override
        public int getOpacity() {
            return android.graphics.PixelFormat.TRANSLUCENT;
        }
    }

    /** Progress bar: track = selection, fill = given colour, square ends. */
    static final class BarView extends View {
        private final Paint tr = new Paint(), fl = new Paint();
        private final double f;

        BarView(Context c, int track, int fill, double f) {
            super(c);
            tr.setColor(track);
            fl.setColor(fill);
            this.f = Math.max(0, Math.min(1, f));
        }

        @Override
        protected void onDraw(android.graphics.Canvas c) {
            c.drawRect(0, 0, getWidth(), getHeight(), tr);
            c.drawRect(0, 0, (float) (getWidth() * f), getHeight(), fl);
        }
    }
}
