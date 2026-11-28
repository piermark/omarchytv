import QtQuick
import qs.Commons

// Every AI OmarchyTV works with, and what each one does on the TV today: the agent monitor (sessions on the TV),
// ask (the TV's "> ask" and this popup's Ask), AI credits, the GrokBot Office. Lit when it is set up on this PC.
// Only what the code really supports is listed; the rest is in docs/plugin-roadmap.md.
Card {
  id: m
  title: "YOUR AIS ON THE TV"
  icon: w.ic.brain
  readonly property var clis: (w.st.extras && w.st.extras.clis) || ({})
  readonly property var askKinds: ((w.st.assistant && w.st.assistant.providers) || []).map(function(p) { return String(p.type || "") })
  readonly property var creditNames: ((w.st.credits && w.st.credits.entries) || []).map(function(e) { return String(e.name || "").toLowerCase() })
  readonly property var monitored: (w.st.agents && w.st.agents.agents || []).map(function(a) { return String(a.id || "").split(":")[0] })
  // name, CLI that clis.detect knows, agent-monitor id, ask provider kinds, credits keyword, office
  readonly property var ais: [
    ["Claude", "claude", "claude-code", ["claude_code", "anthropic_api"], "claude", true],
    ["ChatGPT · Codex", "codex", "codex", ["codex", "openai_api"], "codex|openai|chatgpt", true],
    ["Grok", "grok", "grok", ["grok_cli", "xai_api"], "grok|xai", false],
    ["Grok Bot", "grok-bot", "grok-bot", ["grok_bot"], "", false],
    ["Hermes", "hermes", "hermes", ["hermes_cli"], "", true],
    ["Gemini", "gemini", "gemini", ["gemini_cli"], "", true],
    ["Ollama (local)", "ollama", "", ["ollama"], "", true],
    ["T3 Code", "", "t3-code", [], "", false],
    ["DeepSeek · OpenRouter", "", "", ["openai_compatible", "deepseek_api", "openrouter_api"], "deepseek|openrouter", false]]
  function hasAsk(kinds) { return kinds.some(function(k) { return m.askKinds.indexOf(k) >= 0 }) }
  function hasCredits(kw) { if (!kw) return false; var re = new RegExp(kw); return m.creditNames.some(function(n) { return re.test(n) }) }

  Repeater {
    model: m.ais
    Item {
      id: row
      required property var modelData
      readonly property bool here: (modelData[1] && !!m.clis[modelData[1]]) || m.hasAsk(modelData[3]) || m.hasCredits(modelData[4])
      width: parent.width
      height: Math.max(nm.implicitHeight, caps.height) + 2
      Row {
        id: nm
        anchors.verticalCenter: parent.verticalCenter
        spacing: Style.space(5)
        Rectangle { width: 7; height: 7; radius: 4; anchors.verticalCenter: parent.verticalCenter; color: row.here ? w.good : w.alpha(w.fg, 0.25) }
        Text { width: Style.space(118); text: row.modelData[0]; color: row.here ? w.fg : w.dim; elide: Text.ElideRight; font.family: w.font; font.pixelSize: Style.font.caption; font.bold: row.here }
      }
      Flow {
        id: caps
        x: Style.space(132); width: parent.width - x
        anchors.verticalCenter: parent.verticalCenter
        spacing: Style.space(3)
        Chip { w: m.w; visible: row.modelData[2] !== ""; text: "monitor"; on: w.monitorOn && m.monitored.indexOf(row.modelData[2]) >= 0; tint: w.monitorOn ? w.fg : w.dim }
        Chip { w: m.w; visible: row.modelData[3].length > 0; text: "ask"; on: m.hasAsk(row.modelData[3]) }
        Chip { w: m.w; visible: row.modelData[4] !== ""; text: "credits"; on: m.hasCredits(row.modelData[4]) }
        Chip { w: m.w; visible: row.modelData[5]; text: "office"; on: ((w.st.extras && w.st.extras.office) || []).some(function(b) { return b.provider === ({ claude: "claude", codex: "chatgpt" }[row.modelData[1]] || row.modelData[1]) }) }
      }
    }
  }
  Text { width: parent.width; wrapMode: Text.Wrap; text: "Lit: set up on this PC (ask) or seen now (monitor, credits, office). Nothing here sends a key to the TV: the TV only gets answers and numbers."; color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
}
