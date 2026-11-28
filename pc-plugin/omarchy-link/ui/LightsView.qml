import QtQuick
import qs.Commons

// Ambilight and the room's lights, as the TV runs them. Ambilight's mode and brightness live in the TV's
// omarchytv.json (read with GET /v1/config, changed with the same read-modify-write PUT `omarchy-link tv restore`
// uses); the TV rebuilds its Home on the change and repaints its LEDs, a WLED / Hyperion strip and the lights hub
// in your Omarchy theme. Home Assistant goes through the TV (/v1/ha/*): the TV keeps its URL and token.
// Pairing a Hue Bridge or choosing the lights hub happens on the TV only (its private store, by design).
Column {
  id: v
  required property var w
  width: parent ? parent.width : 400
  spacing: Style.space(8)
  readonly property var lv: w.st.lights || ({})
  readonly property var amb: lv.ambilight
  readonly property var ha: lv.ha
  readonly property var errs: lv.errors || ({})
  readonly property var tvScenes: (w.studio.scenes && w.studio.scenes.scenes) || ({})
  property string mode: amb ? amb.mode : "off"
  property int bri: amb ? amb.brightness : 70
  onAmbChanged: if (amb) { mode = amb.mode; bri = amb.brightness }
  readonly property bool dirty: !!amb && (mode !== amb.mode || bri !== amb.brightness)
  readonly property var modes: [["off", "off"], ["theme", "theme colours"], ["hybrid", "theme + video"], ["video", "follow video"], ["cinema", "cinema (dim)"]]
  readonly property real glow: mode === "off" ? 0 : (mode === "cinema" ? Math.min(bri, 15) : bri) / 100
  readonly property color c1: mode === "cinema" ? w.accent2 : w.accent

  // ---- the TV with its bias light, in this theme, as the chosen mode paints it on Home
  Item {
    width: parent.width
    height: Math.round(width * 0.44)
    Repeater {   // the halo: soft layers of the accent behind the TV, brighter with the brightness
      model: 8
      Rectangle {
        required property int index
        x: tvBox.x - (8 - index) * Style.space(5); y: tvBox.y - (8 - index) * Style.space(4)
        width: tvBox.width + (8 - index) * Style.space(10); height: tvBox.height + (8 - index) * Style.space(8)
        radius: Style.space(6) + (8 - index) * Style.space(4)
        color: w.alpha(index % 2 ? w.accent2 : v.c1, v.glow * (0.18 + index * 0.05) * (0.8 + 0.2 * w.pulse))
        Behavior on color { ColorAnimation { duration: Style.duration(400) } }
      }
    }
    Rectangle {
      id: tvBox
      anchors.centerIn: parent
      width: parent.width * 0.56; height: width * 9 / 16
      radius: 4
      color: "#060607"
      border.width: 1; border.color: w.alpha(w.fg, 0.3)
      Rectangle {
        anchors.fill: parent; anchors.margins: 4; radius: 2
        gradient: Gradient {
          GradientStop { position: 0; color: w.alpha(v.c1, 0.35 + 0.4 * v.glow) }
          GradientStop { position: 1; color: w.alpha(w.accent2, 0.15) }
        }
        Text { anchors.centerIn: parent; text: v.mode === "off" ? "Ambilight off" : v.modes.filter(function(m) { return m[0] === v.mode })[0][1]; color: w.fg; font.family: w.font; font.pixelSize: Style.font.caption; font.bold: true }
      }
    }
  }

  Card {
    w: v.w
    title: "AMBILIGHT"
    icon: w.ic.ledStrip
    glow: v.dirty
    trailing: Row {
      spacing: Style.space(4)
      Chip { w: v.w; visible: !!v.amb && v.amb.philips; icon: w.ic.tv; text: "Philips LEDs" }
      Chip { w: v.w; visible: !!v.amb && v.amb.host; icon: w.ic.ledStrip; text: "LED strip" }
      Chip { w: v.w; icon: w.ic.refresh; text: "read"; clickable: true; onClicked: w.session.lights("refresh") }
    }
    Text { visible: !v.amb; width: parent.width; wrapMode: Text.Wrap; text: v.errs.ambilight || "Reading the TV…"; color: v.errs.ambilight ? w.bad : w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
    Flow {
      visible: !!v.amb
      width: parent.width
      spacing: Style.space(4)
      Repeater {
        model: v.modes
        Chip { required property var modelData; w: v.w; text: modelData[1]; on: v.mode === modelData[0]; clickable: true; onClicked: v.mode = modelData[0] }
      }
    }
    Item {   // brightness: drag or click
      visible: !!v.amb
      width: parent.width; height: Style.space(22)
      Text { id: bl; anchors.verticalCenter: parent.verticalCenter; text: w.ic.sun; color: w.dim; font.family: w.font; font.pixelSize: Style.font.body }
      Rectangle {
        id: track
        x: bl.width + Style.space(8); width: parent.width - x - pct.width - Style.space(8)
        anchors.verticalCenter: parent.verticalCenter
        height: 6; radius: 3
        color: w.alpha(w.fg, 0.12)
        opacity: v.mode === "off" ? 0.4 : 1
        Rectangle { width: parent.width * v.bri / 100; height: parent.height; radius: 3; gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: w.accent2 } GradientStop { position: 1; color: w.accent } } }
        Rectangle { x: parent.width * v.bri / 100 - width / 2; anchors.verticalCenter: parent.verticalCenter; width: 14; height: 14; radius: 7; color: w.fg; border.width: 2; border.color: w.accent }
        MouseArea {
          anchors.fill: parent; anchors.margins: -8
          cursorShape: Qt.PointingHandCursor
          function set(mx) { v.bri = Math.max(0, Math.min(100, Math.round((mx - 8) / track.width * 20) * 5)) }
          onPressed: function(m) { set(m.x) }
          onPositionChanged: function(m) { if (pressed) set(m.x) }
        }
      }
      Text { id: pct; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; text: v.bri + "%"; color: w.fg; font.family: w.font; font.pixelSize: Style.font.caption; font.bold: true }
    }
    Row {
      visible: !!v.amb
      width: parent.width
      spacing: Style.space(5)
      Act { w: v.w; primary: true; width: (parent.width - parent.spacing) * 0.6; enabled: v.dirty && w.connected; iconText: w.ic.check; text: "Apply on the TV"; tooltipText: "PUT /v1/config: the TV keeps everything else"; onClicked: w.session.lights("set", { mode: v.mode, brightness: v.bri }) }
      Act { w: v.w; width: (parent.width - parent.spacing) * 0.4; enabled: w.connected; iconText: w.ic.palette; text: "Sync theme"; tooltipText: "Send this theme: the lights wear its accent"; onClicked: w.syncTheme() }
    }
    Row {   // v2.23 the TV's lights hub: what it is, and paint it now (the TV's "Push" row)
      width: parent.width
      spacing: Style.space(8)
      visible: w.can("lights") && !!v.lv.hub
      Text { width: (parent.width - parent.spacing) * 0.6; anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight
             text: v.lv.hub ? (v.lv.hub.hub === "hue" ? "Philips Hue" : "Home Assistant") + " · " + v.lv.hub.status : ""
             color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
      Act { w: v.w; width: (parent.width - parent.spacing) * 0.4; enabled: w.connected; iconText: w.ic.bulbOn; text: "Paint now"; tooltipText: "POST /v1/lights/push: the lights wear the theme now"; onClicked: w.session.lights("push") }
    }
    Text {
      width: parent.width; wrapMode: Text.Wrap
      text: "Home is painted in your theme's accent; \"follow video\" hands the LEDs back to the TV's own Ambilight in apps; cinema is dim. Hue and Home Assistant lights follow in every mode but off. Which hub, the Hue Bridge and the LED strip address are set on the TV (Settings › Ambilight & Lights)."
      color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption
    }
  }

  Card {
    w: v.w
    title: "HOME ASSISTANT"
    icon: w.ic.homeAssistant
    trailing: Chip {
      w: v.w; dot: true
      tint: v.ha && v.ha.reachable ? w.good : v.ha && v.ha.configured ? w.warn : w.dim
      text: !v.ha ? (v.errs.ha ? "unavailable" : "…") : !v.ha.configured ? "not set up" : v.ha.reachable ? (v.ha.version || "online") : "unreachable"
    }
    Text {
      visible: !v.ha || !v.ha.configured
      width: parent.width; wrapMode: Text.Wrap
      text: v.errs.ha ? v.errs.ha : "Add Home Assistant on the TV (Settings › Ambilight & Lights › Home Assistant: URL and a long-lived token). The token stays on the TV; this PC only asks the TV."
      color: v.errs.ha ? w.bad : w.dim; font.family: w.font; font.pixelSize: Style.font.caption
    }
    Grid {
      visible: (v.lv.lights || []).length > 0
      width: parent.width
      columns: 2
      columnSpacing: Style.space(5); rowSpacing: Style.space(5)
      Repeater {
        model: (v.lv.lights || []).slice(0, 12)
        Rectangle {
          id: lt
          required property var modelData
          readonly property bool lit: modelData.state === "on"
          width: (parent.width - parent.columnSpacing) / 2; height: Style.space(34)
          radius: w.rad
          color: lit ? w.alpha(w.accent, 0.20 + 0.06 * w.pulse) : w.alpha(w.fg, 0.05)
          border.width: 1; border.color: lit ? w.accent : w.alpha(w.fg, 0.12)
          Behavior on color { ColorAnimation { duration: Style.duration(200) } }
          Row {
            anchors.verticalCenter: parent.verticalCenter; x: Style.space(8)
            spacing: Style.space(6)
            Text { text: lt.lit ? w.ic.bulbOn : w.ic.bulb; color: lt.lit ? w.accent : w.dim; font.family: w.font; font.pixelSize: Style.font.body; anchors.verticalCenter: parent.verticalCenter }
            Text { width: lt.width - Style.space(40); text: lt.modelData.name || lt.modelData.entity_id; color: w.fg; elide: Text.ElideRight; font.family: w.font; font.pixelSize: Style.font.caption; anchors.verticalCenter: parent.verticalCenter }
          }
          MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: w.session.lights("run", { entity_id: lt.modelData.entity_id }) }
          ToolTipHint { w: v.w; text: "Toggle " + lt.modelData.entity_id; show: false }
        }
      }
    }
    Flow {
      visible: (v.lv.scenes || []).length > 0
      width: parent.width
      spacing: Style.space(4)
      Repeater {
        model: (v.lv.scenes || []).slice(0, 12)
        Chip { required property var modelData; w: v.w; icon: w.ic.play; text: modelData.name || modelData.entity_id; clickable: true; onClicked: w.session.lights("run", { entity_id: modelData.entity_id }) }
      }
    }
  }

  Card {
    w: v.w
    title: "TV SCENES"
    icon: w.ic.movie
    Text {
      visible: Object.keys(v.tvScenes).length === 0
      width: parent.width; wrapMode: Text.Wrap
      text: (w.studio.errors || {}).scenes || "No saved scenes yet. Agents save them with MCP tv_scene_save, and the TV asks you first; a saved scene runs here in one click."
      color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption
    }
    Flow {
      width: parent.width
      spacing: Style.space(4)
      Repeater {
        model: Object.keys(v.tvScenes).slice(0, 16)
        Chip { required property string modelData; w: v.w; icon: w.ic.play; text: modelData + " · " + ((v.tvScenes[modelData].steps || []).length) + " steps"; clickable: true; onClicked: w.session.tv("scene.run", { name: modelData }) }
      }
    }
  }
}
