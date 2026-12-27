import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../theme"

ColumnLayout {
    id: root
    property alias text: field.text
    property alias placeholderText: field.placeholderText
    property alias echoMode: field.echoMode
    property string label: ""
    property string errorText: ""
    spacing: 6
    Text { visible: root.label.length > 0; text: root.label; color: Theme.textSecondary; font.pixelSize: 12; font.weight: Font.DemiBold }
    TextField {
        id: field; Layout.fillWidth: true; implicitHeight: 42
        hoverEnabled: true
        selectByMouse: true
        color: Theme.inputText
        placeholderTextColor: Theme.inputPlaceholder
        selectionColor: Theme.inputSelection
        selectedTextColor: "white"
        background: Rectangle {
            radius: Theme.radiusSmall
            color: !field.enabled ? Theme.inputBackground : (field.activeFocus ? Theme.inputBackgroundFocus : (field.hovered ? Theme.inputBackgroundHover : Theme.inputBackground))
            opacity: field.enabled ? 1 : 0.58
            border.width: field.activeFocus || root.errorText ? 2 : 1
            border.color: root.errorText ? Theme.danger : (field.activeFocus ? Theme.inputBorderFocus : (field.hovered ? Theme.inputBorderHover : Theme.inputBorder))
            Behavior on color { ColorAnimation { duration: Theme.fast } }
            Behavior on border.color { ColorAnimation { duration: Theme.fast } }
        }
    }
    Text { visible: root.errorText.length > 0; text: root.errorText; color: Theme.danger; font.pixelSize: 11 }
}
