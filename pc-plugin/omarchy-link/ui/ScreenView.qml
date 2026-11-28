import QtQuick
import qs.Commons

// The TV as a screen of this PC. Extend = `omarchy-tv screen extend MODE`: Hyprland gets a real headless
// output, streamed to the TV, and windows move to it like to any monitor. Mirror = `omarchy-link cast --screen`.
// Expect 0.3-1 s of latency (H.264 over the LAN): slides, dashboards and video, not games.
Column {
  id: v
  required property var w
  width: parent ? parent.width : 400
  spacing: Style.space(8)
  readonly property var ex: w.st.extend || ({ active: false })
  property string mode: "1920x1080@30"
  property string side: "right"
  property bool audio: false

  Card {
    w: v.w
    title: "SECOND MONITOR"
    icon: w.ic.monitorShare
    glow: v.ex.active
    trailing: Chip { w: v.w; dot: true; tint: v.ex.active ? w.good : w.dim; text: v.ex.active ? v.ex.output : "off" }

    Item {   // a little desk: the PC screen and the TV next to it, where Hyprland will put it
      width: parent.width
      height: Style.space(86)
      Rectangle {
        id: pcScreen
        width: Style.space(96); height: Style.space(58)
        x: v.side === "left" ? parent.width / 2 + 6 : v.side === "right" ? parent.width / 2 - width - 6 : (parent.width - width) / 2
        y: v.side === "above" ? parent.height - height : v.side === "below" ? 0 : (parent.height - height) / 2
        Behavior on x { NumberAnimation { duration: Style.duration(260); easing.type: Easing.OutCubic } }
        Behavior on y { NumberAnimation { duration: Style.duration(260); easing.type: Easing.OutCubic } }
        radius: 4
        color: w.alpha(w.fg, 0.08)
        border.width: 1; border.color: w.alpha(w.fg, 0.35)
        Text { anchors.centerIn: parent; text: w.ic.laptop + " PC"; color: w.fg; font.family: w.font; font.pixelSize: Style.font.caption }
      }
      Rectangle {
        width: Style.space(78); height: Style.space(44)
        x: v.side === "left" ? pcScreen.x - width - 8 : v.side === "right" ? pcScreen.x + pcScreen.width + 8 : (parent.width - width) / 2
        y: v.side === "above" ? 0 : v.side === "below" ? parent.height - height : (parent.height - height) / 2
        Behavior on x { NumberAnimation { duration: Style.duration(260); easing.type: Easing.OutCubic } }
        Behavior on y { NumberAnimation { duration: Style.duration(260); easing.type: Easing.OutCubic } }
        radius: 4
        color: w.alpha(w.accent, v.ex.active ? 0.30 : 0.10)
        border.width: v.ex.active ? 2 : 1; border.color: v.ex.active ? w.accent : w.alpha(w.accent, 0.5)
        Text { anchors.centerIn: parent; text: w.ic.tv + " TV"; color: w.fg; font.family: w.font; font.pixelSize: Style.font.caption; font.bold: true }
      }
    }

    Text { text: "Resolution"; color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
    Flow {
      width: parent.width; spacing: Style.space(4)
      Repeater {
        model: (v.ex.modes && v.ex.modes.length) ? v.ex.modes : ["1280x720@30", "1920x1080@30", "1920x1080@60", "2560x1440@30"]
        Chip { required property var modelData; w: v.w; text: modelData.replace("@", " · ") + " Hz"; clickable: !v.ex.active; on: v.mode === modelData; onClicked: v.mode = modelData }
      }
    }
    Text { text: "Position"; color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
    Flow {
      width: parent.width; spacing: Style.space(4)
      Repeater {
        model: [["left", "Left of PC"], ["right", "Right of PC"], ["above", "Above"], ["below", "Below"]]
        Chip {
          required property var modelData
          w: v.w; text: modelData[1]; clickable: true; on: v.side === modelData[0]
          onClicked: { v.side = modelData[0]; if (v.ex.active) w.op({ op: "extend", action: "side", side: modelData[0] }) }
        }
      }
      Chip { w: v.w; icon: w.ic.volUp; text: "PC sound too"; clickable: !v.ex.active; on: v.audio; onClicked: v.audio = !v.audio }
    }
    Row {
      width: parent.width
      spacing: Style.space(5)
      Act {
        w: v.w; primary: !v.ex.active
        width: (parent.width - parent.spacing) / 2
        enabled: w.hasOmarchyTv
        iconText: v.ex.active ? w.ic.stop : w.ic.monitorShare
        text: v.ex.active ? "Stop" : "Extend to TV"
        onClicked: w.op(v.ex.active ? { op: "extend", action: "stop" } : { op: "extend", action: "start", mode: v.mode, side: v.side, audio: v.audio })
      }
      Act {
        w: v.w
        width: (parent.width - parent.spacing) / 2
        enabled: v.ex.active
        iconText: w.ic.moveWindow
        text: "Move window here"
        tooltipText: "hyprctl dispatch movewindow mon:" + (v.ex.output || "TV")
        onClicked: w.op({ op: "extend", action: "move" })
      }
    }
    Text {
      width: parent.width; wrapMode: Text.Wrap
      text: !w.hasOmarchyTv ? "Needs omarchy-tv (the OmarchyTV PC tools) and Hyprland's headless outputs."
        : v.ex.active ? "Windows and workspaces move to it like to any monitor: the button above sends the focused one."
        : "A real Hyprland monitor streamed to the TV. ~0.3-1 s latency: slides, dashboards and video, not games."
      color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption
    }
  }

  Card {
    w: v.w
    title: "MIRROR THIS SCREEN"
    icon: w.ic.screenshot
    Text { width: parent.width; wrapMode: Text.Wrap; text: "Experimental: shows this screen on the TV as it is (omarchy-link cast --screen)."; color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
    Row {
      width: parent.width
      spacing: Style.space(5)
      Act { w: v.w; width: (parent.width - 2 * parent.spacing) / 3; iconText: w.ic.screenshot; text: "Mirror"; onClicked: w.run("screen:mirror") }
      Act { w: v.w; visible: w.hasOmarchyTv; width: (parent.width - 2 * parent.spacing) / 3; iconText: w.ic.volUp; text: "+ sound"; onClicked: w.run("screen:mirror-audio") }
      Act { w: v.w; width: (parent.width - 2 * parent.spacing) / 3; iconText: w.ic.stop; text: "Stop"; onClicked: w.hasOmarchyTv ? w.run("screen:stop") : w.session.castStop() }
    }
  }

  // v2.23 this PC's camera and microphone on the TV, in an OmarchyTV screen only: the TV asks every time and shows
  // a red badge while it runs. Meet or Zoom on the TV do not see it (no virtual camera there).
  Card {
    w: v.w
    visible: w.can("media:camera-in")
    title: "CAMERA ON THE TV"
    icon: w.ic.monitorShare
    Text {
      width: parent.width; wrapMode: Text.Wrap
      text: "Your webcam and microphone on the TV, for a call or to show something. The browser asks for the camera, the TV asks its owner."
      color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption
    }
    Row {
      spacing: Style.space(6)
      Act { w: v.w; primary: true; text: "Start"; onClicked: w.session.camera(false) }
      Act { w: v.w; text: "Hang up"; onClicked: w.session.camera(true) }
    }
  }
}
