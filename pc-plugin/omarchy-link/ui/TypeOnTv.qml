import QtQuick
import qs.Commons

// "Type on TV": the PC keyboard's text reaches the TV the three ways the TV takes text today. The link protocol
// has keys (arrows, OK, media) but no letters, so typing into another app's text field on the TV is not possible:
// the text goes on screen as a card (cast --text), as a notification, or as a YouTube search.
Card {
  id: c
  title: "TYPE ON TV"
  icon: w.ic.keyboard
  property string mode: "text"
  readonly property var modes: w.can("key:text") ? [["field", w.ic.keyboard, "in the TV's field"]].concat(w.nativeMode ? [] : c.base) : c.base
  readonly property var base: [["text", w.ic.textBox, "on screen"], ["notify", w.ic.bell, "notification"], ["search", w.ic.youtube, "YouTube search"]]
  Component.onCompleted: if (w.nativeMode) c.mode = "field"
  function focusInput() { input.forceActiveFocus() }
  function send() {
    var t = input.text.trim()
    if (!t || !w.connected) return
    w.session.typeText(c.mode, t)
    input.text = ""
    if (c.mode === "field") return
    w.toastMsg(c.mode === "notify" ? "Sending the message…" : c.mode === "search" ? "Searching on the TV…" : "Showing it on the TV…")
  }
  Flow {
    width: parent.width
    spacing: Style.space(4)
    Repeater {
      model: c.modes
      Chip { required property var modelData; w: c.w; icon: modelData[1]; text: modelData[2]; on: c.mode === modelData[0]; clickable: true; onClicked: c.mode = modelData[0] }
    }
  }
  Row {
    width: parent.width
    spacing: Style.space(5)
    Field {
      id: input
      w: c.w
      width: parent.width - go.width - parent.spacing
      placeholderText: c.mode === "search" ? "Search YouTube on the TV" : c.mode === "notify" ? "A message on the TV" : "Text for the big screen  K"
      enabled: w.connected
      onAccepted: c.send()
    }
    Act { id: go; w: c.w; primary: true; width: Style.space(44); iconText: w.ic.send; enabled: input.text.trim() !== "" && w.connected; onClicked: c.send() }
  }
}
