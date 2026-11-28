import QtQuick
import qs.Commons

// LG webOS and Samsung Tizen do not advertise themselves on the network, so they pair the other way round:
// this PC runs `omarchy-tv webos-serve` and the TV's OmarchyTV app is given this PC's address.
// The ask code (what lets the TV's Grok Bot tile ask this PC) is never shown whole: two characters, then dots.
Column {
  id: v
  required property var w
  width: parent ? parent.width : 400
  spacing: Style.space(8)
  readonly property var b: w.st.bridge
  readonly property bool on: !!(b && b.running)
  Component.onCompleted: w.session.bridge("status")

  Card {
    w: v.w
    title: "LG · SAMSUNG BRIDGE"
    icon: w.ic.lan
    glow: v.on
    trailing: Chip { w: v.w; dot: true; tint: v.on ? w.good : w.dim; text: !v.b ? "…" : v.on ? (v.b.owned ? "on" : "on (started elsewhere)") : "off" }

    Item {
      width: parent.width
      height: addr.implicitHeight + hint.implicitHeight + Style.space(18)
      Rectangle {
        anchors.fill: parent
        radius: w.rad
        color: w.alpha(w.accent, v.on ? 0.10 + 0.05 * w.pulse : 0.04)
        border.width: 1; border.color: w.alpha(w.accent, v.on ? 0.6 : 0.2)
      }
      Text {
        id: addr
        anchors.horizontalCenter: parent.horizontalCenter
        y: Style.space(8)
        text: v.b && v.b.address ? v.b.address + ":" + v.b.port : "no network"
        color: v.on ? w.accent : w.dim
        font.family: w.font; font.pixelSize: Style.font.displayLarge; font.bold: true
      }
      Text {
        id: hint
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: addr.bottom; anchors.topMargin: 2
        text: v.on ? "Type this on the TV" : "This PC's address, once the bridge is on"
        color: w.dim
        font.family: w.font; font.pixelSize: Style.font.caption
      }
    }

    Row {
      width: parent.width
      spacing: Style.space(5)
      Act {
        w: v.w
        primary: !v.on
        width: (parent.width - parent.spacing) / 2
        enabled: !!(v.b && v.b.available) && (!v.on || v.b.owned)
        iconText: v.on ? w.ic.stop : w.ic.play
        text: v.on ? "Stop bridge" : "Start bridge"
        tooltipText: v.on && !v.b.owned ? "Started outside the bar: stop it where it runs" : "omarchy-tv webos-serve --port 8765"
        onClicked: w.session.bridge(v.on ? "stop" : "start")
      }
      Act {
        w: v.w
        width: (parent.width - parent.spacing) / 2
        enabled: !!(v.b && v.b.askCode) && !!(w.st.tools && w.st.tools.wlCopy)
        iconText: w.ic.key
        text: v.b && v.b.askCode ? "Ask code " + v.b.askCode : "No ask code yet"
        tooltipText: "Copies the whole code (never shown here)"
        onClicked: w.session.bridge("copy_code")
      }
    }
    Text {
      visible: !!(v.b && !v.b.available)
      width: parent.width; wrapMode: Text.Wrap
      text: "Needs omarchy-tv (the OmarchyTV PC tools): it serves the TV app and the link on port 8765."
      color: w.bad; font.family: w.font; font.pixelSize: Style.font.caption
    }
  }

  Card {
    w: v.w
    title: "ON THE TV"
    icon: w.ic.tv
    Repeater {
      model: ["Start the bridge here.",
              "Open OmarchyTV on the LG (webOS) or Samsung (Tizen) TV.",
              "Enter " + (v.b && v.b.address ? v.b.address + ":" + v.b.port : "this PC's address") + ".",
              "For the TV's Grok Bot tile, paste the ask code (Ask code copies it)."]
      Row {
        required property var modelData
        required property int index
        width: parent.width
        spacing: Style.space(8)
        Rectangle {
          width: Style.space(18); height: width; radius: width / 2
          color: w.alpha(w.accent, 0.18)
          Text { anchors.centerIn: parent; text: String(index + 1); color: w.accent; font.family: w.font; font.pixelSize: Style.font.caption; font.bold: true }
        }
        Text { width: parent.width - Style.space(26); anchors.verticalCenter: parent.verticalCenter; text: modelData; color: w.fg; wrapMode: Text.Wrap; font.family: w.font; font.pixelSize: Style.font.caption }
      }
    }
    Text {
      width: parent.width; wrapMode: Text.Wrap
      text: "While it runs this PC listens on port " + (v.b ? v.b.port : 8765) + " on the LAN. Stop it when the TV is set up."
      color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption
    }
  }

  // v2.23 the TV's own remote (LG SSAP, Samsung remote channel): keys in every app, apps, channels, typing
  Card {
    id: nat
    w: v.w
    visible: v.on
    title: "THE TV'S OWN REMOTE"
    icon: w.ic.remote
    property string kind: "lg"
    readonly property var n: w.st.native
    readonly property bool paired: !!(n && n.paired)
    trailing: Chip { w: v.w; dot: true; tint: nat.paired ? w.good : w.dim; text: nat.paired ? (nat.n.kind === "lg" ? "LG" : "Samsung") + " · " + nat.n.host : "not paired" }
    Text {
      width: parent.width; wrapMode: Text.Wrap
      text: nat.paired ? "Remote and Apps now drive the TV itself: arrows and OK in every app, volume, channels, typing in its search fields."
                       : "Pair once and the bar becomes the TV's remote. The TV asks to allow OmarchyTV: answer on the TV."
      color: w.dim; font.family: w.font; font.pixelSize: Style.font.caption
    }
    Flow {
      width: parent.width
      spacing: Style.space(4)
      visible: !nat.paired
      Repeater {
        model: [["lg", "LG webOS"], ["samsung", "Samsung Tizen"]]
        Chip { required property var modelData; w: v.w; text: modelData[1]; on: nat.kind === modelData[0]; clickable: true; onClicked: nat.kind = modelData[0] }
      }
    }
    Row {
      width: parent.width
      spacing: Style.space(6)
      visible: !nat.paired
      Field { id: host; w: v.w; width: parent.width - goNat.width - parent.spacing; placeholderText: "TV name or address, e.g. tv.local"; onAccepted: goNat.clicked() }
      Act { id: goNat; w: v.w; primary: true; width: Style.space(64); text: "Pair"; onClicked: if (host.text.trim()) w.session.nativeRemote("pair", nat.kind, host.text.trim()) }
    }
    Act { w: v.w; visible: nat.paired; text: "Forget this TV"; onClicked: w.session.nativeRemote("forget") }
  }
}
