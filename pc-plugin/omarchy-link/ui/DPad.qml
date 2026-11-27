import QtQuick
import qs.Commons

// The ring of the remote. When the TV lists the arrow keys it is a real D-pad with OK (select).
// The OmarchyTV launcher does not offer arrows to other apps today, so then the same ring works like the
// Apple Remote's: up/down volume, left/right previous/next track, OK play/pause. Every press is a real key.
Item {
  id: pad
  required property var w
  property real size: Style.space(164)
  readonly property bool arrows: w.dpad
  readonly property var keys: arrows
    ? { up: "up", down: "down", left: "left", right: "right", ok: w.can("key:select") ? "select" : "play_pause" }
    : { up: "volume_up", down: "volume_down", left: "previous", right: "next", ok: "play_pause" }
  readonly property var icons: arrows
    ? { up: w.ic.chevronUp, down: w.ic.chevronDown, left: w.ic.chevronLeft, right: w.ic.chevronRight, ok: w.can("key:select") ? "OK" : w.ic.playPause }
    : { up: w.ic.volUp, down: w.ic.volDown, left: w.ic.prev, right: w.ic.next, ok: w.ic.playPause }
  width: size; height: size

  Rectangle {   // soft shadow under the ring
    anchors.centerIn: ring
    anchors.verticalCenterOffset: 3
    width: ring.width + 4; height: width; radius: width / 2
    color: Qt.rgba(0, 0, 0, 0.28)
  }
  Rectangle {
    id: ring
    anchors.fill: parent
    radius: width / 2
    opacity: w.connected ? 1 : 0.45
    gradient: Gradient {
      GradientStop { position: 0; color: w.alpha(w.fg, 0.17) }
      GradientStop { position: 1; color: w.alpha(w.fg, 0.05) }
    }
    border.width: 1
    border.color: w.alpha(w.fg, 0.20)
    Rectangle {   // the groove between ring and OK
      anchors.centerIn: parent
      width: parent.width * 0.50; height: width; radius: width / 2
      color: w.alpha(w.bg, 0.55)
    }
  }

  Repeater {
    model: [
      { dir: "up", x: 0.5, y: 0.15 }, { dir: "down", x: 0.5, y: 0.85 },
      { dir: "left", x: 0.15, y: 0.5 }, { dir: "right", x: 0.85, y: 0.5 }
    ]
    Item {
      id: sector
      required property var modelData
      readonly property string key: pad.keys[modelData.dir]
      readonly property bool lit: w.flashKey === key || hit.pressed
      width: pad.size * 0.30; height: width
      x: pad.size * modelData.x - width / 2
      y: pad.size * modelData.y - height / 2
      Rectangle {
        anchors.centerIn: parent
        width: parent.width; height: width; radius: width / 2
        color: w.alpha(w.accent, sector.lit ? 0.45 : (hit.containsMouse ? 0.14 : 0))
        Behavior on color { ColorAnimation { duration: Style.duration(sector.lit ? 40 : 320) } }
      }
      Text {
        anchors.centerIn: parent
        text: pad.icons[sector.modelData.dir]
        color: sector.lit ? w.accent : w.fg
        font.family: w.font
        font.pixelSize: Math.round(pad.size * 0.13)
        scale: sector.lit ? 0.82 : 1
        Behavior on scale { NumberAnimation { duration: Style.duration(150); easing.type: Easing.OutBack } }
      }
      MouseArea {
        id: hit
        anchors.fill: parent
        hoverEnabled: true
        enabled: w.connected
        cursorShape: Qt.PointingHandCursor
        onClicked: w.sendKey(sector.key)
      }
    }
  }

  Item {
    id: ok
    readonly property bool lit: w.flashKey === pad.keys.ok || okHit.pressed
    anchors.centerIn: parent
    width: pad.size * 0.40; height: width
    Rectangle {   // accent halo, breathing while the TV is live
      anchors.centerIn: parent
      width: parent.width + 12; height: width; radius: width / 2
      color: "transparent"
      border.width: 4
      border.color: w.accent
      opacity: ok.lit ? 0.75 : (w.connected ? 0.10 + 0.16 * w.pulse : 0)
    }
    Rectangle {
      anchors.fill: parent
      radius: width / 2
      scale: ok.lit ? 0.9 : (okHit.containsMouse ? 1.04 : 1)
      Behavior on scale { NumberAnimation { duration: Style.duration(160); easing.type: Easing.OutBack } }
      gradient: Gradient {
        GradientStop { position: 0; color: Qt.lighter(w.accent, 1.2) }
        GradientStop { position: 1; color: Qt.darker(w.accent, 1.35) }
      }
      opacity: w.connected ? 1 : 0.5
      Rectangle { x: parent.width * 0.2; y: 3; width: parent.width * 0.6; height: parent.height * 0.36; radius: height / 2; color: Qt.rgba(1, 1, 1, 0.18) }
      Text {
        anchors.centerIn: parent
        text: pad.icons.ok
        color: w.onAccent
        font.family: w.font
        font.pixelSize: Math.round(pad.size * (pad.icons.ok === "OK" ? 0.10 : 0.14))
        font.bold: true
      }
    }
    MouseArea {
      id: okHit
      anchors.fill: parent
      hoverEnabled: true
      enabled: w.connected
      cursorShape: Qt.PointingHandCursor
      onClicked: w.sendKey(pad.keys.ok)
    }
  }
}
