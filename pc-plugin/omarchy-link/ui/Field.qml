import QtQuick
import qs.Commons
import qs.Ui

// A one-line input that tells the popup it has the keyboard (so remote shortcuts pause while typing).
TextField {
  id: f
  required property var w
  foreground: w.fg
  accent: w.accent
  font.family: w.font
  font.pixelSize: Style.font.bodySmall
  onActiveFocusChanged: w.inputFocused = activeFocus
  Keys.onEscapePressed: function(event) { w.focusKeys(); event.accepted = true }
}
