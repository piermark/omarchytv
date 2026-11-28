import QtQuick
import qs.Commons
import qs.Ui

// The popup's text button: the Omarchy kit Button in the theme, with a filled "primary" look.
Button {
  id: b
  required property var w
  property bool primary: false
  property bool busy: false
  foreground: primary ? w.onAccent : w.fg
  accent: w.accent
  background: primary ? w.accent : w.alpha(w.fg, 0.04)
  fontFamily: w.font
  fontSize: Style.font.bodySmall
  iconSize: Style.font.icon
  iconSpinning: busy
  bordered: !primary
  height: Style.space(30)
  opacity: enabled ? 1 : 0.45
}
