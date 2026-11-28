import QtQuick
import qs.Commons

// A two-way rocker like VOL or CH on a TV remote: the top half sends `upKey`, the bottom half `downKey`.
// Hidden unless the TV supports both keys. With `cap` set (CH: "tv:channels") it steps the TV's channel list
// instead of sending keys, and it is shown only while the TV lists that capability.
Item {
  id: r
  required property var w
  property string label: ""
  property string upKey: ""
  property string downKey: ""
  property string upIcon: "+"
  property string downIcon: "−"
  property string cap: ""
  visible: cap !== "" ? w.can(cap) : (w.can("key:" + upKey) && w.can("key:" + downKey))
  width: Style.space(42); height: Style.space(112)

  Rectangle {
    id: body
    anchors.fill: parent
    radius: width / 2
    opacity: w.connected ? 1 : 0.4
    gradient: Gradient {
      GradientStop { position: 0; color: w.alpha(w.fg, 0.14) }
      GradientStop { position: 0.5; color: w.alpha(w.fg, 0.07) }
      GradientStop { position: 1; color: w.alpha(w.fg, 0.12) }
    }
    border.width: 1
    border.color: w.alpha(w.fg, 0.18)
  }
  Repeater {
    model: [{ key: r.upKey, icon: r.upIcon, top: true }, { key: r.downKey, icon: r.downIcon, top: false }]
    Item {
      required property var modelData
      readonly property bool lit: w.flashKey === modelData.key || half.pressed
      x: 0; y: modelData.top ? 0 : r.height / 2
      width: r.width; height: r.height / 2
      Rectangle {
        anchors.centerIn: parent
        width: r.width - 8; height: width
        radius: width / 2
        color: w.alpha(w.accent, parent.lit ? 0.40 : (half.containsMouse ? 0.12 : 0))
        Behavior on color { ColorAnimation { duration: Style.duration(parent.lit ? 40 : 300) } }
      }
      Text {
        anchors.centerIn: parent
        text: modelData.icon
        color: parent.lit ? w.accent : w.fg
        font.family: w.font
        font.pixelSize: Style.font.heading
        font.bold: true
        scale: parent.lit ? 0.85 : 1
        Behavior on scale { NumberAnimation { duration: Style.duration(140) } }
      }
      MouseArea {
        id: half
        anchors.fill: parent
        hoverEnabled: true
        enabled: w.connected
        cursorShape: Qt.PointingHandCursor
        onClicked: r.cap === "tv:channels" ? w.session.channelStep(modelData.top ? 1 : -1) : w.sendKey(modelData.key)
      }
    }
  }
  Text {
    anchors.centerIn: parent
    text: r.label
    color: w.dim
    font.family: w.font
    font.pixelSize: Math.max(8, Style.font.caption - 1)
    font.bold: true
    font.letterSpacing: 1
  }
}
