import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../theme"
ItemDelegate {
    id: root; property bool active: false; property bool compact: false; property url iconSource
    implicitHeight: 46; implicitWidth: parent ? parent.width : 220
    hoverEnabled: true
    ToolTip {
        id: tip
        visible: root.compact && root.hovered
        text: root.text; delay: 450
        contentItem: Text { text: tip.text; color: Theme.textPrimary; font.family: Typography.family; font.pixelSize: Typography.caption }
        background: Rectangle { color: Theme.glassPopup; radius: Theme.radiusSmall; border.color: Theme.borderStrong }
    }
    contentItem: RowLayout {
        spacing: 12
        Item { Layout.preferredWidth: 30; Layout.preferredHeight: 30; AppIcon { anchors.centerIn: parent; width: 28; height: 28; tile: true; active: root.active; source: root.iconSource } }
        Text { visible: !root.compact; text: root.text; color: root.active ? Theme.textPrimary : Theme.textSecondary; font.family: Typography.family; font.pixelSize: Typography.body; font.weight: root.active ? Font.DemiBold : Font.Normal; Layout.fillWidth: true; elide: Text.ElideRight }
    }
    background: Rectangle {
        radius: Theme.buttonRadius
        color: root.active ? (Theme.light ? "#BFDCE8FF" : "#522F6BFF") : (root.hovered ? Theme.surfaceHover : "transparent")
        border.width: root.active ? 1 : 0
        border.color: "#5C6EB7FF"
        Rectangle { visible: root.active; width: 3; height: 22; radius: 2; anchors.left: parent.left; anchors.leftMargin: 2; anchors.verticalCenter: parent.verticalCenter; color: Theme.primary }
        Behavior on color { ColorAnimation { duration: Animation.hover } }
    }
    scale: down ? .985 : 1
    Behavior on scale { NumberAnimation { duration: Animation.press } }
}
