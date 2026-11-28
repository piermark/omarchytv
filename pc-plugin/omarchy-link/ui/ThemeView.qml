import QtQuick
import qs.Commons

// What a theme sync sends, drawn as the TV will wear it: this PC's wallpaper and Omarchy colours.
// Updates live when the theme or the background changes; "Sync now" runs the same push as sync-theme.
Column {
  id: v
  required property var w
  width: parent ? parent.width : 400
  spacing: Style.space(8)
  readonly property var tp: w.st.themePreview
  readonly property color tvBg: tp && tp.background ? tp.background : w.bg
  readonly property color tvFg: tp && tp.foreground ? tp.foreground : w.fg
  readonly property color tvAccent: tp ? tp.accent : w.accent
  readonly property color tvAccent2: tp ? tp.accent2 : w.accent2

  Item {   // the TV
    width: parent.width
    height: tv.height + stand.height + Style.space(4)
    Rectangle {
      id: tv
      width: parent.width; height: Math.round(width * 9 / 16)
      radius: Math.max(4, w.rad)
      color: "#050506"
      border.width: 1; border.color: w.alpha(w.fg, 0.25)
      Rectangle {
        id: screen
        anchors.fill: parent; anchors.margins: Style.space(5)
        radius: 2
        clip: true
        color: v.tvBg
        Image {
          anchors.fill: parent
          visible: !!(v.tp && v.tp.wallpaper)
          source: v.tp && v.tp.wallpaper ? "file://" + v.tp.wallpaper : ""
          sourceSize.width: 640
          fillMode: Image.PreserveAspectCrop
          asynchronous: true
          cache: false
        }
        Rectangle {   // launcher top bar in the theme's colours
          width: parent.width; height: Style.space(16)
          color: Qt.rgba(v.tvBg.r, v.tvBg.g, v.tvBg.b, 0.82)
          Text { x: 6; anchors.verticalCenter: parent.verticalCenter; text: "omarchy  1 2 3 4"; color: v.tvFg; font.family: w.font; font.pixelSize: 8 }
          Text { anchors.right: parent.right; anchors.rightMargin: 6; anchors.verticalCenter: parent.verticalCenter; text: Qt.formatTime(new Date(), "hh:mm"); color: v.tvFg; font.family: w.font; font.pixelSize: 8 }
        }
        Row {   // the dock: the TV's own first apps, in the theme's accent
          anchors.horizontalCenter: parent.horizontalCenter
          anchors.bottom: parent.bottom; anchors.bottomMargin: Style.space(10)
          spacing: Style.space(6)
          Repeater {
            model: Math.max(4, Math.min(6, (w.st.apps || []).length))
            Rectangle {
              required property int index
              readonly property var app: (w.st.apps || [])[index]
              width: Style.space(index === 0 ? 46 : 40); height: Math.round(width * 0.62)
              anchors.bottom: parent.bottom
              radius: 3
              color: Qt.rgba(v.tvBg.r, v.tvBg.g, v.tvBg.b, 0.88)
              border.width: index === 0 ? 2 : 1
              border.color: index === 0 ? v.tvAccent : Qt.rgba(v.tvAccent2.r, v.tvAccent2.g, v.tvAccent2.b, 0.5)
              Text {
                anchors.centerIn: parent
                text: parent.app ? (w.appGlyph(parent.app.package, parent.app.label) || String(parent.app.label || "?").charAt(0)) : ""
                color: parent.index === 0 ? v.tvAccent : v.tvFg
                font.family: w.font; font.pixelSize: 11
              }
            }
          }
        }
        Text {
          anchors.left: parent.left; anchors.leftMargin: 8
          anchors.bottom: parent.bottom; anchors.bottomMargin: Style.space(44)
          text: v.tp ? v.tp.name.replace(/-/g, " ") : "no Omarchy theme"
          color: v.tvFg
          style: Text.Raised; styleColor: Qt.rgba(0, 0, 0, 0.5)
          font.family: w.font; font.pixelSize: Style.font.heading; font.bold: true
        }
      }
    }
    Rectangle {
      id: stand
      anchors.top: tv.bottom
      anchors.horizontalCenter: parent.horizontalCenter
      width: Style.space(70); height: 5; radius: 2
      color: w.alpha(w.fg, 0.25)
    }
  }

  Row {
    visible: !!v.tp
    anchors.horizontalCenter: parent.horizontalCenter
    spacing: Style.space(5)
    Repeater {
      model: v.tp ? v.tp.swatches : []
      Rectangle {
        required property var modelData
        width: Style.space(20); height: width; radius: width / 2
        color: modelData.color
        border.width: 1; border.color: w.alpha(w.fg, 0.3)
        scale: sw.containsMouse ? 1.25 : 1
        Behavior on scale { NumberAnimation { duration: Style.duration(140) } }
        MouseArea { id: sw; anchors.fill: parent; hoverEnabled: true }
        ToolTipHint { w: v.w; text: modelData.key + "  " + modelData.color; show: sw.containsMouse }
      }
    }
  }

  Card {
    w: v.w
    Row {
      spacing: Style.space(6)
      Text {
        text: v.tp && v.tp.synced ? w.ic.checkCircle : w.ic.sync
        color: v.tp && v.tp.synced ? w.good : w.accent
        font.family: w.font; font.pixelSize: Style.font.title
        anchors.verticalCenter: parent.verticalCenter
      }
      Column {
        anchors.verticalCenter: parent.verticalCenter
        Text {
          text: !v.tp ? "This PC has no Omarchy theme: the TV keeps its own"
            : v.tp.synced ? "The TV wears " + v.tp.name
            : (w.st.lastSync ? "TV still on " + w.st.lastSync : "Not synced yet")
          color: w.fg; font.family: w.font; font.pixelSize: Style.font.bodySmall; font.bold: true
        }
        Text {
          text: !v.tp ? "" : !v.tp.themeSync ? "Automatic sync is off (themeSync in config.json)"
            : !v.tp.wallpaperSync ? "Colours only: wallpaperSync is off" : "Colours and 4K wallpaper follow every theme change"
          color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption
        }
      }
    }
    Row {
      width: parent.width
      spacing: Style.space(5)
      Act { w: v.w; primary: true; enabled: w.connected && !!v.tp; width: w.hasOmarchyTv ? (parent.width - parent.spacing) / 2 : parent.width; iconText: w.ic.palette; text: "Sync now"; tooltipText: "Colours + wallpaper  T"; onClicked: w.syncTheme() }
      Act { w: v.w; visible: w.hasOmarchyTv; enabled: !!(v.tp && v.tp.userTheme); width: (parent.width - parent.spacing) / 2; iconText: w.ic.swatch; text: "Add to TV themes"; tooltipText: enabled ? "omarchy-tv themes push: keep it in the TV's own theme list" : "Built-in theme: the TV has it already; only your own themes go to its list"; onClicked: w.run("themes:push") }
    }
    Act { w: v.w; visible: w.hasOmarchyTv; width: parent.width; iconText: w.ic.images; text: "Send all my themes to the TV"; onClicked: w.run("themes:push-all") }
  }
}
