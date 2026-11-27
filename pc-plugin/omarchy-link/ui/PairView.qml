import QtQuick
import qs.Commons

// No TV yet. Android / Google TV: OmarchyTV advertises itself (mDNS) and shows a 6-digit code.
// LG webOS / Samsung Tizen do not advertise anything, so they get the IP or the bridge (LgView).
Column {
  id: v
  required property var w
  width: parent ? parent.width : 400
  spacing: Style.space(10)
  property string segment: "android"
  property var target: null            // {name, address, port}
  property int cursor: 0
  readonly property var devices: w.st.devices || []
  readonly property bool scanning: !!w.st.discovering
  readonly property bool emptyResult: !scanning && !!w.st.devicesAt && devices.length === 0
  readonly property string err: w.st.error || ""

  function moveCursor(d) { if (devices.length) cursor = Math.max(0, Math.min(devices.length - 1, cursor + d)) }
  function activate() { if (target) submit(); else if (devices.length) choose(devices[cursor]) }
  function back() { if (target) { target = null; return true } return false }
  function choose(d) { target = d; code.clear(); Qt.callLater(code.focusFirst) }
  function manual() {
    var t = ip.text.trim()
    if (!t) { ip.forceActiveFocus(); return }
    var parts = t.split(":")
    choose({ name: parts[0], address: parts[0], port: parts.length > 1 ? Number(parts[1]) : 47800, manual: true })
  }
  function submit() {
    if (!target || code.value.length !== 6) return
    w.session.pair(target.address, target.port || 47800, code.value)
  }
  Connections {
    target: v.w
    function onPairedChanged() { if (v.w.paired) v.target = null }
  }

  Row {   // segments
    anchors.horizontalCenter: parent.horizontalCenter
    spacing: Style.space(4)
    Repeater {
      model: [["android", w.ic.android, "Android · Google TV"], ["lg", w.ic.lan, "LG · Samsung"]]
      Chip { required property var modelData; w: v.w; icon: modelData[1]; text: modelData[2]; on: v.segment === modelData[0]; clickable: true; onClicked: { v.segment = modelData[0]; v.target = null } }
    }
  }

  Loader {
    width: parent.width
    active: v.segment === "lg"
    visible: active
    sourceComponent: LgView { w: v.w }
  }

  Column {
    visible: v.segment === "android"
    width: parent.width
    spacing: Style.space(10)

    Item {   // hero: a radar while scanning
      width: parent.width
      height: Style.space(112)
      Repeater {
        model: 3
        Rectangle {
          required property int index
          readonly property real ph: ((w.beat * 0.6 + index / 3) % 1)
          anchors.centerIn: tvMark
          width: Style.space(40) + ph * Style.space(110); height: width; radius: width / 2
          color: "transparent"
          border.width: 2
          border.color: w.alpha(w.accent, (1 - ph) * 0.55)
          visible: v.scanning
        }
      }
      Text {
        id: tvMark
        anchors.horizontalCenter: parent.horizontalCenter
        y: Style.space(10)
        text: w.ic.tv
        color: w.accent
        font.family: w.font; font.pixelSize: Style.space(40)
        scale: 1 + 0.04 * w.pulse
      }
      Column {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: tvMark.bottom; anchors.topMargin: Style.space(4)
        Text {
          anchors.horizontalCenter: parent.horizontalCenter
          text: v.target ? "Code for " + v.target.name : "Connect your TV"
          color: w.fg; font.family: w.font; font.pixelSize: Style.font.heading; font.bold: true
        }
        Text {
          anchors.horizontalCenter: parent.horizontalCenter
          text: v.target ? "On the TV: OmarchyTV › Connect Omarchy Linux" : v.scanning ? "Looking for OmarchyTV on this network…" : "Open OmarchyTV on the TV, then pick it below"
          color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption
        }
      }
    }

    // ---- device cards
    Column {
      visible: !v.target
      width: parent.width
      spacing: Style.space(5)
      Repeater {
        model: v.devices
        Rectangle {
          id: dev
          required property var modelData
          required property int index
          readonly property bool sel: index === v.cursor
          width: parent.width; height: Style.space(46)
          radius: w.rad
          color: sel || dh.containsMouse ? w.alpha(w.accent, 0.14) : w.alpha(w.fg, 0.045)
          border.width: 1; border.color: sel ? w.accent : w.alpha(w.fg, 0.12)
          opacity: 0; Component.onCompleted: opacity = 1
          Behavior on opacity { NumberAnimation { duration: Style.duration(240) } }
          Row {
            x: Style.space(10); anchors.verticalCenter: parent.verticalCenter
            spacing: Style.space(10)
            Text { text: w.ic.tv; color: w.accent; font.family: w.font; font.pixelSize: Style.font.display; anchors.verticalCenter: parent.verticalCenter }
            Column {
              anchors.verticalCenter: parent.verticalCenter
              Text { text: dev.modelData.name || dev.modelData.address; color: w.fg; font.family: w.font; font.pixelSize: Style.font.bodySmall; font.bold: true }
              Text { text: dev.modelData.address + ":" + (dev.modelData.port || 47800); color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
            }
          }
          Text { anchors.right: parent.right; anchors.rightMargin: Style.space(10); anchors.verticalCenter: parent.verticalCenter; text: "Pair " + w.ic.chevronRight; color: w.accent; font.family: w.font; font.pixelSize: Style.font.caption; font.bold: true }
          MouseArea { id: dh; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: v.choose(dev.modelData) }
        }
      }

      Rectangle {   // empty state / error
        visible: v.emptyResult || (v.err !== "" && !v.scanning)
        width: parent.width
        height: emptyCol.implicitHeight + Style.space(16)
        radius: w.rad
        color: w.alpha(v.emptyResult ? w.fg : w.bad, 0.06)
        border.width: 1; border.color: w.alpha(v.emptyResult ? w.fg : w.bad, 0.25)
        Column {
          id: emptyCol
          x: Style.space(10); y: Style.space(8)
          width: parent.width - Style.space(20)
          spacing: 3
          Text { text: (v.emptyResult ? w.ic.magnify + "  No TV answered" : w.ic.alert + "  Scan failed") + (w.st.devicesAt ? " · " + w.st.devicesAt : ""); color: v.emptyResult ? w.fg : w.bad; font.family: w.font; font.pixelSize: Style.font.bodySmall; font.bold: true }
          Text {
            width: parent.width; wrapMode: Text.Wrap
            text: v.emptyResult ? "Open “Connect Omarchy Linux” in OmarchyTV on the TV and scan again, or pair by IP below. LG and Samsung TVs never show up here: use LG · Samsung."
              : v.err
            color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption
          }
        }
      }

      Row {
        width: parent.width
        spacing: Style.space(5)
        Act { w: v.w; primary: v.devices.length === 0; busy: v.scanning; width: (parent.width - parent.spacing) / 2; iconText: w.ic.magnify; text: v.scanning ? "Scanning…" : "Scan again"; enabled: !v.scanning; onClicked: w.session.discover() }
        Act { w: v.w; width: (parent.width - parent.spacing) / 2; iconText: w.ic.lan; text: "LG · Samsung"; onClicked: v.segment = "lg" }
      }

      Card {
        w: v.w
        title: "PAIR BY IP"
        icon: w.ic.ip
        glow: v.emptyResult
        Row {
          width: parent.width
          spacing: Style.space(5)
          Field { id: ip; w: v.w; width: parent.width - goIp.width - parent.spacing; placeholderText: "TV address, e.g. 192.168.1.50"; onAccepted: v.manual() }
          Act { id: goIp; w: v.w; primary: v.emptyResult; width: Style.space(64); text: "Next"; onClicked: v.manual() }
        }
        Text { width: parent.width; wrapMode: Text.Wrap; text: "The TV shows its address under OmarchyTV › Connect Omarchy Linux."; color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption }
      }
    }

    // ---- the 6-digit code
    Column {
      visible: !!v.target
      width: parent.width
      spacing: Style.space(10)
      CodeInput { id: code; w: v.w; anchors.horizontalCenter: parent.horizontalCenter; onComplete: v.submit() }
      Text {
        visible: v.err !== "" && !w.st.pairing
        width: parent.width; wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter
        text: w.ic.alert + "  " + v.err
        color: w.bad; font.family: w.font; font.pixelSize: Style.font.caption
      }
      Row {
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: Style.space(5)
        Act { w: v.w; text: "Back"; iconText: w.ic.back; onClicked: v.target = null }
        Act { w: v.w; primary: true; busy: !!w.st.pairing; enabled: code.value.length === 6 && !w.st.pairing; iconText: w.ic.link; text: w.st.pairing ? "Pairing…" : "Pair"; onClicked: v.submit() }
      }
    }
  }
}
