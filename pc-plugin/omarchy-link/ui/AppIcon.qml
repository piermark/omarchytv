import QtQuick
import qs.Commons

// An app's tile. The TV sends no icons (GET /v1/apps is {package, label}), so well-known apps get their
// Nerd Font mark and the rest a monogram, tinted from the theme.
Rectangle {
  id: t
  required property var w
  property string pkg: ""
  property string label: ""
  property real size: Style.space(44)
  property bool current: false
  readonly property string glyph: w.appGlyph(pkg, label)
  width: size; height: size
  radius: Math.max(w.rad, size * 0.22)
  gradient: Gradient {
    GradientStop { position: 0; color: w.alpha(w.tintFor(t.pkg || t.label), 0.42) }
    GradientStop { position: 1; color: w.alpha(w.tintFor(t.pkg || t.label), 0.14) }
  }
  border.width: current ? 2 : 1
  border.color: current ? w.accent : w.alpha(w.fg, 0.16)
  Text {
    anchors.centerIn: parent
    text: t.glyph !== "" ? t.glyph : String(t.label || t.pkg || "?").replace(/^[^A-Za-z0-9]+/, "").charAt(0).toUpperCase()
    color: w.fg
    font.family: w.font
    font.pixelSize: Math.round(t.size * (t.glyph !== "" ? 0.5 : 0.42))
    font.bold: t.glyph === ""
  }
}
