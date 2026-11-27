import QtQuick
import qs.Commons

// The TV's apps (GET /v1/apps) with a search, and OmarchyTV's own places (omarchy-link open …).
Column {
  id: v
  required property var w
  width: parent ? parent.width : 400
  spacing: Style.space(8)
  property bool showAll: false
  property int cursor: 0
  readonly property var all: w.st.apps || []
  readonly property string q: search.text.trim().toLowerCase()
  readonly property var shown: q !== "" ? all.filter(function(a) {
      return String(a.label || "").toLowerCase().indexOf(q) >= 0 || String(a.package || "").toLowerCase().indexOf(q) >= 0 })
    : (showAll ? all : all.slice(0, w.dockApps))
  onQChanged: cursor = 0

  Card {
    w: v.w
    title: "OMARCHYTV"
    icon: w.ic.tv
    Flow {
      width: parent.width
      spacing: Style.space(4)
      Repeater {
        model: [["home", w.ic.home, "Home"], ["cinemarchy", w.ic.movie, "Cinemarchy"], ["radiomarchy", w.ic.radio, "Radiomarchy"],
                ["arcade", w.ic.gamepad, "Arcade"], ["office", w.ic.office, "Office"]]
        Chip { required property var modelData; w: v.w; icon: modelData[1]; text: modelData[2]; clickable: w.connected; onClicked: w.run("open:" + modelData[0]) }
      }
    }
  }

  Field {
    id: search
    w: v.w
    width: parent.width
    placeholderText: w.ic.search + "  Search " + v.all.length + " apps"
    onAccepted: if (v.shown.length) v.launch(v.shown[Math.min(v.cursor, v.shown.length - 1)])
    Keys.onDownPressed: v.cursor = Math.min(v.shown.length - 1, v.cursor + 4)
    Keys.onUpPressed: v.cursor = Math.max(0, v.cursor - 4)
    Keys.onRightPressed: function(e) { if (cursorPosition === text.length) { v.cursor = Math.min(v.shown.length - 1, v.cursor + 1); e.accepted = true } else e.accepted = false }
    Keys.onLeftPressed: function(e) { if (cursorPosition === 0) { v.cursor = Math.max(0, v.cursor - 1); e.accepted = true } else e.accepted = false }
  }

  Grid {
    id: grid
    columns: 4
    width: parent.width
    spacing: Style.space(6)
    readonly property real cell: (width - spacing * (columns - 1)) / columns
    Repeater {
      model: v.shown
      Item {
        id: cellItem
        required property var modelData
        required property int index
        readonly property bool current: w.st.foreground && w.st.foreground.package === modelData.package
        readonly property bool cursorOn: index === v.cursor && search.activeFocus
        width: grid.cell; height: icon.height + name.implicitHeight + Style.space(10)
        Rectangle {
          anchors.fill: parent
          radius: w.rad
          color: hit.containsMouse || cellItem.cursorOn ? w.alpha(w.fg, 0.09) : "transparent"
          border.width: cellItem.cursorOn ? 1 : 0
          border.color: w.accent
        }
        AppIcon {
          id: icon
          w: v.w
          y: Style.space(4)
          anchors.horizontalCenter: parent.horizontalCenter
          size: Style.space(42)
          pkg: cellItem.modelData.package
          label: cellItem.modelData.label || cellItem.modelData.package
          current: cellItem.current
          scale: hit.pressed ? 0.9 : (hit.containsMouse ? 1.07 : 1)
          Behavior on scale { NumberAnimation { duration: Style.duration(160); easing.type: Easing.OutBack } }
        }
        Text {
          id: name
          anchors.top: icon.bottom; anchors.topMargin: 3
          width: parent.width - 4; x: 2
          horizontalAlignment: Text.AlignHCenter
          text: cellItem.modelData.label || cellItem.modelData.package
          color: cellItem.current ? w.accent : w.fg
          elide: Text.ElideRight
          font.family: w.font; font.pixelSize: Style.font.caption; font.bold: cellItem.current
        }
        MouseArea { id: hit; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: v.launch(cellItem.modelData) }
      }
    }
  }

  Text {
    visible: v.all.length === 0
    width: parent.width; wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter
    text: w.connected ? "The TV has not sent its apps yet." : "The TV sends its apps when it is on and connected."
    color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption
  }
  Text {
    visible: v.q !== "" && v.shown.length === 0 && v.all.length > 0
    width: parent.width; horizontalAlignment: Text.AlignHCenter
    text: "No app matches “" + search.text + "”"
    color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption
  }
  Act {
    w: v.w
    visible: v.q === "" && v.all.length > w.dockApps
    anchors.horizontalCenter: parent.horizontalCenter
    iconText: v.showAll ? w.ic.chevronUp : w.ic.chevronDown
    text: v.showAll ? "Fewer" : "All " + v.all.length + " apps"
    onClicked: v.showAll = !v.showAll
  }

  function launch(app) {
    if (!app) return
    w.session.launch(app.package)
    w.toastMsg("Opening " + (app.label || app.package))
    search.text = ""
    w.goTab("remote")
  }
  function typeInto(ch) { search.forceActiveFocus(); search.text += ch }
}
