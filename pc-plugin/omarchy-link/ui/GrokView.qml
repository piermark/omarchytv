import QtQuick
import qs.Commons

// Grok on OmarchyTV, from this PC: the Grok Bot desktop companion (@tcballard's Agent Desktop) that the TV's
// Grok Bot tile mirrors, asked from here with the same helper the TV uses; the Grok CLI as an agent on the TV;
// the GrokBot Office the TV shows; and X for the Living screensaver (its key is entered at the CLI only).
Column {
  id: v
  required property var w
  width: parent ? parent.width : 400
  spacing: Style.space(8)
  readonly property var gi: w.st.grokInfo
  readonly property var gb: w.st.grokbot
  readonly property var rep: w.st.grokReply
  readonly property var ex: w.st.extras || ({})
  readonly property var grokAgents: ((w.st.agents && w.st.agents.agents) || []).filter(function(a) { return /grok/i.test(String(a.agentName || a.id || "")) })
  property string bot: ""
  readonly property var avatarColors: ({ orange: "#ff8a3d", green: "#5fd38d", cyan: "#3ed6e6", blue: "#5a8dff", purple: "#a47dff", pink: "#ff6fb1", yellow: "#ffd24a", red: "#ff5a5a" })
  function ask() {
    var t = q.text.trim()
    if (!t) return
    w.session.grokbot("ask", v.bot ? { text: t, bot: v.bot } : { text: t })
    q.text = ""
  }

  Card {
    w: v.w
    title: "GROK BOT COMPANION"
    icon: w.ic.grok
    glow: !!(v.rep && v.rep.busy)
    trailing: Row {
      spacing: Style.space(4)
      Chip { w: v.w; visible: !!v.gi; dot: true; tint: v.gi && v.gi.mode !== "offline" ? w.good : w.dim; text: v.gi ? (v.gi.installed ? v.gi.mode + (v.gi.version ? " · v" + v.gi.version : "") : "not installed") : "…" }
      Chip { w: v.w; visible: !!(v.gi && v.gi.installed); icon: w.ic.sync; text: "sync roster"; clickable: true; onClicked: w.session.grokbot("sync") }
    }
    Row {   // who is on the desktop (and on the TV's tile) now
      visible: !!v.gb
      spacing: Style.space(10)
      Rectangle {
        width: Style.space(40); height: width; radius: width / 2
        color: v.gb && v.gb.fill ? v.gb.fill : w.accent
        border.width: 2; border.color: w.alpha(w.fg, 0.4 + 0.3 * w.pulse)
        Text { anchors.centerIn: parent; text: v.gb ? String(v.gb.shortName || v.gb.name || "?").charAt(0) : ""; color: "#101010"; font.family: w.font; font.pixelSize: Style.font.body; font.bold: true }
      }
      Column {
        anchors.verticalCenter: parent.verticalCenter
        Text { text: v.gb ? v.gb.name : ""; color: w.fg; font.family: w.font; font.pixelSize: Style.font.bodySmall; font.bold: true }
        Text { text: "on the desktop and the TV's Grok Bot tile"; color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
      }
    }
    Text {
      visible: !v.gi || !v.gi.installed
      width: parent.width; wrapMode: Text.Wrap
      text: "Install Agent Desktop (the Grok Bot desktop companion for Omarchy): the TV's Grok Bot tile then shows your bot and asks it, and so can this popup."
      color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption
    }
    Flow {
      visible: !!(v.gi && v.gi.roster && v.gi.roster.length)
      width: parent.width
      spacing: Style.space(4)
      Repeater {
        model: v.gi ? v.gi.roster : []
        Chip { required property var modelData; w: v.w; dot: true; tint: v.avatarColors[modelData.avatarColor] || w.accent; text: modelData.shortName || modelData.name; on: v.bot === modelData.id; clickable: true; onClicked: v.bot = v.bot === modelData.id ? "" : modelData.id }
      }
    }
    Row {
      visible: !!(v.gi && v.gi.installed)
      width: parent.width
      spacing: Style.space(5)
      Field { id: q; w: v.w; width: parent.width - qa.width - parent.spacing; placeholderText: "Ask your Grok Bot…"; maximumLength: 500; onAccepted: v.ask() }
      Act { id: qa; w: v.w; primary: true; width: Style.space(56); iconText: w.ic.send; busy: !!(v.rep && v.rep.busy); enabled: q.text.trim() !== "" && !(v.rep && v.rep.busy); onClicked: v.ask() }
    }
    Rectangle {
      visible: !!v.rep
      width: parent.width
      height: rc.implicitHeight + Style.space(12)
      radius: w.rad
      color: w.alpha(w.accent, 0.08)
      border.width: 1; border.color: w.alpha(w.accent, 0.3)
      Column {
        id: rc
        x: Style.space(6); y: Style.space(6)
        width: parent.width - Style.space(12)
        spacing: 3
        Text { width: parent.width; text: v.rep ? "› " + v.rep.question : ""; color: w.dim; elide: Text.ElideRight; font.family: w.font; font.pixelSize: Style.font.caption }
        Text {
          width: parent.width; wrapMode: Text.Wrap; maximumLineCount: 9; elide: Text.ElideRight
          text: !v.rep ? "" : v.rep.error ? v.rep.error : v.rep.busy ? "Thinking…" : (v.rep.bot ? v.rep.bot + ": " : "") + (v.rep.text || "")
          color: v.rep && v.rep.error ? w.bad : w.fg
          font.family: w.font; font.pixelSize: Style.font.caption
        }
        Chip { w: v.w; visible: !!(v.rep && !v.rep.busy && v.rep.text && v.rep.mode === "relay"); icon: w.ic.tv; text: "show on TV"; clickable: w.connected; onClicked: w.session.castText(v.rep.text.slice(0, 2000)) }
      }
    }
  }

  Card {
    w: v.w
    title: "GROK CLI ON THE TV"
    icon: w.ic.terminal
    trailing: Chip { w: v.w; text: w.monitorOn ? "monitor on" : "monitor off"; dot: true; tint: w.monitorOn ? w.good : w.dim; clickable: true; onClicked: w.session.setAgentMonitor(!w.monitorOn) }
    Text {
      visible: !v.grokAgents.length
      width: parent.width; wrapMode: Text.Wrap
      text: w.monitorOn ? "No Grok session in the last 30 minutes." : "Turn the agent monitor on: Grok CLI sessions (with Claude Code, Codex, Hermes…) show on the TV's agents pane."
      color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption
    }
    Repeater {
      model: v.grokAgents.slice(0, 4)
      Text { required property var modelData; width: parent.width; text: "● " + modelData.agentName + (modelData.project ? "  " + modelData.project : "") + "  · " + modelData.status; color: w.fg; elide: Text.ElideRight; font.family: w.font; font.pixelSize: Style.font.caption }
    }
  }

  Card {
    w: v.w
    title: "GROKBOT OFFICE"
    icon: w.ic.people
    trailing: Row {
      spacing: Style.space(4)
      Chip { w: v.w; visible: w.paired; icon: w.ic.tv; text: "open"; clickable: w.connected; onClicked: w.run("open:office") }
      Chip { w: v.w; visible: w.paired; icon: w.ic.upload; text: "push"; clickable: w.connected; onClicked: w.session.tool("office.push") }
    }
    Text { visible: !(v.ex.office || []).length; width: parent.width; wrapMode: Text.Wrap; text: "No bots hired. omarchy-link office hire adds Claude / ChatGPT bots; the TV's Office shows them at their desks with their weekly usage."; color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
    Flow {
      width: parent.width
      spacing: Style.space(4)
      Repeater {
        model: v.ex.office || []
        Chip { required property var modelData; w: v.w; icon: w.ic.robot; text: modelData.name + (modelData.role ? " · " + modelData.role : "") + " · " + modelData.provider }
      }
    }
  }

  Card {
    id: xc
    w: v.w
    title: "X ON THE LIVING SCREENSAVER"
    icon: w.ic.xLogo
    readonly property var xs: v.ex.x || ({ configured: false })
    trailing: Chip { w: v.w; dot: true; tint: xc.xs.configured ? w.good : w.dim; text: xc.xs.configured ? (xc.xs.username ? "@" + xc.xs.username : "set up") : "not set up" }
    Text {
      width: parent.width; wrapMode: Text.Wrap
      text: xc.xs.configured ? "Mentions on the TV's Living screensaver · $" + Number(xc.xs.spent || 0).toFixed(2) + " of $" + Number(xc.xs.limit || 1).toFixed(2) + " this month" + (xc.xs.enabled ? "" : " · paused")
        : "Mentions of you on the Living screensaver. The API key is typed once in a terminal (omarchy-link x setup), never here."
      color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption
    }
  }
}
