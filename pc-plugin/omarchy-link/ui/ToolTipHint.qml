import QtQuick
import qs.Commons
import qs.Commons as Commons

// A tooltip in the theme's [tooltip] colours, drawn inside the popup.
Rectangle {
  id: t
  required property var w
  property string text: ""
  property bool show: false
  visible: opacity > 0
  opacity: show ? 1 : 0
  Behavior on opacity { NumberAnimation { duration: Style.duration(show ? 260 : 80) } }
  z: 50
  anchors.bottom: parent.top
  anchors.bottomMargin: 4
  anchors.horizontalCenter: parent.horizontalCenter
  width: label.implicitWidth + 12; height: label.implicitHeight + 6
  color: Commons.Color.tooltip.background
  border.width: 1
  border.color: Commons.Color.tooltip.border
  Text { id: label; anchors.centerIn: parent; text: t.text; color: Commons.Color.tooltip.text; font.family: t.w.font; font.pixelSize: Style.font.caption }
}
