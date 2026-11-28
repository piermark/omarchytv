import QtQuick
import qs.Commons

// The TV's own AI features (TV App API v2.22), driven from this PC: AI LIVE, the night shift, the morning briefing,
// debates, the Guide and skills; then Claude Code's approvals on the TV and the providers the TV asks.
// What only the TV may decide stays there: queue items, skill installs and a debate's winner are answered with
// the remote, so here they are shown, never answered.
Column {
  id: v
  required property var w
  width: parent ? parent.width : 400
  spacing: Style.space(8)
  readonly property var sd: w.studio
  readonly property var errs: sd.errors || ({})
  readonly property var live: sd.live || ({ agents: [], events: [] })
  readonly property var shift: sd.shift || ({ state: "none" })
  readonly property var brief: sd.briefing || ({ state: "none" })
  readonly property var progs: (sd.guide && sd.guide.programmes) || []
  readonly property var skills: sd.skills || ({ catalog: [], installed: {} })
  readonly property var deb: w.st.debate
  readonly property var ai: w.st.aiSettings || ({})
  function hm(ms) { return ms ? Qt.formatTime(new Date(Number(ms)), "hh:mm") : "" }
  function small(t, c) { return t }

  Text {
    visible: !sd.via
    width: parent.width; wrapMode: Text.Wrap
    text: "The TV's AI features need a paired Android TV, or the LG · Samsung bridge on."
    color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption
  }

  Card {
    w: v.w
    visible: !!sd.via
    title: "AI LIVE ON TV"
    icon: w.ic.pulseIcon
    glow: (v.live.agents || []).some(function(a) { return !!a.waiting })
    trailing: Row {
      spacing: Style.space(4)
      Chip { w: v.w; visible: v.sd.via === "bridge"; text: "via bridge"; icon: w.ic.lan }
      Chip { w: v.w; icon: w.ic.refresh; text: v.sd.at || "read"; clickable: true; onClicked: w.session.studio() }
    }
    Text { visible: !(v.live.agents || []).length; width: parent.width; wrapMode: Text.Wrap; text: v.errs.live || "No agent is on air. Agents say what they do with MCP tv_live_update; the TV's AI LIVE channel shows them."; color: v.errs.live ? w.bad : w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
    Repeater {
      model: (v.live.agents || []).slice(0, 5)
      Column {
        required property var modelData
        width: parent.width
        spacing: 2
        Item {
          width: parent.width; height: an.implicitHeight
          Text { id: an; text: (modelData.waiting ? "⚠ " : "● ") + modelData.agent; color: modelData.waiting ? w.accent : w.good; font.family: w.font; font.pixelSize: Style.font.caption; font.bold: true }
          Text { anchors.right: parent.right; text: modelData.progress >= 0 ? modelData.progress + "%" : v.hm(modelData.at); color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
        }
        Text { width: parent.width; text: modelData.waiting ? "asks on the TV: " + modelData.waiting.question : (modelData.text || ""); color: modelData.waiting ? w.accent : w.fg; elide: Text.ElideRight; font.family: w.font; font.pixelSize: Style.font.caption }
        Rectangle {
          visible: modelData.progress >= 0
          width: parent.width; height: 4; radius: 2; color: w.alpha(w.fg, 0.1)
          Rectangle { width: parent.width * Math.max(0.02, (modelData.progress || 0) / 100); height: 4; radius: 2; color: w.accent }
        }
      }
    }
    Flow {
      visible: w.androidTv
      width: parent.width
      spacing: Style.space(5)
      Act { w: v.w; iconText: w.ic.tv; text: "AI LIVE"; tooltipText: "Open the AI LIVE channel on the TV"; onClicked: w.session.tv("open", { target: "live" }) }
      Act { w: v.w; iconText: w.ic.history; text: "Replay"; tooltipText: "Open the replay of tonight's work"; onClicked: w.session.tv("open", { target: "replay" }) }
      Act { w: v.w; iconText: w.ic.puzzle; text: "Skills"; onClicked: w.session.tv("open", { target: "skill" }) }
    }
  }

  Card {
    w: v.w
    visible: !!sd.via
    title: "NIGHT SHIFT"
    icon: w.ic.night
    trailing: Chip { w: v.w; dot: true; tint: v.shift.state === "running" ? w.good : w.dim; text: v.shift.state || "none" }
    Text {
      width: parent.width; wrapMode: Text.Wrap
      text: v.shift.state === "running" ? "Until " + (typeof v.shift.until === "number" ? v.hm(v.shift.until) : (v.shift.until || "morning")) + " · " + (v.shift.tasks || []).length + " tasks"
            + (v.shift.counts ? " · " + (v.shift.counts.ok || 0) + " ok, " + (v.shift.counts.fail || 0) + " failed, " + (v.shift.counts.waiting || 0) + " waiting for you on the TV" : "")
        : v.shift.state === "ended" ? "Ended. The replay shows what happened." : "No shift. An agent starts one (MCP tv_shift_start) and works while the TV sleeps; queued risky steps wait for your answer on the TV."
      color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption
    }
    Act { w: v.w; visible: v.shift.state === "running"; iconText: w.ic.stop; text: "End the shift"; onClicked: w.session.tv("shift.end") }
  }

  Card {
    w: v.w
    visible: !!sd.via
    title: "MORNING BRIEFING"
    icon: w.ic.sunrise
    trailing: Chip { w: v.w; text: v.brief.state === "none" || !v.brief.state ? "none" : "ready" }
    Text {
      width: parent.width; wrapMode: Text.Wrap
      text: v.brief.state === "none" || !v.brief.state ? "No briefing yet. Agents leave one for the morning (MCP tv_briefing_set)."
        : (v.brief.title || "Briefing") + " · " + (v.brief.sections || []).map(function(s) { return s.title }).join(" · ")
      color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption
    }
    Act { w: v.w; visible: !!v.brief.state && v.brief.state !== "none"; iconText: w.ic.play; text: "Show it on AI LIVE"; onClicked: w.session.tv("briefing.show") }
  }

  Card {
    w: v.w
    visible: !!sd.via
    title: "DEBATE"
    icon: w.ic.chat
    trailing: Chip { w: v.w; visible: !!v.deb; icon: w.ic.refresh; text: v.deb ? v.deb.state || "open" : ""; clickable: true; onClicked: w.session.tv("debate.get", { id: v.deb.id }) }
    Text {
      width: parent.width; wrapMode: Text.Wrap
      text: v.deb ? "“" + (v.deb.topic || "") + "” · " + (v.deb.entries || []).length + " answers" + (v.deb.winner ? " · the TV picked " + (v.deb.winner.agent || v.deb.winner) : "")
        : "Ask your agents a question on AI LIVE: up to 4 answer (MCP tv_debate_post) and you pick the best one with the remote."
      color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption
    }
    Row {
      width: parent.width
      spacing: Style.space(5)
      Field { id: topic; w: v.w; width: parent.width - db.width - parent.spacing; placeholderText: "Tabs or spaces?"; maximumLength: 160; onAccepted: v.debate() }
      Act { id: db; w: v.w; primary: true; width: Style.space(56); iconText: w.ic.send; enabled: topic.text.trim() !== ""; onClicked: v.debate() }
    }
  }

  Card {
    w: v.w
    visible: !!sd.via
    title: "THE GUIDE"
    icon: w.ic.calendar
    badge: v.progs.length ? String(v.progs.length) : ""
    trailing: Chip { w: v.w; visible: w.androidTv; icon: w.ic.tv; text: "open"; clickable: true; onClicked: w.session.tv("open", { target: "guide" }) }
    Text { visible: !v.progs.length; width: parent.width; wrapMode: Text.Wrap; text: v.errs.guide || "Tonight's programme is empty: put a job on it, agents do the same."; color: v.errs.guide ? w.bad : w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
    Repeater {
      model: v.progs.slice(0, 6)
      Row {
        required property var modelData
        width: parent.width
        spacing: Style.space(6)
        Text { width: Style.space(40); text: v.hm(modelData.start); color: modelData.now === "on_air" ? w.accent : w.dim; font.family: w.font; font.pixelSize: Style.font.caption; font.bold: modelData.now === "on_air"; anchors.verticalCenter: parent.verticalCenter }
        Text { width: parent.width - Style.space(40) - stc.width - rm.width - parent.spacing * 3; text: modelData.title + (modelData.agent ? "  · " + modelData.agent : ""); color: w.fg; elide: Text.ElideRight; font.family: w.font; font.pixelSize: Style.font.caption; anchors.verticalCenter: parent.verticalCenter }
        Chip { id: stc; w: v.w; text: modelData.state === "next" ? (modelData.now === "on_air" ? "on air" : "next") : String(modelData.state).replace("_", " "); tint: modelData.state === "failed" ? w.bad : modelData.state === "done" ? w.good : w.fg; anchors.verticalCenter: parent.verticalCenter }
        Text { id: rm; text: w.ic.trash; color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption + 2; anchors.verticalCenter: parent.verticalCenter
          MouseArea { anchors.fill: parent; anchors.margins: -4; cursorShape: Qt.PointingHandCursor; onClicked: w.session.tv("guide.remove", { id: modelData.id }) } }
      }
    }
    Row {
      width: parent.width
      spacing: Style.space(5)
      Field { id: gTitle; w: v.w; width: parent.width - gAt.width - ga.width - parent.spacing * 2; placeholderText: "Nightly backup"; maximumLength: 60; onAccepted: v.addProg() }
      Field { id: gAt; w: v.w; width: Style.space(62); placeholderText: "23:30"; maximumLength: 5; onAccepted: v.addProg() }
      Act { id: ga; w: v.w; width: Style.space(40); iconText: w.ic.plus; enabled: gTitle.text.trim() !== "" && (gAt.text === "" || /^[0-2]\d:[0-5]\d$/.test(gAt.text)); onClicked: v.addProg() }
    }
  }

  Card {
    w: v.w
    visible: !!sd.via
    title: "SKILLS"
    icon: w.ic.puzzle
    Text { visible: !(v.skills.catalog || []).length; width: parent.width; text: v.errs.skills || "No skills offered."; color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
    Repeater {
      model: (v.skills.catalog || []).slice(0, 6)
      Row {
        required property var modelData
        readonly property bool inst: !!(v.skills.installed || {})[modelData.id]
        width: parent.width
        spacing: Style.space(6)
        Column {
          width: parent.width - sk.width - parent.spacing
          anchors.verticalCenter: parent.verticalCenter
          Text { width: parent.width; text: modelData.name + (inst ? "  ✓" : ""); color: w.fg; font.family: w.font; font.pixelSize: Style.font.caption; font.bold: true; elide: Text.ElideRight }
          Text { width: parent.width; text: modelData.description + " · " + (modelData.permissions || []).join(", "); color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption; elide: Text.ElideRight }
        }
        Act { id: sk; w: v.w; width: Style.space(84); iconText: inst ? w.ic.trash : w.ic.plus; text: inst ? "Remove" : "Install"
          tooltipText: inst ? "Removes its widgets and page" : "The TV shows it and its permissions: you say yes there"
          onClicked: w.session.tv(inst ? "skills.remove" : "skills.install", { id: modelData.id }) }
      }
    }
  }

  Card {
    w: v.w
    title: "CLAUDE CODE ON THE TV"
    icon: w.ic.shield
    Text { width: parent.width; wrapMode: Text.Wrap; text: "Claude Code asks the TV before its own permission prompt: Allow / Deny / On the PC with the remote; no answer means the usual prompt."; color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
    Flow {
      width: parent.width
      spacing: Style.space(4)
      Repeater {
        model: [["off", "off"], ["on", "on"], ["speak", "on, read aloud"]]
        Chip { required property var modelData; w: v.w; text: modelData[1]; on: (v.ai.tvApprovals || "off") === modelData[0] || (modelData[0] === "speak" && v.ai.tvApprovals === "on, read aloud"); clickable: true; onClicked: w.session.tool("approvals", { mode: modelData[0] }) }
      }
    }
    Flow {
      width: parent.width
      spacing: Style.space(5)
      Act { w: v.w; iconText: w.ic.robot; text: "Install agent hooks"; tooltipText: "omarchy-link agents hooks install: Claude Code / Codex report to the agent monitor at once"; onClicked: w.session.tool("hooks") }
      Act { w: v.w; iconText: w.ic.close; text: "Remove hooks"; onClicked: w.session.tool("hooks", { remove: true }) }
      Act { w: v.w; visible: w.paired; iconText: w.ic.brain; text: "Send AI list to TV"; tooltipText: "omarchy-link ai providers-push: the AIs the TV's ask can pick"; onClicked: w.session.tool("providers.push") }
    }
  }

  function debate() {
    var t = topic.text.trim()
    if (!t) return
    w.session.tv("debate.start", { topic: t })
    topic.text = ""
  }
  function addProg() {
    var t = gTitle.text.trim()
    if (!t) return
    w.session.tv("guide.add", gAt.text ? { title: t, start: gAt.text } : { title: t })
    gTitle.text = ""; gAt.text = ""
  }
}
