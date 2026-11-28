import QtQuick
import qs.Commons

// One key of the remote. With `key` set it sends that omarchy-link key, and it is hidden when the TV
// does not list "key:<name>" in its capabilities (nothing is faked). Without `key` it is an action button.
Item {
  id: k
  required property var w
  property string key: ""
  property string icon: ""
  property string label: ""
  property string tip: ""
  property real size: Style.space(36)
  property bool primary: false
  property real faceWidth: size
  signal activated()

  readonly property bool supported: key === "" || w.can("key:" + key)
  readonly property bool live: key === "" || w.connected
  readonly property bool lit: (key !== "" && w.flashKey === key) || ma.pressed

  visible: supported
  width: Math.max(faceWidth, labelText.visible ? labelText.implicitWidth : 0)
  height: size + (labelText.visible ? labelText.implicitHeight + 3 : 0)

  Rectangle {   // the glow a pressed key leaves for a moment
    anchors.centerIn: face
    width: face.width + 10; height: face.height + 10
    radius: height / 2
    color: "transparent"
    border.width: 3
    border.color: w.accent
    opacity: k.lit ? 0.6 : 0
    Behavior on opacity { NumberAnimation { duration: Style.duration(k.lit ? 50 : 420); easing.type: Easing.OutCubic } }
  }

  Rectangle {
    id: face
    anchors.horizontalCenter: parent.horizontalCenter
    width: k.faceWidth; height: k.size
    radius: height / 2
    opacity: k.live ? 1 : 0.38
    scale: k.lit ? 0.9 : (ma.containsMouse ? 1.04 : 1)
    Behavior on scale { NumberAnimation { duration: Style.duration(160); easing.type: Easing.OutBack } }
    gradient: Gradient {
      GradientStop { position: 0; color: k.primary ? Qt.lighter(w.accent, 1.18) : w.alpha(w.fg, ma.containsMouse ? 0.20 : 0.13) }
      GradientStop { position: 1; color: k.primary ? Qt.darker(w.accent, 1.3) : w.alpha(w.fg, ma.containsMouse ? 0.10 : 0.05) }
    }
    border.width: 1
    border.color: k.lit ? w.accent : w.alpha(w.fg, ma.containsMouse ? 0.38 : 0.18)
    Rectangle {   // top sheen: a moulded rubber key
      x: parent.width * 0.18; y: 2
      width: parent.width * 0.64; height: parent.height * 0.38
      radius: height / 2
      color: Qt.rgba(1, 1, 1, k.primary ? 0.16 : 0.06)
    }
    Text {
      anchors.centerIn: parent
      text: k.icon
      color: k.primary ? w.onAccent : (k.lit ? w.accent : w.fg)
      font.family: w.font
      font.pixelSize: Math.round(k.size * 0.44)
    }
  }
  Text {
    id: labelText
    visible: k.label !== ""
    anchors.top: face.bottom; anchors.topMargin: 3
    anchors.horizontalCenter: face.horizontalCenter
    text: k.label
    color: w.dim
    font.family: w.font
    font.pixelSize: Math.max(8, Style.font.caption - 1)
    font.letterSpacing: 0.8
  }
  MouseArea {
    id: ma
    anchors.fill: face
    hoverEnabled: true
    enabled: k.live
    cursorShape: Qt.PointingHandCursor
    onClicked: { if (k.key !== "") w.sendKey(k.key); k.activated() }
  }
  ToolTipHint { w: k.w; text: k.tip; show: ma.containsMouse && k.tip !== "" }
}
