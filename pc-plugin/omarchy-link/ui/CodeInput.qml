import QtQuick
import qs.Commons

// Six boxes for the code the TV shows. One hidden input holds the digits; the boxes draw them.
Item {
  id: c
  required property var w
  readonly property string value: input.text
  signal complete()
  width: boxes.width
  height: Style.space(46)
  function clear() { input.text = "" }
  function focusFirst() { input.forceActiveFocus() }

  TextInput {
    id: input
    width: 1; height: 1; opacity: 0
    maximumLength: 6
    inputMethodHints: Qt.ImhDigitsOnly
    validator: RegularExpressionValidator { regularExpression: /[0-9]{0,6}/ }
    onActiveFocusChanged: c.w.inputFocused = activeFocus
    onTextChanged: if (text.length === 6) c.complete()
    Keys.onEscapePressed: function(e) { c.w.focusKeys(); e.accepted = true }
  }
  Row {
    id: boxes
    spacing: Style.space(6)
    Repeater {
      model: 6
      Rectangle {
        required property int index
        readonly property bool filled: index < input.text.length
        readonly property bool here: input.activeFocus && index === Math.min(input.text.length, 5)
        width: Style.space(36); height: Style.space(46)
        radius: c.w.rad
        color: filled ? c.w.alpha(c.w.accent, 0.14) : c.w.alpha(c.w.fg, 0.05)
        border.width: here ? 2 : 1
        border.color: here ? c.w.accent : c.w.alpha(c.w.fg, filled ? 0.4 : 0.18)
        scale: filled ? 1 : 0.96
        Behavior on scale { NumberAnimation { duration: Style.duration(140); easing.type: Easing.OutBack } }
        Text {
          anchors.centerIn: parent
          text: parent.filled ? input.text.charAt(parent.index) : ""
          color: c.w.fg
          font.family: c.w.font; font.pixelSize: Style.font.display; font.bold: true
        }
        Rectangle {   // caret
          visible: parent.here && !parent.filled
          anchors.centerIn: parent
          width: 2; height: parent.height * 0.5
          color: c.w.accent
          opacity: c.w.pulse > 0.5 ? 1 : 0.2
        }
      }
    }
  }
  MouseArea { anchors.fill: parent; cursorShape: Qt.IBeamCursor; onClicked: input.forceActiveFocus() }
}
