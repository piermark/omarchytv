pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

// One `omarchy-link session` per shell process, shared by every bar instance
// (one per monitor). It speaks JSON lines: state snapshots out, ops in.
Singleton {
  id: root

  property var state: ({ paired: false, connected: false, tv: null, foreground: null,
                         screensaver: false, homeVisible: false, capabilities: [], apps: [],
                         devices: [], discovering: false, pairing: false, error: "", lastSync: null,
                         nowPlaying: null, screen: null, devicesAt: null,
                         agents: { enabled: false, preview: false, agents: [] }, approvals: [],
                         aiSettings: null, credits: null, assistant: null, themePreview: null, bridge: null,
                         tools: null, radio: null, askReply: null, cast: null, grokbot: null, extend: null,
                         slides: null, music: null, listing: null, studio: null, teletextPage: null, debate: null, lights: null,
                         extras: null, grokReply: null, grokInfo: null, channels: null, inputs: null })
  property string lastLog: ""
  property bool running: proc.running
  // Popups that are open right now (one per monitor at most). While > 0 the session is asked every 15 s
  // for the popup-only views (now playing, agents, credits, theme preview); closed, it does none of that.
  property int watchers: 0

  signal toast(string message)

  readonly property string cliPath: decodeURIComponent(
    String(Qt.resolvedUrl("../bin/omarchy-link")).replace(/^file:\/\//, ""))

  function send(op) {
    if (!proc.running) return false
    proc.write(JSON.stringify(op) + "\n")
    return true
  }
  function key(name) { return send({ op: "key", key: name }) }
  function launch(pkg) { return send({ op: "launch", package: pkg }) }
  function discover() { return send({ op: "discover" }) }
  function pair(address, port, code) {
    return send({ op: "pair", address: String(address), port: Number(port || 47800), code: String(code) })
  }
  function unpair() { return send({ op: "unpair" }) }
  function syncTheme() { return send({ op: "sync" }) }
  function refresh() { return send({ op: "refresh" }) }
  function castClipboard() { return send({ op: "cast" }) }
  function castStop() { return send({ op: "cast_stop" }) }
  function castTarget(target) { return send({ op: "cast", target: String(target) }) }
  function castText(text) { return send({ op: "cast", text: String(text) }) }
  function castControl(action) { return send({ op: "cast_control", action: String(action) }) }
  function notifyTv(text) { return send({ op: "notify", text: String(text) }) }
  function watch() { return send({ op: "watch" }) }
  function setAgentMonitor(on) { return send({ op: "agents_monitor", on: !!on }) }
  function previewAgents() { return send({ op: "agents_preview" }) }
  function approve(token) { return send({ op: "agent_approve", token: String(token) }) }
  function refreshCredits(force) { return send({ op: "ai_refresh", force: !!force }) }
  function bridge(action) { return send({ op: "bridge", action: String(action || "status") }) }
  // A copied picture goes up as an image; anything else as `cast --clipboard` (text, link, path).
  function castClipboardImage() { return send({ op: "cast", clipboardImage: true }) }
  function ask(text) { return send({ op: "assistant_ask", text: String(text) }) }
  function run(action) { return send({ op: "run", action: String(action) }) }       // bar.ACTIONS ids only
  function extend(action, extra) { return send(Object.assign({ op: "extend", action: String(action) }, extra || {})) }
  function slides(action, extra) { return send(Object.assign({ op: "slides", action: String(action) }, extra || {})) }
  function music(action, extra) { return send(Object.assign({ op: "music", action: String(action) }, extra || {})) }

  // The TV's own AI features (Televideo, the Guide, AI LIVE, night shift, briefing, skills, scenes, agent pages):
  // only the calls bar.tv_call whitelists, signed to the paired TV or through the LG / Samsung bridge.
  function tv(call, args) { return send({ op: "tv", call: String(call), args: args || {} }) }
  function studio(reads) { return send(reads ? { op: "studio", reads: reads } : { op: "studio" }) }
  function lights(action, extra) { return send(Object.assign({ op: "lights", action: String(action || "refresh") }, extra || {})) }
  function tool(name, args) { return send({ op: "tool", tool: String(name), args: args || {} }) }   // bar.tool_argv only
  function grokbot(action, extra) { return send(Object.assign({ op: "grokbot", action: String(action || "refresh") }, extra || {})) }
  function camera(stop) { return send({ op: stop ? "camera_stop" : "camera" }) }
  // not "native": a reserved word for some Qt JavaScript parsers (Qt 6.4 refuses the whole file)
  function nativeRemote(action, kind, host) { return send({ op: "native", action: String(action || "status"), kind: String(kind || ""), host: String(host || "") }) }
  function typeText(mode, text) { return send({ op: "type", mode: String(mode), text: String(text) }) }
  // v2.23 the TV's own microphone, channels and inputs (shown only with tv:channels, tv:inputs, assistant:listen)
  function listen() { return send({ op: "listen" }) }
  function channelStep(step) { return send({ op: "channel", step: step > 0 ? 1 : -1 }) }
  function channelNumber(n) { return send({ op: "channel", number: String(n) }) }
  function inputs() { return send({ op: "inputs" }) }
  function input(id) { return send({ op: "input", id: String(id) }) }

  function can(cap) {
    var caps = state.capabilities || []
    return caps.indexOf(cap) >= 0
  }

  onWatchersChanged: if (watchers > 0) watch()

  Timer {
    interval: 15000
    repeat: true
    running: root.watchers > 0 && proc.running
    onTriggered: root.watch()
  }

  Process {
    id: proc
    command: [root.cliPath, "session"]
    stdinEnabled: true
    running: true

    stdout: SplitParser {
      onRead: function(line) {
        var msg
        try { msg = JSON.parse(String(line || "")) } catch (e) { return }
        if (msg.event === "state" && msg.state) root.state = msg.state
        else if (msg.event === "toast") root.toast(String(msg.message || ""))
        else if (msg.event === "log") root.lastLog = String(msg.message || "")
      }
    }
    stderr: SplitParser {
      onRead: function(line) { root.lastLog = String(line || "").trim() }
    }
    onExited: function() {
      var s = root.state
      s.connected = false
      root.state = s
      restart.restart()
    }
    onRunningChanged: if (running && root.watchers > 0) Qt.callLater(root.watch)
  }

  Timer {
    id: restart
    interval: 3000
    onTriggered: if (!proc.running) proc.running = true
  }
}
