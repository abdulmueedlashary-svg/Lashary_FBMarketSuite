import QtQuick 2.15
import QtQuick.Layouts 1.15
import "../theme"

Rectangle {
    id: root
    property alias content: body.data
    property int padding: 20
    property color cardColor: Theme.glassCard
    property bool interactive: false
    property bool highlighted: false
    signal clicked()
    color: cardColor
    radius: Theme.radiusLarge
    border.color: highlighted ? "#656EB7FF" : hovered && interactive ? "#506EB7FF" : Theme.border
    border.width: highlighted || (hovered && interactive) ? 1 : 0
    implicitHeight: body.implicitHeight + padding * 2
    implicitWidth: body.implicitWidth + padding * 2
    readonly property bool hovered: hover.hovered
    transform: Translate { y: root.interactive && root.hovered ? -2 : 0 }
    scale: tap.pressed && root.interactive ? .992 : 1
    Rectangle {
        anchors.fill: parent; anchors.margins: 1; radius: Math.max(0, parent.radius - 1)
        visible: root.highlighted || (root.interactive && root.hovered)
        opacity: root.highlighted ? .16 : .07
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Colors.blueStart }
            GradientStop { position: .52; color: Colors.blueMid }
            GradientStop { position: 1; color: Colors.blueEnd }
        }
    }
    ColumnLayout { id: body; anchors.fill: parent; anchors.margins: root.padding; spacing: 12 }
    HoverHandler { id: hover; enabled: root.interactive }
    TapHandler { id: tap; enabled: root.interactive; onTapped: root.clicked() }
    Behavior on scale { NumberAnimation { duration: Animation.press } }
    Behavior on border.color { ColorAnimation { duration: Animation.hover } }
}
