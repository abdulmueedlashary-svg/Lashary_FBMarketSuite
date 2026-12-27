import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../theme"

Dialog {
    id: root
    modal: true
    focus: true
    padding: 20
    closePolicy: Popup.CloseOnEscape
    Overlay.modal: Rectangle { color: Theme.overlay }
    background: Rectangle {
        color: Theme.glassDialog
        radius: Theme.radiusPanel
        clip: true
        border.width: 1
        border.color: "#746D86B2"
    }
    header: Rectangle {
        implicitHeight: root.title.length ? 58 : 0
        visible: root.title.length > 0
        color: "transparent"
        Text {
            anchors.fill: parent; anchors.leftMargin: 20; anchors.rightMargin: 20
            text: root.title; color: Theme.textPrimary
            font.family: Typography.family; font.pixelSize: 16; font.weight: Font.DemiBold
            verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight
        }
    }
    footer: Item { implicitHeight: 0 }
    enter: Transition {
        ParallelAnimation {
            NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.normal }
            NumberAnimation { property: "scale"; from: .96; to: 1; duration: Theme.normal; easing.type: Easing.OutCubic }
        }
    }
    exit: Transition { NumberAnimation { property: "opacity"; from: 1; to: 0; duration: Theme.fast } }
}
