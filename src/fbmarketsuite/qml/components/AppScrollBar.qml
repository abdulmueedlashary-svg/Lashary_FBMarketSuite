import QtQuick 2.15
import QtQuick.Controls 2.15
import "../theme"

ScrollBar {
    id: control
    implicitWidth: 6
    policy: ScrollBar.AsNeeded
    padding: 1
    contentItem: Rectangle {
        implicitWidth: 4
        radius: 2
        color: control.hovered || control.pressed ? Theme.primary : Theme.textMuted
        opacity: control.active || control.hovered ? 0.78 : 0.26
        Behavior on opacity { NumberAnimation { duration: Theme.fast } }
        Behavior on color { ColorAnimation { duration: Theme.fast } }
    }
    background: Item { }
}
