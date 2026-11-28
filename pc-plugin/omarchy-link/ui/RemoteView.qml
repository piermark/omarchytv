import QtQuick
import qs.Commons

// The main view: the remote on the left; what is on the TV, sharing and the AI on the right.
Item {
  id: v
  required property var w
  width: parent ? parent.width : 400
  implicitHeight: Math.max(remote.height, side.implicitHeight)
  readonly property var agentsList: (w.st.agents && w.st.agents.agents) || []
  readonly property int busyAgents: agentsList.filter(function(a) { return a.status === "running" || a.status === "thinking" }).length
  function focusType() { typer.focusInput() }
  readonly property int waitingAgents: agentsList.filter(function(a) { return a.status === "waiting" || a.needsInput }).length

  RemoteBody { id: remote; w: v.w }

  Column {
    id: side
    x: remote.width + Style.space(12)
    width: v.width - x
    spacing: Style.space(8)

    NowPlaying { w: v.w }

    Card {
      w: v.w
      title: "SHARE TO TV"
      icon: w.ic.cast
      DropZone { w: v.w; compact: true; zoneHeight: Style.space(58) }
      Row {
        width: parent.width
        spacing: Style.space(5)
        Act { w: v.w; width: (parent.width - parent.spacing) / 2; iconText: w.ic.file; text: "File"; tooltipText: "Pick a file (omarchy-tv send --pick)"; visible: w.hasOmarchyTv; onClicked: w.pickFile() }
        Act { w: v.w; width: w.hasOmarchyTv ? (parent.width - parent.spacing) / 2 : parent.width; iconText: w.ic.clipboard; text: "Clipboard"; tooltipText: "The copied picture, link, path or text  C"; onClicked: w.castClipboard() }
      }
      CastStatus { w: v.w }
    }

    Card {
      w: v.w
      title: "AI ON TV"
      icon: w.ic.robot
      glow: (w.st.approvals || []).length > 0
      badge: (w.st.approvals || []).length > 0 ? String((w.st.approvals || []).length) : ""
      Repeater {
        model: (w.st.approvals || []).slice(0, 1)
        Column {
          required property var modelData
          width: parent.width
          spacing: Style.space(4)
          Text {
            width: parent.width
            text: modelData.agentName + " asks from the TV: “" + modelData.text + "”"
            color: w.fg; wrapMode: Text.Wrap; maximumLineCount: 3; elide: Text.ElideRight
            font.family: w.font; font.pixelSize: Style.font.caption
          }
          Act { w: v.w; primary: true; width: parent.width; iconText: w.ic.check; text: "Approve on this PC"; onClicked: w.session.approve(modelData.token) }
        }
      }
      Flow {
        width: parent.width
        spacing: Style.space(4)
        Chip { w: v.w; visible: w.monitorOn; dot: true; tint: v.waitingAgents ? w.accent : (v.busyAgents ? w.good : w.dim)
          text: v.agentsList.length ? (v.agentsList.length + " agent" + (v.agentsList.length > 1 ? "s" : "") + (v.waitingAgents ? " · " + v.waitingAgents + " waiting" : v.busyAgents ? " · working" : "")) : "no agents" }
        Chip { w: v.w; visible: !w.monitorOn; icon: w.ic.eyeOff; text: "monitor off"; clickable: true; onClicked: w.goTab("ai") }
        Chip { w: v.w; visible: !!w.st.grokbot; icon: w.ic.robotHappy; text: w.st.grokbot ? w.st.grokbot.shortName || w.st.grokbot.name : "" }
      }
      Row {
        width: parent.width
        spacing: Style.space(5)
        Act { w: v.w; visible: w.assistantOn; width: (parent.width - parent.spacing) / 2; iconText: w.ic.mic; text: "Ask"; tooltipText: "Ask the AIs the TV uses  /"; onClicked: w.openAsk() }
        Act { w: v.w; width: w.assistantOn ? (parent.width - parent.spacing) / 2 : parent.width; iconText: w.ic.credits; text: "Credits"; tooltipText: "Send AI credits to the TV (push-ai)"; onClicked: w.run("push-ai") }
      }
    }

    TellTv { w: v.w }   // v2.23 plain words or the AI -> remote steps, and one-click macros
    TypeOnTv { id: typer; w: v.w }
  }
}
