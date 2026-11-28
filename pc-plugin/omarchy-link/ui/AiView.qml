import QtQuick
import qs.Commons

// Every AI feature tied to OmarchyTV, as this PC really runs it: ask the same AIs the TV's "> ask" uses,
// approve instructions sent from the TV, the live agent monitor, AI credits and the Grok Bot companion.
Column {
  id: v
  required property var w
  width: parent ? parent.width : 400
  spacing: Style.space(8)
  readonly property var ai: w.st.aiSettings || ({})
  readonly property var ag: w.st.agents || ({ agents: [] })
  readonly property var asst: w.st.assistant || ({ providers: [], history: [] })
  readonly property var reply: w.st.askReply
  readonly property var credits: w.st.credits

  function focusAsk() { askInput.forceActiveFocus() }
  function statusColor(s) {
    return s === "waiting" ? w.accent : s === "running" || s === "thinking" ? w.good : s === "error" ? w.bad : w.dim
  }

  Card {
    w: v.w
    visible: w.assistantOn
    title: "ASK"
    icon: w.ic.mic
    trailing: Chip { w: v.w; visible: (v.asst.providers || []).length > 0; text: v.asst.default || ""; icon: w.ic.brain }
    Row {
      width: parent.width
      spacing: Style.space(5)
      Field {
        id: askInput
        w: v.w
        width: parent.width - askBtn.width - parent.spacing
        placeholderText: (v.asst.providers || []).length ? "Ask " + (v.asst.providers[0].name || "the AI") + "…" : "No AI signed in on this PC"
        enabled: (v.asst.providers || []).length > 0
        onAccepted: v.ask()
      }
      Act { id: askBtn; w: v.w; primary: true; width: Style.space(56); iconText: w.ic.send; busy: !!(v.reply && v.reply.busy); enabled: askInput.text.trim() !== ""; onClicked: v.ask() }
    }
    Rectangle {
      visible: !!v.reply
      width: parent.width
      height: replyCol.implicitHeight + Style.space(12)
      radius: w.rad
      color: w.alpha(w.accent, 0.08)
      border.width: 1; border.color: w.alpha(w.accent, 0.3)
      Column {
        id: replyCol
        x: Style.space(6); y: Style.space(6)
        width: parent.width - Style.space(12)
        spacing: 3
        Text { width: parent.width; text: v.reply ? "› " + v.reply.question : ""; color: w.dim; elide: Text.ElideRight; font.family: w.font; font.pixelSize: Style.font.caption }
        Text {
          width: parent.width
          text: !v.reply ? "" : v.reply.error ? v.reply.error : (v.reply.text || (v.reply.busy ? "Thinking…" : ""))
          color: v.reply && v.reply.error ? w.bad : w.fg
          wrapMode: Text.Wrap; maximumLineCount: 9; elide: Text.ElideRight
          font.family: w.font; font.pixelSize: Style.font.caption
        }
        Row {
          visible: !!(v.reply && !v.reply.busy && v.reply.text)
          spacing: Style.space(4)
          Chip { w: v.w; visible: !!(v.reply && v.reply.provider); text: v.reply && v.reply.provider ? v.reply.provider : "" }
          Chip { w: v.w; icon: w.ic.tv; text: "show on TV"; clickable: w.connected; onClicked: w.session.castText(v.reply.text.slice(0, 2000)) }
        }
      }
    }
  }

  AiMatrix { w: v.w }

  Card {
    w: v.w
    visible: (w.st.approvals || []).length > 0
    title: "WAITING FOR YOUR OK"
    icon: w.ic.shield
    glow: true
    badge: String((w.st.approvals || []).length)
    Repeater {
      model: w.st.approvals || []
      Row {
        required property var modelData
        width: parent.width
        spacing: Style.space(6)
        Column {
          width: parent.width - okBtn.width - parent.spacing
          anchors.verticalCenter: parent.verticalCenter
          Text { width: parent.width; text: modelData.agentName + (modelData.project ? " · " + modelData.project : ""); color: w.fg; font.family: w.font; font.pixelSize: Style.font.caption; font.bold: true; elide: Text.ElideRight }
          Text { width: parent.width; text: "“" + modelData.text + "” · " + (modelData.expiresIn > 90 ? Math.round(modelData.expiresIn / 60) + " min" : Math.max(0, modelData.expiresIn) + " s"); color: w.dim; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight; font.family: w.font; font.pixelSize: Style.font.caption }
        }
        Act { id: okBtn; w: v.w; primary: true; width: Style.space(76); iconText: w.ic.check; text: "Run it"; onClicked: w.session.approve(modelData.token) }
      }
    }
  }

  Card {
    w: v.w
    title: "AGENTS"
    icon: w.ic.robot
    trailing: Row {
      spacing: Style.space(4)
      Chip { w: v.w; visible: !v.ai.monitor; text: "preview"; clickable: true; onClicked: w.session.previewAgents() }
      Chip { w: v.w; text: v.ai.monitor ? "on" : "off"; on: !!v.ai.monitor; dot: true; tint: v.ai.monitor ? w.good : w.dim; clickable: true; onClicked: w.session.setAgentMonitor(!v.ai.monitor) }
    }
    Text {
      visible: (v.ag.agents || []).length === 0
      width: parent.width; wrapMode: Text.Wrap
      text: v.ai.monitor || v.ag.preview ? "No agent active in the last 30 minutes."
        : "Off: the TV shows nothing. Turn it on to show Claude Code, Codex, Grok, Hermes, Gemini and Grok Bot on the TV (read-only, local files only)."
      color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption
    }
    Repeater {
      model: (v.ag.agents || []).slice(0, 6)
      Row {
        required property var modelData
        width: parent.width
        spacing: Style.space(6)
        Rectangle {
          width: 8; height: 8; radius: 4
          anchors.verticalCenter: parent.verticalCenter
          color: v.statusColor(modelData.status)
          opacity: modelData.status === "waiting" ? 0.45 + 0.55 * w.pulse : 1
        }
        Column {
          width: parent.width - 14 - stat.width - 2 * parent.spacing
          Text {
            width: parent.width
            text: modelData.agentName + (modelData.project ? "  " + modelData.project : "")
            color: w.fg; elide: Text.ElideRight
            font.family: w.font; font.pixelSize: Style.font.caption; font.bold: true
          }
          Text {
            width: parent.width
            visible: text !== ""
            text: modelData.needsInput && modelData.question ? "⚠ " + modelData.question : (modelData.step || "")
            color: modelData.needsInput ? w.accent : w.dim; elide: Text.ElideRight
            font.family: w.font; font.pixelSize: Style.font.caption
          }
        }
        Text { id: stat; text: modelData.status; color: v.statusColor(modelData.status); font.family: w.font; font.pixelSize: Style.font.caption; anchors.verticalCenter: parent.verticalCenter }
      }
    }
    Flow {
      width: parent.width
      spacing: Style.space(4)
      Chip { w: v.w; icon: v.ai.controlFromTv ? w.ic.check : w.ic.close; text: "instructions from TV " + (v.ai.controlFromTv ? "on" : "off") }
      Chip { w: v.w; icon: v.ai.tvApprovals !== "off" ? w.ic.check : w.ic.close; text: "Claude approvals on TV " + (v.ai.tvApprovals || "off") }
      Chip { w: v.w; icon: v.ai.agentAlerts ? w.ic.check : w.ic.close; text: "alerts on TV" }
    }
  }

  Card {
    w: v.w
    title: "AI CREDITS"
    icon: w.ic.credits
    trailing: Row {
      spacing: Style.space(4)
      Chip { w: v.w; icon: w.ic.refresh; text: v.credits && v.credits.at ? v.credits.at : "load"; clickable: true; onClicked: w.session.refreshCredits(true) }
      Chip { w: v.w; icon: w.ic.tv; text: "send"; clickable: w.connected; onClicked: w.run("push-ai") }
    }
    Text {
      visible: !v.credits || (v.credits.entries || []).length === 0
      width: parent.width; wrapMode: Text.Wrap
      text: !v.credits ? "Loading…" : v.credits.off ? "Off (aiCredits in config.json)." : v.credits.error ? v.credits.error
        : "Nothing to show: mirror the bar's AI-usage widget with omarchy-link ai setup, or add providers to ai.json."
      color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption
    }
    Repeater {
      model: v.credits ? (v.credits.entries || []).slice(0, 6) : []
      Column {
        id: entryRow
        required property var modelData
        readonly property real frac: modelData.limit ? Math.max(0, Math.min(1, modelData.used / modelData.limit)) : (modelData.unit === "%" && modelData.used !== null ? Math.max(0, Math.min(1, modelData.used / 100)) : -1)
        width: parent.width
        spacing: 2
        Item {
          width: parent.width; height: nm.implicitHeight
          Text { id: nm; text: modelData.name; color: w.fg; font.family: w.font; font.pixelSize: Style.font.caption; font.bold: true; width: parent.width * 0.55; elide: Text.ElideRight }
          Text {
            anchors.right: parent.right
            text: modelData.error ? modelData.error : modelData.used === null ? "—"
              : (modelData.unit === "$" ? "$" + Number(modelData.used).toFixed(2) + (modelData.limit ? " / $" + Number(modelData.limit).toFixed(0) : "")
                 : Math.round(modelData.used) + (modelData.unit === "%" ? "%" : (modelData.limit ? " / " + Math.round(modelData.limit) : "") + " " + modelData.unit))
            color: modelData.error ? w.bad : w.dim
            font.family: w.font; font.pixelSize: Style.font.caption
          }
        }
        Rectangle {
          visible: entryRow.frac >= 0
          width: parent.width; height: 5; radius: 3
          color: w.alpha(w.fg, 0.10)
          Rectangle {
            width: parent.width * Math.max(0.02, entryRow.frac); height: parent.height; radius: 3
            color: entryRow.frac > 0.85 ? w.bad : entryRow.frac > 0.6 ? w.warn : w.accent
            Behavior on width { NumberAnimation { duration: Style.duration(500); easing.type: Easing.OutCubic } }
          }
        }
      }
    }
  }

  Card {
    w: v.w
    title: "VOICE ASSISTANT ON TV"
    icon: w.ic.voice
    trailing: Chip { w: v.w; dot: true; tint: v.asst.enabled ? w.good : w.dim; text: v.asst.enabled ? "on" : "off" }
    Text {
      width: parent.width; wrapMode: Text.Wrap
      text: v.asst.enabled ? "Say or type “> ask” on the TV: this PC answers with its signed-in AIs; nothing opens a port."
        : "Off (assistant in config.json)."
      color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption
    }
    Flow {
      width: parent.width
      spacing: Style.space(4)
      Repeater {
        model: v.asst.providers || []
        Chip { required property var modelData; w: v.w; text: modelData.name + (modelData.model ? " · " + modelData.model : ""); on: modelData.id === v.asst.default }
      }
    }
    Repeater {
      model: (v.asst.history || []).slice(0, 4)
      Row {
        required property var modelData
        width: parent.width
        spacing: Style.space(6)
        Text { text: modelData.at; color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
        Text { text: modelData.from === "pc" ? w.ic.laptop : w.ic.tv; color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
        Text { width: parent.width - Style.space(90); text: modelData.question; color: w.fg; elide: Text.ElideRight; font.family: w.font; font.pixelSize: Style.font.caption }
        Text { text: modelData.ok ? (modelData.provider || "") : (modelData.error || "failed"); color: modelData.ok ? w.dim : w.bad; font.family: w.font; font.pixelSize: Style.font.caption }
      }
    }
  }

  Card {
    w: v.w
    visible: !!w.st.grokbot
    title: "GROK BOT COMPANION"
    icon: w.ic.robotHappy
    Row {
      spacing: Style.space(8)
      Rectangle { width: Style.space(26); height: width; radius: width / 2; color: w.st.grokbot && w.st.grokbot.fill ? w.st.grokbot.fill : w.accent; anchors.verticalCenter: parent.verticalCenter }
      Column {
        anchors.verticalCenter: parent.verticalCenter
        Text { text: w.st.grokbot ? w.st.grokbot.name : ""; color: w.fg; font.family: w.font; font.pixelSize: Style.font.bodySmall; font.bold: true }
        Text { text: "On the TV's Grok Bot tile · " + (w.st.grokbot ? w.st.grokbot.mode : ""); color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
      }
    }
  }

  AiStudio { w: v.w }

  function ask() {
    var t = askInput.text.trim()
    if (!t) return
    w.op({ op: "assistant_ask", text: t })
    askInput.text = ""
  }
}
