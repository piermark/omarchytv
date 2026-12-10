import QtQuick
import Quickshell
import qs.Commons
import qs.Commons as Commons
import qs.Ui

// OmarchyTV in the Omarchy bar. The icon shows the TV at a glance (accent when connected, a dot when an agent
// waits for your OK, drop a file on it to cast). The popup is the TV's remote plus everything the PC tools do
// with it: cast, second screen, apps, theme, AI, LG/Samsung bridge. All work happens in LinkSession, which only
// runs real omarchy-link / omarchy-tv commands; buttons for keys the TV does not list are not shown.
BarWidget {
  id: root
  moduleName: "com.omarchytv.link"

  // ------------------------------------------------------------------ state
  readonly property var session: LinkSession
  readonly property var st: LinkSession.state
  readonly property bool paired: !!st.paired
  // v2.23 an LG / Samsung TV's own remote, paired on the bridge: the Remote and Apps tabs work through it
  readonly property bool nativeMode: bridgeMode && !!(st.native && st.native.paired)
  readonly property bool connected: !!st.connected || nativeMode
  readonly property bool sleeping: !!st.screensaver
  readonly property string tvName: st.tv && st.tv.name ? String(st.tv.name) : "OmarchyTV"
  readonly property string appLabel: st.foreground && st.foreground.label ? String(st.foreground.label)
    : (st.homeVisible ? "Home" : "")
  readonly property bool showLabel: Boolean(setting("showLabel", true))
  readonly property int dockApps: Math.max(4, Number(setting("appCount", 8)) || 8)
  readonly property bool assistantOn: !st.assistant || st.assistant.enabled !== false
  readonly property bool monitorOn: !!(st.aiSettings && st.aiSettings.monitor)
  readonly property bool hasOmarchyTv: !!(st.tools && st.tools.omarchyTv)
  readonly property bool dpad: can("key:up") && can("key:down") && can("key:left") && can("key:right")
  readonly property int approvalsCount: (st.approvals || []).length
  // LG / Samsung: no pairing, but with the bridge on, Televideo, the Guide, AI LIVE and the night shift work through it
  readonly property bool bridgeMode: !paired && !!(st.bridge && st.bridge.running && st.bridge.agentKey)
  readonly property var studio: st.studio || ({})
  readonly property bool androidTv: paired   // scenes, agent pages, Home Assistant, Ambilight, open: Android TV only

  property bool popupOpen: false
  readonly property bool open: popupOpen
  property string tab: "remote"
  property bool inputFocused: false
  property string flashKey: ""

  // ------------------------------------------------------------------ look (Omarchy theme)
  readonly property color fg: Commons.Color.popups.text
  readonly property color dim: alpha(fg, 0.58)
  readonly property color bg: Commons.Color.popups.background
  readonly property color accent: Commons.Color.accent
  readonly property color accent2: st.themePreview && st.themePreview.accent2 ? st.themePreview.accent2 : Qt.lighter(accent, 1.3)
  readonly property color onAccent: Commons.Color.background
  readonly property color good: swatch("green", "#73c991")
  readonly property color warn: swatch("yellow", "#e0b860")
  readonly property color bad: Commons.Color.urgent
  readonly property string font: bar ? bar.fontFamily : Style.font.family
  readonly property real rad: Math.max(Style.cornerRadius, 0)
  readonly property color barFg: bar ? bar.foreground : Commons.Color.foreground

  function alpha(c, a) { return Qt.rgba(c.r, c.g, c.b, a) }
  function swatch(key, fallback) {
    var s = st.themePreview && st.themePreview.swatches || []
    for (var i = 0; i < s.length; i++) if (s[i].key === key) return s[i].color
    return fallback
  }
  function can(cap) { return LinkSession.can(cap) }

  // Breathing glow (0..1) and a running clock for the equaliser and the radar: only while the popup is open.
  property real pulse: 0
  SequentialAnimation on pulse {
    running: root.popupOpen
    loops: Animation.Infinite
    NumberAnimation { from: 0; to: 1; duration: 1400; easing.type: Easing.InOutSine }
    NumberAnimation { from: 1; to: 0; duration: 1400; easing.type: Easing.InOutSine }
  }
  property real beat: 0
  NumberAnimation on beat { running: root.popupOpen; from: 0; to: 600; duration: 600000; loops: Animation.Infinite }

  readonly property var ic: ({
    tv: "\u{f0502}", tvClassic: "\u{f07f4}", remote: "\u{f0ec5}",
    playPause: "\u{f040e}", play: "\u{f040a}", pause: "\u{f03e4}", stop: "\u{f04db}", prev: "\u{f04ae}", next: "\u{f04ad}",
    rewind: "\u{f045f}", ff: "\u{f0211}", volUp: "\u{f075d}", volDown: "\u{f075e}", mute: "\u{f075f}",
    chevronUp: "\u{f0143}", chevronDown: "\u{f0140}", chevronLeft: "\u{f0141}", chevronRight: "\u{f0142}",
    back: "\u{f004d}", home: "\u{f02dc}", apps: "\u{f003b}",
    cast: "\u{f0118}", castOn: "\u{f0119}", upload: "\u{f0a4d}", monitor: "\u{f0379}", monitorShare: "\u{f1483}",
    sync: "\u{f04e6}", check: "\u{f012c}", checkCircle: "\u{f05e0}", alert: "\u{f0028}", sleep: "\u{f04b2}",
    close: "\u{f0156}", refresh: "\u{f0450}", robot: "\u{f06a9}", robotHappy: "\u{f1719}", mic: "\u{f036c}",
    voice: "\u{f05cb}", brain: "\u{f09d1}", cog: "\u{f0493}", palette: "\u{f03d8}", swatch: "\u{f08b5}",
    music: "\u{f075a}", radio: "\u{f0439}", movie: "\u{f0fce}", film: "\u{f0230}", photos: "\u{f02f9}",
    images: "\u{f02ef}", wallpaper: "\u{f0e09}", clipboard: "\u{f014c}", file: "\u{f0224}", link: "\u{f0339}",
    linkOff: "\u{f033a}", text: "\u{f09ed}", magnify: "\u{f0349}", search: "\u{f0349}", lan: "\u{f0318}",
    ip: "\u{f0a60}", key: "\u{f030b}", gamepad: "\u{f0297}", office: "\u{f0991}", credits: "\u{f029a}",
    history: "\u{f02da}", shield: "\u{f0565}", sparkle: "\u{f0ae2}", rocket: "\u{f14de}", info: "\u{f02fd}",
    more: "\u{f01d8}", laptop: "\u{f0322}", screenshot: "\u{f0e51}", moveWindow: "\u{f0736}", list: "\u{f0279}",
    tvGuide: "\u{f0503}", timer: "\u{f051b}", handoff: "\u{f04e1}", eyeOff: "\u{f0209}", bell: "\u{f009c}",
    widgets: "\u{f072c}", keyboard: "\u{f097b}", android: "\u{f0032}", send: "\u{f048a}",
    netflix: "\u{f0746}", youtube: "\u{f05c3}", spotify: "\u{f04c7}", plex: "\u{f06ba}", twitch: "\u{f0543}",
    kodi: "\u{f0314}", vlc: "\u{f057c}", chrome: "\u{f02af}",
    teletext: "\u{f1001}", bulb: "\u{f0335}", bulbOn: "\u{f06e8}", bulbGroup: "\u{f1253}", ledStrip: "\u{f1051}",
    homeAssistant: "\u{f07d0}", night: "\u{f0594}", calendar: "\u{f00f0}", puzzle: "\u{f0431}", trash: "\u{f01b4}",
    plus: "\u{f0415}", eye: "\u{f0208}", people: "\u{f0849}", chat: "\u{f0b79}", save: "\u{f0193}",
    sun: "\u{f0599}", pulseIcon: "\u{f0430}", xLogo: "\u{f0544}", sunrise: "\u{f059c}", grok: "\u{f1719}",
    terminal: "\u{f018d}", alarm: "\u{f0020}", desktop: "\u{f01c4}", play2: "\u{f040c}", textBox: "\u{f021a}"
  })

  // A mark for well-known apps (the protocol sends no icons): "" means "use the monogram".
  function appGlyph(pkg, label) {
    var s = (String(pkg || "") + " " + String(label || "")).toLowerCase()
    var marks = [["netflix", ic.netflix], ["youtube", ic.youtube], ["spotify", ic.spotify], ["plex", ic.plex],
                 ["twitch", ic.twitch], ["kodi", ic.kodi], ["vlc", ic.vlc], ["chrome", ic.chrome],
                 ["cinemarchy", ic.movie], ["radiomarchy", ic.radio], ["music", ic.music], ["omarchytv", ic.tv],
                 ["launcher", ic.home], ["settings", ic.cog], ["photo", ic.photos], ["gallery", ic.photos]]
    for (var i = 0; i < marks.length; i++) if (s.indexOf(marks[i][0]) >= 0) return marks[i][1]
    return ""
  }
  // A stable colour per app, from the theme's own palette.
  function tintFor(str) {
    var keys = ["blue", "magenta", "cyan", "green", "yellow", "red"]
    var h = 0, t = String(str || "")
    for (var i = 0; i < t.length; i++) h = (h * 31 + t.charCodeAt(i)) >>> 0
    return swatch(keys[h % keys.length], accent)
  }

  // ------------------------------------------------------------------ actions
  function sendKey(k) {
    if (!connected || !can("key:" + k)) return
    session.key(k)
    flashKey = k
    flashTimer.restart()
  }
  Timer { id: flashTimer; interval: 160; onTriggered: root.flashKey = "" }
  function op(obj) { return session.send(obj) }
  function run(id) { return session.run(id) }
  function syncTheme() { session.syncTheme() }
  function castClipboard() { session.castClipboardImage() }
  function pickFile() { if (hasOmarchyTv) run("send:pick"); else goTab("cast") }
  function castDropped(d) {
    if (d.hasUrls && d.urls.length) {
      for (var i = 0; i < Math.min(d.urls.length, 8); i++) session.castTarget(String(d.urls[i]))
    } else if (d.hasText && String(d.text).trim()) {
      var t = String(d.text).trim()
      if (/^(https?|file):\/\//.test(t)) session.castTarget(t); else session.castText(t)
    }
    d.acceptProposedAction()
  }
  function goTab(name) { if (paired || bridgeMode) tab = name }
  function openAsk() { goTab("ai"); askFocusTimer.restart() }
  Timer { id: askFocusTimer; interval: 80; onTriggered: if (view.item && view.item.focusAsk) view.item.focusAsk() }
  function focusKeys() { keys.forceActiveFocus(); inputFocused = false }
  function toastMsg(t) { toast.show(t) }
  function typeOnTv() { tab = "remote"; typeFocusTimer.restart() }
  Timer { id: typeFocusTimer; interval: 80; onTriggered: if (view.item && view.item.focusType) view.item.focusType() }

  function close() { popupOpen = false }
  onPopupOpenChanged: {
    if (popupOpen) {
      LinkSession.watchers += 1
      if (!paired) { tab = "pair"; session.discover() } else { if (tab === "pair") tab = "remote"; session.refresh() }
      Qt.callLater(focusKeys)
    } else {
      LinkSession.watchers = Math.max(0, LinkSession.watchers - 1)
    }
  }
  onPairedChanged: if (popupOpen) tab = paired ? "remote" : "pair"
  Component.onDestruction: if (popupOpen) LinkSession.watchers = Math.max(0, LinkSession.watchers - 1)
  Connections {
    target: LinkSession
    function onToast(message) { if (root.popupOpen && message) toast.show(message) }
  }

  readonly property var tabs: paired ? [
    { id: "remote", icon: ic.remote, label: "Remote" }, { id: "cast", icon: ic.cast, label: "Cast" },
    { id: "screen", icon: ic.monitorShare, label: "Screen" }, { id: "apps", icon: ic.apps, label: "Apps" },
    { id: "theme", icon: ic.palette, label: "Theme" }, { id: "ai", icon: ic.robot, label: "AI" },
    { id: "grok", icon: ic.grok, label: "Grok" }, { id: "televideo", icon: ic.teletext, label: "Televideo" },
    { id: "lights", icon: ic.bulbOn, label: "Ambilight · Lights" },
    { id: "lg", icon: ic.lan, label: "LG · Samsung" }, { id: "settings", icon: ic.cog, label: "Settings" }]
    : bridgeMode ? (nativeMode ? [{ id: "remote", icon: ic.remote, label: "Remote" }, { id: "apps", icon: ic.apps, label: "Apps" }] : [])
                   .concat([{ id: "pair", icon: ic.lan, label: "LG · Samsung" }, { id: "ai", icon: ic.robot, label: "AI" },
                    { id: "grok", icon: ic.grok, label: "Grok" }, { id: "televideo", icon: ic.teletext, label: "Televideo" }])
    : []
  // what each section reads from the TV when it opens (the session keeps nothing running for it)
  onTabChanged: {
    if (!popupOpen) return
    if (tab === "ai" || tab === "televideo") session.studio()
    else if (tab === "lights") { session.lights("refresh"); session.studio(["scenes"]) }
    else if (tab === "grok") session.grokbot("refresh")
    else if (tab === "settings") session.studio(["pages"])
  }

  function handleKey(e) {
    var k = e.key, t = String(e.text || "").toLowerCase()
    if (k === Qt.Key_Escape || k === Qt.Key_Backspace) {
      if (tab === "pair" && view.item && view.item.back && view.item.back()) return true
      if (tab === "remote" && connected && k === Qt.Key_Backspace) { sendKey("back"); return true }
      if (tab !== "remote" && tab !== "pair") { tab = paired ? "remote" : "pair"; return true }
      if (k === Qt.Key_Escape && tab === "remote" && connected) { sendKey("back"); return true }
      close(); return true
    }
    if ((k === Qt.Key_Tab || k === Qt.Key_Backtab) && tabs.length) {
      var i = Math.max(0, tabs.findIndex(function(x) { return x.id === tab }))
      tab = tabs[(i + (k === Qt.Key_Backtab ? tabs.length - 1 : 1)) % tabs.length].id
      return true
    }
    if (tab === "pair") {
      if (k === Qt.Key_Up || k === Qt.Key_Down) { view.item.moveCursor(k === Qt.Key_Up ? -1 : 1); return true }
      if (k === Qt.Key_Return || k === Qt.Key_Enter) { view.item.activate(); return true }
      if (t === "r") { session.discover(); return true }
      if (t === "q") { close(); return true }
      return false
    }
    if (t >= "0" && t <= "9") { var n = t === "0" ? 9 : Number(t) - 1; if (n < tabs.length) tab = tabs[n].id; return true }
    if (!paired) return false
    var dk = dpad ? { up: "up", down: "down", left: "left", right: "right" }
                  : { up: "volume_up", down: "volume_down", left: "previous", right: "next" }
    if (k === Qt.Key_Up) { sendKey(dk.up); return true }
    if (k === Qt.Key_Down) { sendKey(dk.down); return true }
    if (k === Qt.Key_Left) { sendKey(dk.left); return true }
    if (k === Qt.Key_Right) { sendKey(dk.right); return true }
    if (k === Qt.Key_Return || k === Qt.Key_Enter) { sendKey(dpad && can("key:select") ? "select" : "play_pause"); return true }
    switch (t) {
      case "h": case "g": sendKey("home"); return true
      case "b": sendKey("back"); return true
      case " ": case "p": sendKey("play_pause"); return true
      case "+": case "=": sendKey("volume_up"); return true
      case "-": case "_": sendKey("volume_down"); return true
      case "m": sendKey("mute"); return true
      case ",": sendKey("rewind"); return true
      case ".": sendKey("fast_forward"); return true
      case "s": sendKey("stop"); return true
      case "a": tab = tab === "apps" ? "remote" : "apps"; return true
      case "/": openAsk(); return true
      case "t": syncTheme(); return true
      case "c": castClipboard(); return true
      case "k": typeOnTv(); return true
      case "l": tab = tab === "lights" ? "remote" : "lights"; return true
      case "q": close(); return true
    }
    return false
  }

  // ------------------------------------------------------------------ the bar icon
  // #81: BarIconButton is an icon slot. The app on screen goes in its own labelText (drawn beside the icon in the
  // bar's font), and the widget reports the width icon + label need, so nothing is drawn over the next widget.
  // A vertical bar has no room for a horizontal label: icon only, as in the shell's ActiveWindow widget.
  readonly property string tvLabel: root.showLabel && root.connected && !root.sleeping ? root.appLabel : ""
  readonly property string labelText: root.vertical ? "" : (root.nyText ? root.nyText + (root.tvLabel ? "  ·  " + root.tvLabel : "")
                                                                         : root.tvLabel)

  // v2.24 the New Year countdown, small, beside the icon (omarchy-link newyear on): only in the last days of the
  // year, then "✦ 2027" for an hour after midnight. The session publishes {target, year}; the seconds tick here.
  property string nyText: ""
  function two(n) { return (n < 10 ? "0" : "") + n }
  function newYearText(target, year) {
    var left = Math.floor(target - Date.now() / 1000)
    if (left <= 0) return left > -3600 ? "✦ " + year : ""
    if (left > 86400) return "✦ " + Math.ceil(left / 86400) + "d"
    var h = Math.floor(left / 3600), m = Math.floor(left % 3600 / 60), s = left % 60
    return "✦ " + (h > 0 ? h + ":" + two(m) : m) + ":" + two(s)
  }
  Timer {
    interval: 1000; repeat: true; triggeredOnStart: true
    running: !!(root.st.newYear && root.st.newYear.target)
    onTriggered: root.nyText = root.newYearText(Number(root.st.newYear.target), Number(root.st.newYear.year))
    onRunningChanged: if (!running) root.nyText = ""
  }
  readonly property string statusText: !paired ? "not paired" : !connected ? "offline" : sleeping ? "screensaver"
    : (appLabel ? appLabel : "on")

  implicitWidth: root.vertical ? root.barSize
    : Math.max(root.barSize, Math.ceil(button.canvasSize + (labelText ? labelMetrics.implicitWidth + Style.space(4) : 0)
                                       + 2 * button.scaledHorizontalMargin))
  implicitHeight: root.barSize

  Text { id: labelMetrics; visible: false; text: root.labelText; font.family: button.fontFamily; font.pixelSize: button.fontSize }

  BarIconButton {
    id: button
    anchors.fill: parent
    bar: root.bar
    text: root.sleeping ? root.ic.sleep : root.ic.tv
    labelText: root.labelText
    fixedWidth: -1
    foreground: root.connected && !root.sleeping ? root.accent : root.barFg
    opacity: root.paired && !root.connected ? 0.55 : 1
    active: root.popupOpen
    tooltipText: root.tvName + " · " + root.statusText + (root.approvalsCount ? " · " + root.approvalsCount + " waiting for your OK" : "")
    onPressed: root.popupOpen = !root.popupOpen
  }
  Rectangle {   // an agent asked from the TV and waits for this PC's OK
    visible: root.approvalsCount > 0
    width: 6; height: 6; radius: 3
    x: parent.width / 2 + 5; y: parent.height / 2 - 8
    color: root.bad
    SequentialAnimation on opacity {
      running: root.approvalsCount > 0
      loops: Animation.Infinite
      NumberAnimation { from: 1; to: 0.3; duration: 900 }
      NumberAnimation { from: 0.3; to: 1; duration: 900 }
    }
  }
  DropArea {    // drop a photo, a video or a link on the icon: it plays on the TV
    anchors.fill: parent
    enabled: root.paired
    onDropped: function(d) { root.castDropped(d); root.toastMsg("Sending to " + root.tvName) }
  }

  // ------------------------------------------------------------------ the popup
  KeyboardPanel {
    id: panel
    anchorItem: button
    owner: root
    bar: root.bar
    open: root.popupOpen
    focusTarget: keys
    contentWidth: panel.fittedContentWidth(Style.space(420))
    contentHeight: panel.fittedContentHeight(layout.implicitHeight, Style.space(720))

    Item {
      id: keys
      anchors.fill: parent
      focus: true
      Keys.onPressed: function(e) { e.accepted = root.handleKey(e) }

      Column {
        id: layout
        width: parent.width
        spacing: Style.space(10)
        readonly property real fixedH: header.height + (tabBar.visible ? tabBar.height + spacing : 0) + spacing

        // ---- header: TV mark, OMARCHYTV, live dot, TV name
        Item {
          id: header
          width: parent.width
          height: Style.space(30)
          Row {
            anchors.verticalCenter: parent.verticalCenter
            spacing: Style.space(8)
            Text {
              text: root.ic.tv; color: root.accent
              font.family: root.font; font.pixelSize: Style.font.display
              anchors.verticalCenter: parent.verticalCenter
              style: Text.Outline; styleColor: root.alpha(root.accent, 0.18 * root.pulse)
            }
            Column {
              anchors.verticalCenter: parent.verticalCenter
              Text { text: "OMARCHYTV"; color: root.fg; font.family: root.font; font.pixelSize: Style.font.subtitle; font.bold: true; font.letterSpacing: 2 }
              Row {
                spacing: Style.space(5)
                Rectangle {
                  width: 7; height: 7; radius: 4
                  anchors.verticalCenter: parent.verticalCenter
                  color: root.connected ? (root.sleeping ? root.warn : root.good) : root.dim
                  opacity: root.connected ? 0.55 + 0.45 * root.pulse : 1
                }
                Text {
                  text: root.paired ? root.tvName + " · " + root.statusText : root.bridgeMode ? "LG · Samsung · bridge on" : "no TV yet"
                  color: root.dim; font.family: root.font; font.pixelSize: Style.font.caption
                  width: Math.min(implicitWidth, header.width - Style.space(150)); elide: Text.ElideRight
                }
              }
            }
          }
          Row {
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            spacing: Style.space(4)
            Chip {
              w: root; visible: root.approvalsCount > 0; icon: root.ic.shield; tint: root.accent
              text: root.approvalsCount + " waiting"; clickable: true; onClicked: root.goTab("ai")
            }
            Act { w: root; width: Style.space(28); iconText: root.ic.close; tooltipText: "Close  Q"; onClicked: root.close() }
          }
        }

        // ---- sections
        Row {
          id: tabBar
          visible: root.tabs.length > 0
          width: parent.width
          spacing: Style.space(2)
          Repeater {
            model: root.tabs
            Item {
              id: tb
              required property var modelData
              required property int index
              readonly property bool on: root.tab === modelData.id
              width: (tabBar.width - tabBar.spacing * (root.tabs.length - 1)) / root.tabs.length
              height: Style.space(32)
              Rectangle {
                anchors.fill: parent
                radius: root.rad
                color: tb.on ? root.alpha(root.accent, 0.18) : (th.containsMouse ? root.alpha(root.fg, 0.07) : "transparent")
                Behavior on color { ColorAnimation { duration: Style.duration(140) } }
              }
              Rectangle {
                anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter
                width: tb.on ? parent.width * 0.6 : 0; height: 2; radius: 1
                color: root.accent
                Behavior on width { NumberAnimation { duration: Style.duration(200); easing.type: Easing.OutCubic } }
              }
              Text {
                anchors.centerIn: parent
                text: tb.modelData.icon
                color: tb.on ? root.accent : root.fg
                font.family: root.font; font.pixelSize: Style.font.iconLarge
                scale: th.pressed ? 0.88 : 1
                Behavior on scale { NumberAnimation { duration: Style.duration(120) } }
              }
              Rectangle {   // an approval waits: a dot on the AI section
                visible: tb.modelData.id === "ai" && root.approvalsCount > 0
                width: 6; height: 6; radius: 3; color: root.bad
                x: parent.width / 2 + 7; y: 5
              }
              MouseArea { id: th; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { root.tab = tb.modelData.id; root.focusKeys() } }
              ToolTipHint { w: root; text: tb.modelData.label + (tb.index < 10 ? "  " + ((tb.index + 1) % 10) : "  Tab"); show: th.containsMouse }
            }
          }
        }

        Flickable {
          id: flick
          width: parent.width
          // The card's real inner height: what fittedContentHeight() gives the content (the 720 cap, and the
          // screen on a short display) minus the panel's padding and border, which the card also takes (#180).
          readonly property real maxH: panel.fittedContentHeight(100000, Style.space(720)) - (Number(panel.verticalContentInset) || 0) - layout.fixedH
          height: Math.min(view.height, maxH)
          contentWidth: width
          contentHeight: view.height
          clip: contentHeight > height
          boundsBehavior: Flickable.StopAtBounds
          interactive: contentHeight > height

          Loader {
            id: view
            width: flick.width
            height: item ? item.implicitHeight : 0
            sourceComponent: ({ remote: remoteView, cast: castView, screen: screenView, apps: appsView, theme: themeView,
                                ai: aiView, lg: lgView, settings: settingsView, pair: pairView, grok: grokView,
                                televideo: televideoView, lights: lightsView })[root.tab] || remoteView
            onLoaded: { flick.contentY = 0; fade.restart() }
            NumberAnimation { id: fade; target: view.item; property: "opacity"; from: 0; to: 1; duration: Style.duration(180) }
          }
        }
      }

      // ---- toast
      Rectangle {
        id: toast
        property string message: ""
        function show(m) { message = m; opacity = 1; toastTimer.restart() }
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: Style.space(4) + (1 - opacity) * Style.space(10)
        z: 100
        visible: opacity > 0
        opacity: 0
        Behavior on opacity { NumberAnimation { duration: Style.duration(200) } }
        width: Math.min(parent.width - Style.space(20), toastText.implicitWidth + Style.space(24))
        height: toastText.implicitHeight + Style.space(12)
        radius: height / 2
        color: Commons.Color.tooltip.background
        border.width: 1; border.color: root.accent
        Text {
          id: toastText
          anchors.centerIn: parent
          width: Math.min(implicitWidth, toast.parent.width - Style.space(44))
          text: toast.message
          color: Commons.Color.tooltip.text
          elide: Text.ElideRight
          font.family: root.font; font.pixelSize: Style.font.caption
        }
        Timer { id: toastTimer; interval: 2600; onTriggered: toast.opacity = 0 }
      }
      // errors from the session (scan, pair, a command that failed) as a strip, while paired
      Rectangle {
        visible: root.paired && !!root.st.error && root.tab !== "pair"
        anchors.top: parent.top
        anchors.right: parent.right; anchors.rightMargin: Style.space(36)
        anchors.left: parent.left; anchors.leftMargin: Style.space(150)
        height: Style.space(22)
        radius: height / 2
        color: root.alpha(root.bad, 0.18)
        border.width: 1; border.color: root.alpha(root.bad, 0.5)
        Text {
          anchors.centerIn: parent
          width: parent.width - Style.space(14)
          text: root.ic.alert + " " + root.st.error
          color: root.fg; elide: Text.ElideRight
          font.family: root.font; font.pixelSize: Style.font.caption
        }
      }
    }
  }

  Component { id: remoteView; RemoteView { w: root } }
  Component { id: castView; CastView { w: root } }
  Component { id: screenView; ScreenView { w: root } }
  Component { id: appsView; AppsView { w: root } }
  Component { id: themeView; ThemeView { w: root } }
  Component { id: aiView; AiView { w: root } }
  Component { id: lgView; LgView { w: root } }
  Component { id: settingsView; SettingsView { w: root } }
  Component { id: pairView; PairView { w: root } }
  Component { id: grokView; GrokView { w: root } }
  Component { id: televideoView; TelevideoView { w: root } }
  Component { id: lightsView; LightsView { w: root } }
}
