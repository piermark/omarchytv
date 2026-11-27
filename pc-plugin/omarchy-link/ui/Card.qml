import QtQuick
import qs.Commons

// A section of the popup: a soft panel in the theme's foreground, with an optional title row.
Rectangle {
  id: card
  required property var w
  property string title: ""
  property string icon: ""
  property string badge: ""
  property bool glow: false
  default property alias body: inner.data
  property alias trailing: trail.data
  property real pad: Style.space(10)

  width: parent ? parent.width : 300
  implicitHeight: col.implicitHeight + pad * 2
  height: implicitHeight
  radius: w.rad
  color: w.alpha(w.fg, 0.045)
  border.width: 1
  border.color: glow ? w.alpha(w.accent, 0.55 + 0.25 * w.pulse) : w.alpha(w.fg, 0.10)
  Behavior on border.color { ColorAnimation { duration: Style.duration(240) } }

  Column {
    id: col
    x: card.pad; y: card.pad
    width: card.width - card.pad * 2
    spacing: Style.space(8)

    Item {
      visible: card.title !== ""
      width: parent.width
      height: Math.max(titleRow.implicitHeight, trail.childrenRect.height)
      Row {
        id: titleRow
        anchors.verticalCenter: parent.verticalCenter
        spacing: Style.space(6)
        Text {
          visible: card.icon !== ""
          text: card.icon
          color: w.accent
          font.family: w.font
          font.pixelSize: Style.font.body
          anchors.verticalCenter: parent.verticalCenter
        }
        Text {
          text: card.title
          color: w.dim
          font.family: w.font
          font.pixelSize: Style.font.caption
          font.bold: true
          font.letterSpacing: 1.2
          anchors.verticalCenter: parent.verticalCenter
        }
        Rectangle {
          visible: card.badge !== ""
          anchors.verticalCenter: parent.verticalCenter
          width: badgeText.implicitWidth + 10; height: badgeText.implicitHeight + 2
          radius: height / 2
          color: w.accent
          Text { id: badgeText; anchors.centerIn: parent; text: card.badge; color: w.onAccent; font.family: w.font; font.pixelSize: Style.font.caption; font.bold: true }
        }
      }
      Row { id: trail; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: Style.space(4) }
    }
    Column {
      id: inner
      width: parent.width
      spacing: Style.space(7)
    }
  }
}
