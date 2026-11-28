import QtQuick
import qs.Commons

// What the TV shows right now: the app (from Status), the song (GET /v1/state on launchers 2.21+),
// screensaver and screen state. The equaliser only moves when the TV says something is playing.
Rectangle {
  id: np
  required property var w
  readonly property var song: w.st.nowPlaying
  readonly property string pkg: w.st.foreground && w.st.foreground.package ? String(w.st.foreground.package) : ""
  width: parent ? parent.width : 200
  height: col.implicitHeight + Style.space(20)
  radius: w.rad
  clip: true
  gradient: Gradient {
    orientation: Gradient.Horizontal
    GradientStop { position: 0; color: w.alpha(w.accent, w.connected ? 0.30 : 0.08) }
    GradientStop { position: 1; color: w.alpha(w.accent2, w.connected ? 0.08 : 0.02) }
  }
  border.width: 1
  border.color: w.alpha(w.accent, w.connected ? 0.45 : 0.15)

  Rectangle {   // the glow behind the app tile, breathing while the TV is live
    x: -width * 0.3; y: -height * 0.3
    width: np.height * 1.4; height: width; radius: width / 2
    color: w.accent
    opacity: w.connected ? 0.10 + 0.10 * w.pulse : 0
  }

  Column {
    id: col
    x: Style.space(10); y: Style.space(10)
    width: np.width - Style.space(20)
    spacing: Style.space(6)
    Row {
      spacing: Style.space(10)
      width: parent.width
      AppIcon {
        id: tile
        w: np.w
        size: Style.space(46)
        pkg: np.pkg
        label: w.appLabel || "Home"
        current: w.connected
      }
      Column {
        width: parent.width - tile.width - parent.spacing
        anchors.verticalCenter: parent.verticalCenter
        spacing: 1
        Text {
          text: !w.paired ? "NOT PAIRED" : !w.connected ? "OFFLINE" : w.sleeping ? "SCREENSAVER"
            : w.st.screen === "off" ? "SCREEN OFF" : np.song ? "NOW PLAYING" : "ON TV NOW"
          color: w.accent
          font.family: w.font; font.pixelSize: Math.max(8, Style.font.caption - 1); font.bold: true; font.letterSpacing: 1.4
        }
        Text {
          width: parent.width
          text: np.song && np.song.title ? np.song.title : (w.appLabel || (w.connected ? "Home" : w.tvName))
          color: w.fg
          elide: Text.ElideRight
          font.family: w.font; font.pixelSize: Style.font.title; font.bold: true
        }
        Text {
          width: parent.width
          visible: text !== ""
          text: np.song ? [np.song.artist, w.appLabel].filter(function(x) { return !!x }).join(" · ")
            : (np.pkg && w.connected ? np.pkg : "")
          color: w.dim
          elide: Text.ElideRight
          font.family: w.font; font.pixelSize: Style.font.caption
        }
      }
    }
    Row {
      spacing: Style.space(5)
      Chip { w: np.w; dot: true; tint: w.connected ? w.good : w.dim; text: w.connected ? "live" : (w.paired ? "offline" : "not paired") }
      Chip { w: np.w; visible: w.sleeping; icon: w.ic.sleep; text: "screensaver" }
      Chip { w: np.w; visible: !!np.song; icon: w.ic.music; text: np.song && np.song.source ? np.song.source : "music" }
      Row {   // equaliser: only with a song the TV reported
        visible: !!np.song && w.connected
        spacing: 2
        height: Style.space(14)
        anchors.verticalCenter: parent.verticalCenter
        Repeater {
          model: 4
          Rectangle {
            required property int index
            width: 3
            radius: 1
            color: w.accent
            anchors.bottom: parent.bottom
            height: Style.space(4) + Style.space(10) * Math.abs(Math.sin(w.beat * (1.3 + index * 0.7) + index))
          }
        }
      }
    }
  }
}
