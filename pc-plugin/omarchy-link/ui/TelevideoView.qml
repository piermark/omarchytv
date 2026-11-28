import QtQuick
import qs.Commons

// Televideo AI (TV App API v2.22): the TV's teletext pages, 101-899, that agents and this PC publish and the TV
// shows like the old Televideo. The screen below is drawn from the TV's own page (GET /v1/teletext/{n}); 100 is
// the index the TV makes. Publishing is PUT /v1/teletext/{n}: up to 22 lines of 40 characters, seven colours.
Column {
  id: v
  required property var w
  width: parent ? parent.width : 400
  spacing: Style.space(8)
  readonly property var list: (w.studio.teletext && w.studio.teletext.pages) || []
  readonly property var page: w.st.teletextPage
  readonly property string err: (w.studio.errors || {}).teletext || ""
  property string color: "white"
  readonly property var ttColors: ({ white: "#f2f2f2", red: "#ff4040", green: "#40ff60", yellow: "#ffe838",
                                      blue: "#4a7dff", magenta: "#ff4cf2", cyan: "#3ef4ff" })
  Component.onCompleted: w.session.tv("teletext.get", { page: 100 })

  function show(n) { w.session.tv("teletext.get", { page: Number(n) }) }
  function publish() {
    var n = Number(pageIn.text || v.freePage())
    if (!(n >= 101 && n <= 899) || !titleIn.text.trim() || !body.text.trim()) { w.toastMsg("Page 101-899, a title and some text"); return }
    w.session.tv("teletext.publish", { page: n, title: titleIn.text.trim(), text: body.text, color: v.color })
  }
  function freePage() {
    var used = {}
    for (var i = 0; i < v.list.length; i++) used[v.list[i].page] = true
    for (var n = 300; n < 900; n++) if (!used[n]) return String(n)
    return "301"
  }

  // ---- the TV's page, drawn as Televideo
  Rectangle {
    id: screen
    width: parent.width
    height: Math.round(width * 0.8)
    radius: Math.max(4, w.rad)
    color: "#000000"
    border.width: 1; border.color: w.alpha(w.fg, 0.25)
    clip: true
    readonly property real cell: (width - Style.space(20)) / 40
    readonly property real lh: (height - Style.space(16)) / 25
    Column {
      x: Style.space(10); y: Style.space(8)
      width: parent.width - Style.space(20)
      Row {   // the header row: page number, service name, clock
        height: screen.lh
        Text { width: screen.cell * 6; text: "P" + (v.page ? v.page.page : "100"); color: "#f2f2f2"; font.family: w.font; font.pixelSize: screen.lh * 0.82; font.bold: true }
        Text { width: screen.cell * 26; text: "OMARCHY TELEVIDEO"; color: v.ttColors.yellow; font.family: w.font; font.pixelSize: screen.lh * 0.82; font.bold: true }
        Text { width: screen.cell * 8; horizontalAlignment: Text.AlignRight; text: Qt.formatTime(new Date(), "hh:mm"); color: v.ttColors.yellow; font.family: w.font; font.pixelSize: screen.lh * 0.82 }
      }
      Rectangle {   // the title band, double height
        width: parent.width; height: screen.lh * 2
        color: "#0018a8"
        Text {
          anchors.verticalCenter: parent.verticalCenter; x: screen.cell
          text: v.page ? String(v.page.title).toUpperCase() : (v.err ? "NO SIGNAL" : "…")
          color: v.ttColors.cyan; font.family: w.font; font.pixelSize: screen.lh * 1.5; font.bold: true
        }
      }
      Item { width: 1; height: screen.lh * 0.5 }
      Repeater {
        model: v.page ? (v.page.lines || []).slice(0, 22) : []
        Text {
          required property var modelData
          height: screen.lh * 0.95
          width: parent.width
          text: String(modelData.text || "")
          color: v.ttColors[modelData.color] || "#f2f2f2"
          font.family: w.font; font.pixelSize: screen.lh * 0.82
          clip: true
        }
      }
      Text {
        visible: !v.page
        width: parent.width; wrapMode: Text.Wrap
        text: v.err ? v.err : "Loading the index…"
        color: v.err ? v.ttColors.red : "#f2f2f2"
        font.family: w.font; font.pixelSize: screen.lh * 0.82
      }
    }
    Row {   // Fastext: the four coloured keys under every Televideo page
      anchors.bottom: parent.bottom; anchors.bottomMargin: Style.space(5)
      x: Style.space(10)
      spacing: Style.space(6)
      Repeater {
        model: [["red", "INDEX", 100], ["green", v.list.length ? "P" + v.list[0].page : "", v.list.length ? v.list[0].page : 0],
                ["yellow", v.list.length > 1 ? "P" + v.list[1].page : "", v.list.length > 1 ? v.list[1].page : 0],
                ["cyan", v.list.length > 2 ? "P" + v.list[2].page : "", v.list.length > 2 ? v.list[2].page : 0]]
        Text {
          required property var modelData
          visible: modelData[1] !== ""
          text: modelData[1]
          color: v.ttColors[modelData[0]]
          font.family: w.font; font.pixelSize: screen.lh * 0.8; font.bold: true
          MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: v.show(modelData[2]) }
        }
      }
    }
  }

  // ---- go to a page, open Televideo on the TV
  Row {
    width: parent.width
    spacing: Style.space(5)
    Field { id: goIn; w: v.w; width: Style.space(70); placeholderText: "100"; inputMethodHints: Qt.ImhDigitsOnly; maximumLength: 3; onAccepted: if (goIn.text) v.show(goIn.text) }
    Act { w: v.w; width: Style.space(44); iconText: w.ic.chevronRight; tooltipText: "Show this page here"; enabled: /^[1-8]\d\d$/.test(goIn.text); onClicked: v.show(goIn.text) }
    Act {
      w: v.w; visible: w.androidTv
      width: parent.width - Style.space(70) - Style.space(44) - Style.space(44) - parent.spacing * 3
      iconText: w.ic.tv; text: "Open Televideo on TV"; tooltipText: "POST /v1/open teletext"
      onClicked: w.session.tv("open", { target: "teletext" })
    }
    Act { w: v.w; width: Style.space(44); iconText: w.ic.refresh; tooltipText: "Reload the page list"; onClicked: { w.session.studio(["teletext"]); v.show(v.page ? v.page.page : 100) } }
  }

  Card {
    w: v.w
    title: "PAGES"
    icon: w.ic.teletext
    badge: v.list.length ? String(v.list.length) + "/60" : ""
    Flow {
      width: parent.width
      spacing: Style.space(4)
      Chip { w: v.w; text: "100 index"; on: !!v.page && v.page.page === 100; clickable: true; onClicked: v.show(100) }
      Repeater {
        model: v.list.slice(0, 24)
        Chip { required property var modelData; w: v.w; text: modelData.page + " " + modelData.title; on: !!v.page && v.page.page === modelData.page; clickable: true; onClicked: v.show(modelData.page) }
      }
    }
    Text { visible: !v.list.length; width: parent.width; wrapMode: Text.Wrap; text: v.err || "No pages yet. Agents publish them (MCP tv_teletext_publish), and so can you, below."; color: v.err ? w.bad : w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
    Row {
      visible: !!v.page && v.page.page >= 101
      spacing: Style.space(5)
      Act { w: v.w; iconText: w.ic.textBox; text: "Edit"; onClicked: { pageIn.text = String(v.page.page); titleIn.text = v.page.title; body.text = (v.page.lines || []).map(function(l) { return l.text }).join("\n"); if (v.page.lines && v.page.lines.length) v.color = v.page.lines[0].color || "white" } }
      Act { w: v.w; iconText: w.ic.trash; text: "Remove " + (v.page ? v.page.page : ""); onClicked: { w.session.tv("teletext.remove", { page: v.page.page }); v.show(100) } }
    }
  }

  Card {
    w: v.w
    title: "PUBLISH A PAGE"
    icon: w.ic.upload
    Row {
      width: parent.width
      spacing: Style.space(5)
      Field { id: pageIn; w: v.w; width: Style.space(70); placeholderText: v.freePage(); maximumLength: 3; inputMethodHints: Qt.ImhDigitsOnly }
      Field { id: titleIn; w: v.w; width: parent.width - pageIn.width - parent.spacing; placeholderText: "Title (32 characters)"; maximumLength: 32 }
    }
    Rectangle {
      width: parent.width
      height: Style.space(96)
      radius: w.rad
      color: "#000000"
      border.width: 1; border.color: body.activeFocus ? w.accent : w.alpha(w.fg, 0.2)
      Flickable {
        id: bf
        anchors.fill: parent; anchors.margins: Style.space(6)
        contentHeight: body.paintedHeight
        clip: true
        TextEdit {
          id: body
          width: bf.width
          color: v.ttColors[v.color]
          font.family: w.font; font.pixelSize: Style.font.caption
          wrapMode: TextEdit.NoWrap
          selectByMouse: true
          onActiveFocusChanged: w.inputFocused = activeFocus
          Keys.onEscapePressed: function(e) { w.focusKeys(); e.accepted = true }
        }
        Text { visible: !body.text; text: "Up to 22 lines of 40 characters; longer lines wrap."; color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
      }
    }
    Item {
      width: parent.width; height: colours.height
      Row {
        id: colours
        spacing: Style.space(5)
        Repeater {
          model: ["white", "red", "green", "yellow", "blue", "magenta", "cyan"]
          Rectangle {
            required property string modelData
            width: Style.space(18); height: width; radius: width / 2
            color: v.ttColors[modelData]
            border.width: v.color === modelData ? 2 : 1
            border.color: v.color === modelData ? w.fg : w.alpha(w.fg, 0.3)
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: v.color = parent.modelData }
          }
        }
      }
      Text {
        anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
        readonly property int n: body.text ? body.text.split("\n").reduce(function(a, l) { return a + Math.max(1, Math.ceil(l.length / 40)) }, 0) : 0
        text: n + " / 22 lines"
        color: n > 22 ? w.bad : w.dim
        font.family: w.font; font.pixelSize: Style.font.caption
      }
    }
    Act { w: v.w; primary: true; width: parent.width; iconText: w.ic.upload; text: "Publish on page " + (pageIn.text || v.freePage()); enabled: !!titleIn.text.trim() && !!body.text.trim(); onClicked: v.publish() }
  }
}
