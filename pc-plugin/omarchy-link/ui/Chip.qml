import QtQuick
import qs.Commons

// A small pill: status ("● live"), a choice (mode, side, folder) or a tag. Clickable when `clickable`.
Rectangle {
  id: c
  required property var w
  property string text: ""
  property string icon: ""
  property color tint: w.fg
  property bool on: false
  property bool clickable: false
  property bool dot: false
  signal clicked()
  implicitWidth: row.implicitWidth + Style.space(14)
  implicitHeight: Math.max(Style.space(20), row.implicitHeight + Style.space(6))
  width: implicitWidth; height: implicitHeight
  radius: height / 2
  color: on ? w.alpha(w.accent, 0.22) : (ma.containsMouse ? w.alpha(w.fg, 0.10) : w.alpha(tint, 0.08))
  border.width: 1
  border.color: on ? w.accent : w.alpha(tint, 0.22)
  Behavior on color { ColorAnimation { duration: Style.duration(140) } }
  Row {
    id: row
    anchors.centerIn: parent
    spacing: Style.space(4)
    Rectangle { visible: c.dot; width: 6; height: 6; radius: 3; color: c.tint; anchors.verticalCenter: parent.verticalCenter }
    Text { visible: c.icon !== ""; text: c.icon; color: c.on ? w.accent : c.tint; font.family: w.font; font.pixelSize: Style.font.caption + 1; anchors.verticalCenter: parent.verticalCenter }
    Text { visible: c.text !== ""; text: c.text; color: c.on ? w.fg : c.tint; font.family: w.font; font.pixelSize: Style.font.caption; font.bold: c.on; anchors.verticalCenter: parent.verticalCenter }
  }
  MouseArea { id: ma; anchors.fill: parent; enabled: c.clickable; hoverEnabled: c.clickable; cursorShape: c.clickable ? Qt.PointingHandCursor : Qt.ArrowCursor; onClicked: c.clicked() }
}
