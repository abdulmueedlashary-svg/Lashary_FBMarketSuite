import QtQuick 2.15
import QtQuick.Layouts 1.15
import QtQuick.Controls 2.15
import "../theme"

Rectangle {
    id: root
    property var options: ["System", "Dark", "Light"]
    property int currentIndex: 0
    signal activated(int index)
    implicitHeight: 44
    radius: Theme.radiusSmall
    color: Theme.surfaceSecondary
    border.color: Theme.border
    RowLayout {
        anchors.fill: parent; anchors.margins: 4; spacing: 3
        Repeater {
            model: root.options
            Button {
                required property int index
                required property string modelData
                Layout.fillWidth: true; Layout.fillHeight: true
                text: modelData
                contentItem: Text { text: parent.text; color: index === root.currentIndex ? Theme.textOnBrand : Theme.textSecondary; font.family: Typography.family; font.pixelSize: 12; font.weight: index === root.currentIndex ? Font.DemiBold : Font.Normal; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                background: Rectangle {
                    radius: 7
                    color: index === root.currentIndex ? "transparent" : (parent.hovered ? Theme.surfaceHover : "transparent")
                    border.width: index === root.currentIndex ? 1 : 0; border.color: "#456EB7FF"
                    Rectangle {
                        anchors.fill: parent; radius: parent.radius; visible: index === root.currentIndex
                        gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: Colors.blueStart } GradientStop { position: .55; color: Colors.blueMid } GradientStop { position: 1; color: Colors.blueEnd } }
                    }
                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                }
                onClicked: { root.currentIndex = index; root.activated(index) }
            }
        }
    }
}
