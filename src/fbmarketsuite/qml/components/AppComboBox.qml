import QtQuick 2.15
import QtQuick.Controls 2.15
import "../theme"
ComboBox {
    id: root; implicitHeight: 42; hoverEnabled: true
    contentItem: TextInput {
        leftPadding: 12; rightPadding: 30
        text: root.editable ? root.editText : root.displayText
        readOnly: !root.editable
        selectByMouse: root.editable
        color: Theme.inputText
        selectionColor: Theme.inputSelection
        selectedTextColor: "white"
        verticalAlignment: Text.AlignVCenter
        clip: true
    }
    background: Rectangle {
        radius: Theme.radiusSmall
        color: !root.enabled ? Theme.inputBackground : (root.activeFocus ? Theme.inputBackgroundFocus : (root.hovered ? Theme.inputBackgroundHover : Theme.inputBackground))
        opacity: root.enabled ? 1 : 0.58
        border.width: root.activeFocus ? 2 : 1
        border.color: root.activeFocus ? Theme.inputBorderFocus : (root.hovered ? Theme.inputBorderHover : Theme.inputBorder)
        Behavior on color { ColorAnimation { duration: Theme.fast } }
        Behavior on border.color { ColorAnimation { duration: Theme.fast } }
    }
    popup.background: Rectangle { color: Theme.surfaceElevated; border.color: Theme.border; radius: Theme.radiusSmall }
}
