import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../theme"

Button {
    id: control
    property string variant: "primary"
    property bool loading: false
    property bool available: true
    property string iconText: ""
    property url iconSource: ""
    implicitHeight: 42
    implicitWidth: Math.max(92, label.implicitWidth + (String(iconSource).length ? 52 : 32))
    leftPadding: 14
    rightPadding: 14
    topPadding: 6
    bottomPadding: 6
    enabled: available && !loading
    hoverEnabled: true
    contentItem: RowLayout {
        spacing: 8
        AppIcon {
            visible: String(control.iconSource).length > 0
            source: control.iconSource
            width: 18; height: 18
            Layout.preferredWidth: 18
            Layout.preferredHeight: 18
            Layout.alignment: Qt.AlignVCenter
            iconColor: label.color
        }
        Text {
            id: label
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignVCenter
            text: control.loading ? "Please wait…" : (control.iconText ? control.iconText + "  " : "") + control.text
            color: !control.enabled ? Theme.textMuted : (control.variant === "primary" || control.variant === "danger" ? Theme.textOnBrand : Theme.textPrimary)
            font.family: Typography.family
            font.pixelSize: Typography.body
            font.weight: Font.DemiBold
            horizontalAlignment: String(control.iconSource).length > 0 ? Text.AlignLeft : Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }
    }
    background: Rectangle {
        radius: Theme.buttonRadius
        border.width: 1
        border.color: control.activeFocus ? Theme.focus : control.variant === "primary" ? "#706EB7FF" : (control.variant === "danger" ? "#75F05D6F" : Theme.border)
        color: {
            if (!control.enabled) return Theme.surfaceSecondary
            if (control.variant === "danger") return control.down ? "#D83E49" : "#EB4B56"
            if (control.variant === "secondary") return control.down ? Theme.surfacePressed : (control.hovered ? Theme.surfaceHover : Theme.surfaceSecondary)
            if (control.variant === "ghost") return control.down ? Theme.surfacePressed : (control.hovered ? Theme.surfaceHover : "transparent")
            return "transparent"
        }
        Rectangle {
            anchors.fill: parent
            anchors.margins: 1
            radius: Math.max(0, parent.radius - 1)
            visible: control.variant === "primary" && control.enabled
            opacity: control.down ? .84 : control.hovered ? 1 : .94
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: control.down ? Theme.primaryPressed : control.hovered ? "#72B5FF" : Colors.blueStart }
                GradientStop { position: .52; color: control.down ? "#285FCB" : control.hovered ? Theme.primaryHover : Colors.blueMid }
                GradientStop { position: 1; color: control.down ? "#3E4DD0" : control.hovered ? "#6573FF" : Colors.blueEnd }
            }
            Behavior on opacity { NumberAnimation { duration: Animation.hover } }
        }
        Behavior on color { ColorAnimation { duration: Animation.hover } }
    }
    scale: down ? 0.975 : hovered ? 1.012 : 1
    Behavior on scale { NumberAnimation { duration: down ? Animation.press : Animation.hover; easing.type: Easing.OutCubic } }
}
