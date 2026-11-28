import QtQuick
import qs.Commons

// v2.23 "Tell the TV": plain words ("metti Netflix e abbassa le luci", "volume up 3"), or the PC's AI when the words
// are not enough, become remote steps shown here first; Do it runs them. Omarchy's dictation types into the field,
// so it works by voice too. The macros row runs a saved plan in one click (Cinema, Night, …, and your own).
Card {
  id: c
  title: "TELL THE TV"
  icon: w.ic.robot
  readonly property var tell: w.st.tell
  readonly property var plan: (c.tell && c.tell.plan) || []
  Component.onCompleted: w.session.send({ op: "macros" })

  Flow {
    width: parent.width
    spacing: Style.space(4)
    Repeater {
      model: w.st.macros || []
      Chip {
        required property var modelData
        w: c.w; clickable: w.connected; icon: modelData.builtin ? w.ic.bulbOn : w.ic.robotHappy
        text: modelData.name
        onClicked: { w.session.send({ op: "macro", name: modelData.name }); w.toastMsg(modelData.name + ": " + modelData.plan.join(" · ")) }
      }
    }
  }
  Row {
    width: parent.width
    spacing: Style.space(5)
    Field {
      id: say
      w: c.w
      width: parent.width - go.width - ai.width - 2 * parent.spacing
      placeholderText: "Put on Netflix and dim the lights…"
      enabled: w.connected
      onAccepted: go.clicked()
    }
    Act { id: go; w: c.w; primary: true; width: Style.space(44); iconText: w.ic.send; tooltipText: "Plan it (plain words, then the PC's AI)"
          enabled: say.text.trim() !== "" && w.connected; onClicked: w.session.send({ op: "tell", text: say.text }) }
    Act { id: ai; w: c.w; width: Style.space(44); iconText: w.ic.brain; tooltipText: "Ask the PC's AI to plan it"
          enabled: say.text.trim() !== "" && w.connected; onClicked: w.session.send({ op: "tell", text: say.text, ai: true }) }
  }
  Column {
    width: parent.width
    spacing: Style.space(3)
    visible: !!c.tell
    Text {
      width: parent.width; wrapMode: Text.Wrap
      text: !c.tell ? "" : c.tell.busy ? "The AI is planning…" : c.tell.error ? c.tell.error
            : (c.tell.via === "ai" ? "The AI's plan:" : "Plan:")
      color: c.tell && c.tell.error ? w.bad : w.dim; font.family: w.font; font.pixelSize: Style.font.caption
    }
    Repeater {
      model: c.plan
      Text { required property var modelData; required property int index; width: parent.width; text: (index + 1) + ". " + modelData
             color: w.fg; font.family: w.font; font.pixelSize: Style.font.caption; elide: Text.ElideRight }
    }
    Row {
      spacing: Style.space(5)
      visible: c.plan.length > 0
      Act { w: c.w; primary: true; text: "Do it"; onClicked: { w.session.send({ op: "tell_run" }); say.text = "" } }
      Act { w: c.w; text: "Save as macro"; onClicked: w.session.send({ op: "macro_save", name: say.text.trim().slice(0, 24) || "My macro" }) }
      Act { w: c.w; text: "Cancel"; onClicked: w.session.send({ op: "tell_cancel" }) }
    }
  }
}
