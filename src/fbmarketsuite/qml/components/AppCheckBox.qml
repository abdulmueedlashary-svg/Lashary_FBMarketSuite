import QtQuick 2.15
import QtQuick.Controls 2.15
import "../theme"

CheckBox {
    id: control
    spacing: 9
    indicator: Rectangle {
        implicitWidth: 19; implicitHeight: 19
        x: control.leftPadding; y: parent.height / 2 - height / 2
        radius: 6
        color: control.checked ? Theme.primary : Theme.surfaceSecondary
        border.width: 1
        border.color: control.activeFocus ? Theme.focus : (control.checked ? Theme.primary : Theme.borderStrong)
        Text { anchors.centerIn: parent; text: "✓"; visible: control.checked; color: "white"; font.pixelSize: 12; font.bold: true }
        Behavior on color { ColorAnimation { duration: Theme.fast } }
    }
    contentItem: Text {
        leftPadding: control.indicator.width + control.spacing
        text: control.text; color: control.enabled ? Theme.textPrimary : Theme.textMuted
        font.family: Typography.family; font.pixelSize: Typography.small
        verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight
    }
}
