import QtQuick 2.15
import "../theme"

Rectangle {
    id: root
    property bool running: visible
    radius: Theme.radiusSmall
    color: Theme.surfaceSecondary
    opacity: running ? .72 : 1
    SequentialAnimation on opacity {
        running: root.running; loops: Animation.Infinite
        NumberAnimation { to: .42; duration: 650; easing.type: Easing.InOutQuad }
        NumberAnimation { to: .72; duration: 650; easing.type: Easing.InOutQuad }
    }
}
