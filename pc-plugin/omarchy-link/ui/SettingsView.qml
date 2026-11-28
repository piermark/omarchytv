import QtQuick
import qs.Commons

// The TV, the switches the bar reads, keyboard shortcuts, and Forget TV (two steps).
Column {
  id: v
  required property var w
  width: parent ? parent.width : 400
  spacing: Style.space(8)
  property bool confirmForget: false
  readonly property var ai: w.st.aiSettings || ({})

  Card {
    w: v.w
    title: "TV"
    icon: w.ic.tv
    Repeater {
      model: [["Name", w.tvName], ["Address", w.st.tv ? w.st.tv.address + ":" + w.st.tv.port : "—"],
              ["Status", !w.connected ? "offline" : w.sleeping ? "screensaver" : "on"],
              ["Screen", w.st.screen || "—"], ["Apps", String((w.st.apps || []).length)],
              ["Features", String((w.st.capabilities || []).length) + " advertised"]]
      Row {
        required property var modelData
        width: parent.width
        Text { width: Style.space(80); text: modelData[0]; color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
        Text { width: parent.width - Style.space(80); text: modelData[1]; color: w.fg; elide: Text.ElideRight; font.family: w.font; font.pixelSize: Style.font.caption }
      }
    }
    Flow {
      width: parent.width
      spacing: Style.space(5)
      Act { w: v.w; iconText: w.ic.refresh; text: "Refresh"; onClicked: w.session.refresh() }
      Act { w: v.w; iconText: w.ic.widgets; text: "Push widgets"; tooltipText: "omarchy-link push-widgets"; onClicked: w.run("push-widgets") }
      Act { w: v.w; iconText: w.ic.close; text: "Close page"; tooltipText: "omarchy-link page --close"; onClicked: w.run("page:close") }
    }
  }

  Card {
    w: v.w
    title: "MESSAGE ON THE TV"
    icon: w.ic.bell
    Row {
      width: parent.width
      spacing: Style.space(5)
      Field { id: note; w: v.w; width: parent.width - nb.width - parent.spacing; placeholderText: "Shown as a notification on the TV"; onAccepted: v.notify() }
      Act { id: nb; w: v.w; primary: true; width: Style.space(56); iconText: w.ic.send; enabled: note.text.trim() !== "" && w.connected; onClicked: v.notify() }
    }
  }

  Card {
    w: v.w
    title: "WHAT THE BAR READS"
    icon: w.ic.cog
    Flow {
      width: parent.width
      spacing: Style.space(4)
      Chip { w: v.w; text: "theme sync " + (w.st.themePreview && !w.st.themePreview.themeSync ? "off" : "on") }
      Chip { w: v.w; text: "AI credits " + (v.ai.aiCredits === false ? "off" : "on") }
      Chip { w: v.w; text: "assistant " + (v.ai.assistant === false ? "off" : "on") }
      Chip { w: v.w; text: "agent monitor " + (v.ai.monitor ? "on" : "off") }
      Chip { w: v.w; text: "apps in grid " + w.dockApps }
      Chip { w: v.w; text: "label " + (w.showLabel ? "on" : "off") }
    }
    Text { width: parent.width; wrapMode: Text.Wrap; text: "Change them with omarchy-link config, or in the bar's widget settings (showLabel, appCount)."; color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
  }

  ToolsCards { w: v.w }

  Card {
    w: v.w
    title: "KEYBOARD"
    icon: w.ic.keyboard
    Grid {
      columns: 2
      columnSpacing: Style.space(10)
      rowSpacing: 2
      Repeater {
        model: ["arrows", w.dpad ? "D-pad" : "volume / tracks", "Enter", w.dpad && w.can("key:select") ? "OK" : "play / pause", "⌫ / Esc", "Back", "H", "Home", "B", "Back", "Space / P", "play / pause",
                "+ / −", "volume", "M", "mute", ", / .", "rewind / forward", "S", "stop", "A", "apps", "/", "ask",
                "T", "sync theme", "C", "send clipboard", "K", "type on TV", "L", "lights", "Tab / 1-9, 0", "sections", "Q", "close"]
        Text {
          required property var modelData
          required property int index
          text: modelData
          color: index % 2 === 0 ? w.accent : w.fg
          font.family: w.font; font.pixelSize: Style.font.caption; font.bold: index % 2 === 0
        }
      }
    }
  }

  Card {
    w: v.w
    title: "FORGET THIS TV"
    icon: w.ic.linkOff
    Text { width: parent.width; wrapMode: Text.Wrap; text: "Unpairs this PC. To use the TV again, pair it with a new code."; color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
    Row {
      spacing: Style.space(5)
      Act { w: v.w; visible: !v.confirmForget; iconText: w.ic.linkOff; text: "Forget TV…"; onClicked: v.confirmForget = true }
      Act { w: v.w; visible: v.confirmForget; primary: true; background: w.bad; iconText: w.ic.linkOff; text: "Yes, forget " + w.tvName; onClicked: { v.confirmForget = false; w.session.unpair() } }
      Act { w: v.w; visible: v.confirmForget; text: "Cancel"; onClicked: v.confirmForget = false }
    }
  }

  function notify() {
    var t = note.text.trim()
    if (!t) return
    w.session.notifyTv(t)
    note.text = ""
  }
}
