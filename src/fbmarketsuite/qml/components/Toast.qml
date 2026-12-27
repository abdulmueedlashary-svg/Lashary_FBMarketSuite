import QtQuick 2.15
import "../theme"
Rectangle {
    id: root; property string message: ""; property string kind: "info"; property bool shown: false
    width: Math.min(420, label.implicitWidth + 40); height: Math.max(48, label.implicitHeight + 22); radius: Theme.radius
    color: kind === "error" ? "#45202C" : kind === "warning" ? "#46391B" : kind === "success" ? "#153B34" : "#16364D"
    border.color: kind === "error" ? Theme.danger : kind === "warning" ? Theme.warning : kind === "success" ? Theme.success : Theme.primary
    opacity: shown ? 1 : 0; y: shown ? 18 : -20
    Text { id: label; anchors.centerIn: parent; width: parent.width - 26; text: root.message; color: Theme.textPrimary; wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter; font.pixelSize: 12 }
    Behavior on opacity { NumberAnimation { duration: Theme.normal } }
    Behavior on y { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } }
    Timer { id: hideTimer; interval: 3500; onTriggered: root.shown = false }
    function show(kindValue, textValue) { kind = kindValue; message = textValue; shown = true; hideTimer.restart() }
}
