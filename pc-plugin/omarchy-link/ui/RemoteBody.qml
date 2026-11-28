import QtQuick
import qs.Commons

// The remote itself: a tall rounded body in the theme's colours, with the keys the TV really takes.
// Missing on purpose: Power and Input (the launcher cannot press them), CH and the number pad (no such
// keys in the link protocol). The CH-shaped rocker skips tracks instead: next / previous are real keys.
Item {
  id: body
  required property var w
  width: Style.space(196)
  height: shell.height + 6

  Rectangle {   // drop shadow
    x: 3; y: 6
    width: shell.width; height: shell.height
    radius: shell.radius
    color: Qt.rgba(0, 0, 0, 0.30)
  }
  Rectangle {
    id: shell
    width: body.width
    height: content.implicitHeight + Style.space(36)
    radius: Style.space(40)
    gradient: Gradient {
      GradientStop { position: 0; color: Qt.lighter(w.bg, 1.55) }
      GradientStop { position: 0.55; color: Qt.lighter(w.bg, 1.25) }
      GradientStop { position: 1; color: Qt.darker(w.bg, 1.05) }
    }
    border.width: 1
    border.color: w.alpha(w.fg, 0.16)
    Rectangle {   // accent rim light along the top edge
      x: shell.radius * 0.6; y: 1
      width: shell.width - 2 * x; height: 2; radius: 1
      color: w.alpha(w.accent, 0.35 + 0.25 * w.pulse)
    }

    Column {
      id: content
      anchors.horizontalCenter: parent.horizontalCenter
      y: Style.space(16)
      spacing: Style.space(12)

      Row {   // IR window, brand, status LED
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: Style.space(8)
        Rectangle {
          id: led
          width: 7; height: 7; radius: 4
          anchors.verticalCenter: parent.verticalCenter
          color: w.flashKey !== "" ? w.accent : (w.connected ? w.good : w.alpha(w.fg, 0.3))
          Behavior on color { ColorAnimation { duration: Style.duration(90) } }
        }
        Text {
          text: "OMARCHYTV"
          color: w.alpha(w.fg, 0.55)
          font.family: w.font
          font.pixelSize: Math.max(8, Style.font.caption - 1)
          font.bold: true
          font.letterSpacing: 2.4
          anchors.verticalCenter: parent.verticalCenter
        }
      }

      Row {
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: Style.space(10)
        RemoteKey { w: body.w; key: "back"; icon: w.ic.back; label: "BACK"; tip: "Back  ⌫ / Esc" }
        RemoteKey { w: body.w; key: "home"; icon: w.ic.home; label: "HOME"; tip: "Home  H" }
        RemoteKey { w: body.w; icon: w.ic.apps; label: "APPS"; tip: "Apps on the TV  A"; onActivated: w.goTab("apps") }
        RemoteKey { w: body.w; icon: w.ic.mic; label: "ASK"; tip: "Ask the AI  /"; visible: w.assistantOn; onActivated: w.openAsk() }
      }

      Row {   // v2.23 the TV's own microphone, settings and blank screen: a second row, so seven keys fit the remote
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: Style.space(10)
        RemoteKey { w: body.w; icon: w.ic.mic; label: "MIC"; tip: "Speak to the TV: its own microphone, the words go to the ask"; visible: w.can("assistant:listen"); onActivated: w.session.listen() }
        RemoteKey { w: body.w; key: "settings"; icon: w.ic.cog; label: "SET"; tip: "The TV's settings" }
        RemoteKey { w: body.w; key: "sleep_lock"; icon: w.ic.sleep; label: "BLANK"; tip: "Blank the TV's screen (not standby: any key wakes it)" }
      }

      DPad { w: body.w; anchors.horizontalCenter: parent.horizontalCenter }

      Row {
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: w.can("tv:channels") ? Style.space(4) : Style.space(14)   // four columns with the CH rocker
        Rocker { w: body.w; label: "VOL"; upKey: "volume_up"; downKey: "volume_down" }
        Column {
          spacing: Style.space(8)
          anchors.verticalCenter: parent.verticalCenter
          RemoteKey { w: body.w; key: "mute"; icon: w.ic.mute; size: Style.space(32); tip: "Mute  M" }
          RemoteKey { w: body.w; key: "play_pause"; icon: w.ic.playPause; primary: true; size: Style.space(40); tip: "Play / pause  Space" }
        }
        Rocker { w: body.w; label: "TRK"; upKey: "next"; downKey: "previous"; upIcon: w.ic.next; downIcon: w.ic.prev }
        Rocker { w: body.w; label: "CH"; cap: "tv:channels"; upKey: "ch_up"; downKey: "ch_down" }   // the TV's tuner (TvContract)
      }

      Flow {   // v2.23 an LG / Samsung TV's own remote: the number keys, its input and info keys
        width: parent.width
        spacing: Style.space(6)
        visible: w.can("key:0")
        Repeater {
          model: ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"]
          RemoteKey { required property var modelData; w: body.w; key: modelData; label: modelData; size: Style.space(28); tip: "Channel " + modelData }
        }
        RemoteKey { w: body.w; key: "input"; icon: w.ic.lan; label: "INPUT"; size: Style.space(28); tip: "The TV's inputs (HDMI…)" }
        RemoteKey { w: body.w; key: "info"; icon: w.ic.tv; label: "INFO"; size: Style.space(28); tip: "What is on" }
      }

      Flow {   // the TV's HDMI and AV inputs (TV Input Framework): a click switches to it
        width: parent.width
        spacing: Style.space(6)
        visible: w.can("tv:inputs") && (w.st.inputs || []).length > 0
        Component.onCompleted: if (w.can("tv:inputs") && w.connected) w.session.inputs()
        Repeater {
          model: (w.st.inputs || []).filter(function (i) { return i.passthrough })
          Chip { required property var modelData; w: body.w; text: modelData.label || modelData.id; clickable: true; onClicked: w.session.input(modelData.id) }
        }
      }

      Row {
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: Style.space(10)
        RemoteKey { w: body.w; key: "rewind"; icon: w.ic.rewind; size: Style.space(30); tip: "Rewind  ," }
        RemoteKey { w: body.w; key: "stop"; icon: w.ic.stop; size: Style.space(30); tip: "Stop  S" }
        RemoteKey { w: body.w; key: "fast_forward"; icon: w.ic.ff; size: Style.space(30); tip: "Fast forward  ." }
      }
    }
  }
}
