import QtQuick
import qs.Commons

// PC-side tools the omarchy-link CLI has, one click each (bar.tool_argv: argv only, never a shell):
// spoken reminders, rooms on the TV Home, the TV's prompt, agent pages, desktop entries, backup and keep-alive.
Column {
  id: v
  required property var w
  width: parent ? parent.width : 400
  spacing: Style.space(8)
  readonly property var ex: w.st.extras || ({})
  readonly property var pages: (w.studio.pages && w.studio.pages.pages) || []

  Card {
    w: v.w
    title: "SPOKEN REMINDERS"
    icon: w.ic.alarm
    Row {
      width: parent.width
      spacing: Style.space(5)
      Field { id: rWhen; w: v.w; width: Style.space(62); placeholderText: "10m"; maximumLength: 6 }
      Field { id: rText; w: v.w; width: parent.width - rWhen.width - rGo.width - parent.spacing * 2; placeholderText: "Pizza in the oven"; maximumLength: 160; onAccepted: v.remind() }
      Act { id: rGo; w: v.w; width: Style.space(40); iconText: w.ic.plus; enabled: rWhen.text.trim() !== "" && rText.text.trim() !== ""; onClicked: v.remind() }
    }
    Text { width: parent.width; wrapMode: Text.Wrap; text: "90s, 10m, 1h30m or HH:MM. A systemd user timer: the TV says it out loud then; nothing keeps running meanwhile."; color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
    Repeater {
      model: v.ex.reminders || []
      Row {
        required property var modelData
        spacing: Style.space(6)
        Text { text: w.ic.timer + " " + modelData.id + "  " + (modelData.left || ""); color: w.fg; font.family: w.font; font.pixelSize: Style.font.caption; anchors.verticalCenter: parent.verticalCenter }
        Chip { w: v.w; icon: w.ic.close; text: "cancel"; clickable: true; onClicked: w.session.tool("remind.cancel", { id: modelData.id }) }
      }
    }
  }

  Card {
    w: v.w
    title: "ROOMS ON THE TV HOME"
    icon: w.ic.chat
    Row {
      width: parent.width
      spacing: Style.space(5)
      Field { id: room; w: v.w; width: Style.space(84); placeholderText: "hermes"; maximumLength: 24 }
      Field { id: msg; w: v.w; width: parent.width - room.width - mGo.width - parent.spacing * 2; placeholderText: "Backup done"; maximumLength: 300; onAccepted: v.post() }
      Act { id: mGo; w: v.w; width: Style.space(40); iconText: w.ic.send; enabled: room.text.trim() !== "" && msg.text.trim() !== ""; onClicked: v.post() }
    }
    Flow {
      width: parent.width
      spacing: Style.space(4)
      Repeater {
        model: v.ex.rooms || []
        Chip { required property var modelData; w: v.w; icon: w.ic.close; text: modelData.name + " · " + modelData.messages; clickable: true; onClicked: w.session.tool("room.clear", { room: modelData.name }) }
      }
    }
  }

  Card {
    w: v.w
    title: "TV PROMPT"
    icon: w.ic.terminal
    trailing: Chip { w: v.w; visible: !!v.ex.prompt; text: v.ex.prompt ? v.ex.prompt.user + (v.ex.prompt.host ? "@" + v.ex.prompt.host : "") : "" }
    Row {
      width: parent.width
      spacing: Style.space(5)
      Field { id: pu; w: v.w; width: (parent.width - pGo.width - pClr.width - parent.spacing * 3) / 2; placeholderText: "user"; maximumLength: 24 }
      Field { id: ph; w: v.w; width: pu.width; placeholderText: "host"; maximumLength: 32 }
      Act { id: pGo; w: v.w; width: Style.space(40); iconText: w.ic.check; enabled: pu.text.trim() !== ""; onClicked: { w.session.tool("prompt.set", { user: pu.text.trim(), host: ph.text.trim() }); pu.text = ""; ph.text = "" } }
      Act { id: pClr; w: v.w; width: Style.space(40); iconText: w.ic.close; enabled: !!v.ex.prompt; tooltipText: "omarchy-link prompt clear"; onClicked: w.session.tool("prompt.clear") }
    }
  }

  Card {
    w: v.w
    visible: w.androidTv
    title: "AGENT PAGES ON THE HOME"
    icon: w.ic.widgets
    Text { visible: !v.pages.length; width: parent.width; wrapMode: Text.Wrap; text: "No pages. Agents publish LAN dashboards as Home tiles (omarchy-link pages add ID NAME URL)."; color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
    Repeater {
      model: v.pages.slice(0, 8)
      Row {
        required property var modelData
        width: parent.width
        spacing: Style.space(5)
        Text { width: parent.width - Style.space(120); text: modelData.name + "  " + modelData.url; color: w.fg; elide: Text.ElideRight; font.family: w.font; font.pixelSize: Style.font.caption; anchors.verticalCenter: parent.verticalCenter }
        Chip { w: v.w; icon: w.ic.eye; text: "show"; clickable: true; onClicked: w.session.tv("pages.show", { id: modelData.id }) }
        Chip { w: v.w; icon: w.ic.trash; text: "remove"; clickable: true; onClicked: w.session.tv("pages.remove", { id: modelData.id }) }
      }
    }
  }

  Card {
    w: v.w
    title: "THIS PC"
    icon: w.ic.laptop
    Flow {
      width: parent.width
      spacing: Style.space(5)
      Act { w: v.w; iconText: w.ic.desktop; text: "App launcher entries"; tooltipText: "omarchy-link desktop: OmarchyTV in Walker / the app menu"; onClicked: w.session.tool("desktop") }
      Act { w: v.w; iconText: w.ic.close; text: "Remove entries"; onClicked: w.session.tool("desktop", { remove: true }) }
      Act { w: v.w; visible: w.paired; iconText: w.ic.save; text: "Back up TV settings"; tooltipText: "omarchy-link tv backup ~/omarchytv-backup.json (no secrets)"; onClicked: w.session.tool("backup") }
    }
    Row {
      visible: w.paired
      spacing: Style.space(4)
      Text { text: "Keep the link awake"; color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption; anchors.verticalCenter: parent.verticalCenter }
      Repeater {
        model: ["auto", "on", "off"]
        Chip { required property string modelData; w: v.w; text: modelData; clickable: w.connected; onClicked: w.session.tool("keepalive", { mode: modelData }) }
      }
    }
  }

  function remind() {
    if (!rWhen.text.trim() || !rText.text.trim()) return
    w.session.tool("remind", { when: rWhen.text.trim(), text: rText.text.trim() })
    rText.text = ""
  }
  function post() {
    if (!room.text.trim() || !msg.text.trim()) return
    w.session.tool("room.post", { room: room.text.trim(), text: msg.text.trim() })
    msg.text = ""
  }
}
