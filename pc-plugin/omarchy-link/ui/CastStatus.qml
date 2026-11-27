import QtQuick
import qs.Commons

// The last thing sent to the TV, as `omarchy-link cast` reports it line by line.
Row {
  id: s
  required property var w
  readonly property var c: w.st.cast
  visible: !!c
  spacing: Style.space(6)
  width: parent ? parent.width : 200
  Text {
    id: mark
    anchors.verticalCenter: parent.verticalCenter
    text: !s.c ? "" : s.c.state === "sending" ? w.ic.sync : s.c.state === "done" ? w.ic.check : w.ic.alert
    color: s.c && s.c.state === "error" ? w.bad : (s.c && s.c.state === "done" ? w.good : w.accent)
    font.family: w.font; font.pixelSize: Style.font.body
    RotationAnimation on rotation { from: 0; to: 360; duration: 1100; loops: Animation.Infinite; running: !!s.c && s.c.state === "sending" && w.open }
  }
  Column {
    width: parent.width - mark.width - parent.spacing
    Text {
      width: parent.width
      text: s.c ? s.c.label : ""
      color: w.fg; elide: Text.ElideMiddle
      font.family: w.font; font.pixelSize: Style.font.caption; font.bold: true
    }
    Text {
      width: parent.width
      text: s.c ? s.c.text : ""
      color: w.dim; elide: Text.ElideRight
      font.family: w.font; font.pixelSize: Style.font.caption
    }
  }
}
