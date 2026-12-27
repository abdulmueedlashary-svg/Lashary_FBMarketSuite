import QtQuick 2.15
import "../theme"
Rectangle {
    id: root; property string status: "Ready"
    readonly property bool positive: status.indexOf("Completed") >= 0 || status === "Ready" || status === "Cleared"
    readonly property bool caution: status.indexOf("Attention") >= 0 || status === "Paused" || status.indexOf("PENDING") >= 0
    readonly property bool active: status === "Running" || status === "Active"
    implicitWidth: label.implicitWidth + 18; implicitHeight: 26; radius: 13
    color: positive ? (Theme.light ? "#D8F5E8" : "#173B35") : caution ? (Theme.light ? "#FFF1CE" : "#49391B") : active ? (Theme.light ? "#D8E8FF" : "#173A53") : (Theme.light ? "#FFE0E5" : "#472330")
    Text { id: label; anchors.centerIn: parent; text: root.status; color: positive ? Theme.success : caution ? Theme.warning : active ? Theme.primary : Theme.danger; font.pixelSize: 11; font.weight: Font.DemiBold }
}
