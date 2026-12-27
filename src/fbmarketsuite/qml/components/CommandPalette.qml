import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../theme"

Popup {
    id: root
    property var commands: []
    signal commandTriggered(var command)
    modal: true; focus: true
    width: Math.min(540, parent ? parent.width - 40 : 540)
    height: Math.min(430, parent ? parent.height - 80 : 430)
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
    onOpened: search.forceActiveFocus()
    Overlay.modal: Rectangle { color: Theme.light ? "#8E251108" : "#A6000000" }
    background: Rectangle { color: Theme.light ? "#FAF8F5" : "#F21A202A"; border.color: Theme.light ? "#CBBBAE" : "#5A4650"; radius: Theme.radiusLarge }
    contentItem: ColumnLayout {
        spacing: 8
        TextField {
            id: search; Layout.fillWidth: true; implicitHeight: 46
            hoverEnabled: true; selectByMouse: true
            placeholderText: "Search apps, commands, or shortcuts…"; color: Theme.inputText
            placeholderTextColor: Theme.inputPlaceholder; selectionColor: Theme.inputSelection; selectedTextColor: "white"
            background: Rectangle {
                color: search.activeFocus ? Theme.inputBackgroundFocus : (search.hovered ? Theme.inputBackgroundHover : Theme.inputBackground)
                border.width: search.activeFocus ? 2 : 1
                border.color: search.activeFocus ? Theme.inputBorderFocus : (search.hovered ? Theme.inputBorderHover : Theme.inputBorder)
                radius: Theme.radiusSmall
            }
        }
        ListView {
            id: results; Layout.fillWidth: true; Layout.fillHeight: true; clip: true
            model: root.commands.filter(function(command) { return !search.text || (command.title + " " + command.group).toLowerCase().indexOf(search.text.toLowerCase()) >= 0 })
            delegate: ItemDelegate {
                required property var modelData
                width: ListView.view.width; height: 48
                text: modelData.title
                onClicked: { root.commandTriggered(modelData); root.close() }
                contentItem: RowLayout {
                    Text { text: modelData.title; color: Theme.textPrimary; font.pixelSize: 13; Layout.fillWidth: true }
                    Text { text: modelData.shortcut || modelData.group; color: Theme.textMuted; font.pixelSize: 11 }
                }
                background: Rectangle { color: parent.hovered ? Theme.surfaceHover : "transparent"; radius: Theme.radiusSmall }
            }
        }
    }
}
