import QtQuick 2.15
import "../theme"

Item {
    id: root
    property url source
    property color iconColor: Theme.textSecondary
    property bool tile: false
    property bool active: false
    implicitWidth: tile ? 30 : 20
    implicitHeight: tile ? 30 : 20

    Rectangle {
        anchors.fill: parent
        visible: root.tile
        radius: Math.max(7, width * 0.28)
        gradient: Gradient {
            GradientStop { position: 0; color: root.active ? Colors.blueStart : Theme.surfaceElevated }
            GradientStop { position: 1; color: root.active ? Colors.blueEnd : Theme.surfaceSecondary }
        }
        border.width: 1
        border.color: root.active ? "#506EB7FF" : Theme.border
    }
    Image {
        anchors.centerIn: parent
        width: root.tile ? Math.round(parent.width * .74) : parent.width
        height: width
        source: {
            var value = String(root.source)
            if (Theme.light && !root.active && value.indexOf("/tabler/") >= 0)
                return value.replace("/tabler/", "/tabler_dark/")
            return root.source
        }
        sourceSize.width: width * 2
        sourceSize.height: height * 2
        fillMode: Image.PreserveAspectFit
        opacity: 1
    }
    scale: mouse.containsMouse ? 1.04 : 1.0
    transform: Translate { y: mouse.containsMouse ? -1 : 0 }
    Behavior on scale { NumberAnimation { duration: Theme.fast; easing.type: Easing.OutCubic } }
    HoverHandler { id: mouse }
}
