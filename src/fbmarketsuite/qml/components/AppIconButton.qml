import QtQuick 2.15
import QtQuick.Controls 2.15
import "../theme"

Control {
    id: control
    property url iconSource
    property string tooltip: ""
    property color iconColor: Theme.textSecondary
    property int iconSize: 17
    signal clicked()
    implicitWidth: 40; implicitHeight: 40
    hoverEnabled: true
    ToolTip {
        id: tip
        visible: control.hovered && control.tooltip.length > 0
        text: control.tooltip
        delay: 450
        contentItem: Text { text: tip.text; color: Theme.textPrimary; font.family: Typography.family; font.pixelSize: Typography.caption }
        background: Rectangle { color: Theme.glassPopup; radius: Theme.radiusSmall; border.color: Theme.borderStrong }
    }
    contentItem: AppIcon { anchors.centerIn: parent; width: control.iconSize; height: control.iconSize; source: control.iconSource; iconColor: control.iconColor }
    background: Rectangle {
        radius: Theme.buttonRadius
        color: control.hovered ? Theme.surfaceHover : Theme.surfaceSecondary
        border.width: control.activeFocus ? 1 : 0
        border.color: Theme.focus
        Behavior on color { ColorAnimation { duration: Animation.hover } }
    }
    scale: mouse.pressed ? .96 : control.hovered ? 1.025 : 1
    Behavior on scale { NumberAnimation { duration: mouse.pressed ? Animation.press : Animation.hover } }
    TapHandler { id: mouse; onTapped: control.clicked() }
}
