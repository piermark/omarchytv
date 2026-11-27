import QtQuick
import QtQuick.Shapes
import qs.Commons

// Drop photos, videos, music or a link here: each one goes through `omarchy-link cast <file|url>`.
Item {
  id: zone
  required property var w
  property real zoneHeight: Style.space(78)
  property bool compact: false
  width: parent ? parent.width : 200
  height: zoneHeight
  readonly property bool hot: drop.containsDrag || ma.containsMouse

  Rectangle {
    anchors.fill: parent
    radius: w.rad
    color: w.alpha(w.accent, drop.containsDrag ? 0.20 : (ma.containsMouse ? 0.08 : 0.03))
    Behavior on color { ColorAnimation { duration: Style.duration(160) } }
  }
  Shape {   // dashed border
    anchors.fill: parent
    ShapePath {
      strokeColor: zone.hot ? w.accent : w.alpha(w.fg, 0.28)
      strokeWidth: zone.hot ? 2 : 1
      strokeStyle: ShapePath.DashLine
      dashPattern: [4, 3]
      fillColor: "transparent"
      startX: 1; startY: 1
      PathLine { x: zone.width - 1; y: 1 }
      PathLine { x: zone.width - 1; y: zone.height - 1 }
      PathLine { x: 1; y: zone.height - 1 }
      PathLine { x: 1; y: 1 }
    }
  }
  Column {
    anchors.centerIn: parent
    spacing: 2
    scale: drop.containsDrag ? 1.06 : 1
    Behavior on scale { NumberAnimation { duration: Style.duration(180); easing.type: Easing.OutBack } }
    Text {
      anchors.horizontalCenter: parent.horizontalCenter
      text: w.ic.upload
      color: zone.hot ? w.accent : w.fg
      font.family: w.font
      font.pixelSize: zone.compact ? Style.font.heading : Style.font.display
    }
    Text {
      anchors.horizontalCenter: parent.horizontalCenter
      text: drop.containsDrag ? "Release to play on the TV" : (zone.compact ? "Drop to cast" : "Drop photos, videos, music or a link")
      color: w.fg
      font.family: w.font; font.pixelSize: zone.compact ? Style.font.caption : Style.font.bodySmall; font.bold: true
    }
    Text {
      visible: !zone.compact
      anchors.horizontalCenter: parent.horizontalCenter
      text: "or click to pick a file"
      color: w.dim
      font.family: w.font; font.pixelSize: Style.font.caption
    }
  }
  MouseArea {
    id: ma
    anchors.fill: parent
    hoverEnabled: true
    cursorShape: Qt.PointingHandCursor
    onClicked: w.pickFile()
  }
  DropArea {
    id: drop
    anchors.fill: parent
    onDropped: function(d) { w.castDropped(d) }
  }
}
