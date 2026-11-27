import QtQuick
import qs.Commons

// One place for everything that plays on the TV: files and links, local music, a photo slideshow,
// Cinemarchy and Radiomarchy. Each control runs the repo's own command (omarchy-link cast / radio / open,
// omarchy-tv send / handoff / pause / resume / stop / ls / iptv).
Column {
  id: v
  required property var w
  width: parent ? parent.width : 400
  spacing: Style.space(8)
  readonly property var music: w.st.music
  readonly property var slides: w.st.slides

  Card {
    w: v.w
    title: "SEND TO TV"
    icon: w.ic.cast
    DropZone { w: v.w }
    Row {
      width: parent.width
      spacing: Style.space(5)
      Act { w: v.w; visible: w.hasOmarchyTv; width: (parent.width - 2 * parent.spacing) / 3; iconText: w.ic.file; text: "Pick file"; onClicked: w.pickFile() }
      Act { w: v.w; width: (parent.width - (w.hasOmarchyTv ? 2 : 1) * parent.spacing) / (w.hasOmarchyTv ? 3 : 2); iconText: w.ic.clipboard; text: "Clipboard"; tooltipText: "A copied picture is sent as an image"; onClicked: w.castClipboard() }
      Act { w: v.w; width: (parent.width - (w.hasOmarchyTv ? 2 : 1) * parent.spacing) / (w.hasOmarchyTv ? 3 : 2); iconText: w.ic.stop; text: "Stop"; onClicked: w.session.castStop() }
    }
    Row {
      width: parent.width
      spacing: Style.space(5)
      Field {
        id: linkInput
        w: v.w
        width: parent.width - sendBtn.width - parent.spacing
        placeholderText: "Link, file path or a line of text"
        onAccepted: v.sendLink()
      }
      Act { id: sendBtn; w: v.w; primary: true; width: Style.space(64); iconText: w.ic.send; text: "Send"; enabled: linkInput.text.trim() !== ""; onClicked: v.sendLink() }
    }
    CastStatus { w: v.w }
    Row {
      visible: w.can("cast")
      spacing: Style.space(5)
      Text { text: "TV player"; color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption; anchors.verticalCenter: parent.verticalCenter; width: Style.space(70) }
      Act { w: v.w; width: Style.space(40); iconText: w.ic.play; tooltipText: "Play"; onClicked: w.session.castControl("play") }
      Act { w: v.w; width: Style.space(40); iconText: w.ic.pause; tooltipText: "Pause"; onClicked: w.session.castControl("pause") }
      Act { w: v.w; width: Style.space(40); iconText: w.ic.stop; tooltipText: "Stop"; onClicked: w.session.castStop() }
    }
  }

  Card {
    w: v.w
    title: "MUSIC FROM THIS PC"
    icon: w.ic.music
    Text {
      visible: !v.music
      width: parent.width
      text: "Plays a folder on the TV, track after track (OmarchyTV player). Volume is the remote's."
      color: w.dim; wrapMode: Text.Wrap
      font.family: w.font; font.pixelSize: Style.font.caption
    }
    Row {
      visible: !v.music
      width: parent.width
      spacing: Style.space(5)
      Field { id: musicDir; w: v.w; width: parent.width - playMusic.width - parent.spacing; text: "~/Music"; onAccepted: w.op({ op: "music", action: "start", folder: text }) }
      Act { id: playMusic; w: v.w; primary: true; width: Style.space(64); iconText: w.ic.play; text: "Play"; onClicked: w.op({ op: "music", action: "start", folder: musicDir.text }) }
    }
    Row {
      visible: !!v.music
      width: parent.width
      spacing: Style.space(8)
      AppIcon { id: disc; w: v.w; size: Style.space(40); label: v.music ? v.music.title : ""; pkg: "music" }
      Column {
        width: parent.width - disc.width - controls.width - 2 * parent.spacing
        anchors.verticalCenter: parent.verticalCenter
        Text { width: parent.width; text: v.music ? v.music.title : ""; color: w.fg; elide: Text.ElideRight; font.family: w.font; font.pixelSize: Style.font.bodySmall; font.bold: true }
        Text { width: parent.width; text: v.music ? ((v.music.album ? v.music.album + " · " : v.music.folder + " · ") + (v.music.index + 1) + "/" + v.music.count) : ""; color: w.dim; elide: Text.ElideRight; font.family: w.font; font.pixelSize: Style.font.caption }
      }
      Row {
        id: controls
        spacing: Style.space(3)
        anchors.verticalCenter: parent.verticalCenter
        Act { w: v.w; width: Style.space(32); iconText: w.ic.prev; onClicked: w.op({ op: "music", action: "prev" }) }
        Act { w: v.w; width: Style.space(32); iconText: w.ic.playPause; onClicked: w.sendKey("play_pause") }
        Act { w: v.w; width: Style.space(32); iconText: w.ic.next; onClicked: w.op({ op: "music", action: "next" }) }
        Act { w: v.w; width: Style.space(32); iconText: w.ic.stop; onClicked: w.op({ op: "music", action: "stop" }) }
      }
    }
  }

  Card {
    w: v.w
    title: "PHOTO SLIDESHOW"
    icon: w.ic.photos
    Row {
      visible: !v.slides
      width: parent.width
      spacing: Style.space(5)
      Field { id: photoDir; w: v.w; width: parent.width - startSlides.width - parent.spacing; text: "~/Pictures"; onAccepted: v.startSlides() }
      Act { id: startSlides; w: v.w; primary: true; width: Style.space(64); iconText: w.ic.play; text: "Show"; onClicked: v.startSlides() }
    }
    Row {
      visible: !!v.slides
      width: parent.width
      spacing: Style.space(5)
      Column {
        width: parent.width - slideCtl.width - parent.spacing
        anchors.verticalCenter: parent.verticalCenter
        Text { width: parent.width; text: v.slides ? v.slides.name : ""; color: w.fg; elide: Text.ElideMiddle; font.family: w.font; font.pixelSize: Style.font.bodySmall; font.bold: true }
        Text { width: parent.width; text: v.slides ? v.slides.folder + " · " + (v.slides.index + 1) + "/" + v.slides.count + (v.slides.auto ? " · every " + v.slides.seconds + " s" : "") : ""; color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
      }
      Row {
        id: slideCtl
        spacing: Style.space(3)
        Act { w: v.w; width: Style.space(32); iconText: w.ic.chevronLeft; onClicked: w.op({ op: "slides", action: "prev" }) }
        Act { w: v.w; width: Style.space(32); iconText: v.slides && v.slides.auto ? w.ic.pause : w.ic.timer; tooltipText: "Auto-advance"; selected: !!(v.slides && v.slides.auto); onClicked: w.op({ op: "slides", action: "auto", on: !(v.slides && v.slides.auto) }) }
        Act { w: v.w; width: Style.space(32); iconText: w.ic.chevronRight; onClicked: w.op({ op: "slides", action: "next" }) }
        Act { w: v.w; width: Style.space(32); iconText: w.ic.stop; onClicked: w.op({ op: "slides", action: "stop" }) }
      }
    }
  }

  Card {
    w: v.w
    title: "CINEMARCHY"
    icon: w.ic.movie
    Flow {
      width: parent.width
      spacing: Style.space(5)
      Act { w: v.w; iconText: w.ic.movie; text: "Open"; onClicked: w.run("open:cinemarchy") }
      Act { w: v.w; visible: w.hasOmarchyTv; iconText: w.ic.handoff; text: "Continue on TV"; tooltipText: "Hand the mpv you are watching over to the TV (omarchy-tv handoff)"; onClicked: w.run("handoff") }
      Act { w: v.w; visible: w.hasOmarchyTv; iconText: w.ic.list; text: "Library"; onClicked: w.run("cinemarchy:library") }
      Act { w: v.w; visible: w.hasOmarchyTv; iconText: w.ic.tvGuide; text: "IPTV"; onClicked: w.run("iptv:list") }
    }
    Row {
      visible: w.hasOmarchyTv
      spacing: Style.space(5)
      Text { text: "Playing"; color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption; width: Style.space(70); anchors.verticalCenter: parent.verticalCenter }
      Act { w: v.w; width: Style.space(40); iconText: w.ic.pause; tooltipText: "omarchy-tv pause"; onClicked: w.run("media:pause") }
      Act { w: v.w; width: Style.space(40); iconText: w.ic.play; tooltipText: "omarchy-tv resume"; onClicked: w.run("media:resume") }
      Act { w: v.w; width: Style.space(40); iconText: w.ic.stop; tooltipText: "omarchy-tv stop"; onClicked: w.run("media:stop") }
    }
    Column {
      readonly property var l: w.st.listing
      visible: !!l && (l.action === "cinemarchy:library" || l.action === "iptv:list")
      width: parent.width
      spacing: 1
      Repeater {
        model: parent.l ? parent.l.lines.slice(0, 8) : []
        Text { required property var modelData; width: parent.width; text: modelData; color: w.fg; elide: Text.ElideRight; font.family: w.font; font.pixelSize: Style.font.caption }
      }
    }
    Text { visible: !w.hasOmarchyTv; width: parent.width; wrapMode: Text.Wrap; text: "Handoff, library and IPTV need omarchy-tv (the OmarchyTV PC tools)."; color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
  }

  Card {
    w: v.w
    title: "RADIOMARCHY"
    icon: w.ic.radio
    Row {
      width: parent.width
      spacing: Style.space(4)
      Act { w: v.w; width: Style.space(56); iconText: w.ic.radio; text: "Open"; onClicked: w.run("open:radiomarchy") }
      Act { w: v.w; width: Style.space(32); iconText: w.ic.prev; onClicked: w.run("radio:previous") }
      Act { w: v.w; width: Style.space(32); iconText: w.ic.play; onClicked: w.run("radio:play") }
      Act { w: v.w; width: Style.space(32); iconText: w.ic.pause; onClicked: w.run("radio:pause") }
      Act { w: v.w; width: Style.space(32); iconText: w.ic.next; onClicked: w.run("radio:next") }
      Act { w: v.w; width: Style.space(32); iconText: w.ic.stop; onClicked: w.run("radio:stop") }
      Act { w: v.w; width: Style.space(32); iconText: w.ic.refresh; tooltipText: "What is playing"; onClicked: w.run("radio:now") }
    }
    Text {
      visible: !!w.st.radio
      width: parent.width
      text: w.st.radio ? w.st.radio.text : ""
      color: w.fg; elide: Text.ElideRight
      font.family: w.font; font.pixelSize: Style.font.caption
    }
  }

  function sendLink() {
    var t = linkInput.text.trim()
    if (!t) return
    if (/^(https?:\/\/|file:\/\/|~\/|\/)/.test(t)) w.session.castTarget(t)
    else w.session.castText(t)
    linkInput.text = ""
  }
  function startSlides() { w.op({ op: "slides", action: "start", folder: photoDir.text, auto: true, seconds: 8 }) }
}
