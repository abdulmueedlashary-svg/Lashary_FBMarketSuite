import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../theme"

ColumnLayout {
    id: root
    property alias text: field.text
    property alias placeholderText: field.placeholderText
    property alias wrapMode: field.wrapMode
    property string label: ""
    property string errorText: ""
    property int preferredHeight: 110
    spacing: 6

    Text {
        visible: root.label.length > 0
        text: root.label
        color: Theme.textSecondary
        font.family: Typography.family
        font.pixelSize: Typography.small
        font.weight: Font.DemiBold
    }

    ScrollView {
        id: scroll
        Layout.fillWidth: true
        Layout.preferredHeight: root.preferredHeight
        clip: true
        ScrollBar.vertical: AppScrollBar { }

        TextArea {
            id: field
            color: Theme.textPrimary
            placeholderTextColor: Theme.textMuted
            selectionColor: Theme.primary
            font.family: Typography.family
            font.pixelSize: Typography.body
            padding: 10
            wrapMode: TextArea.Wrap

            background: Rectangle {
                radius: Theme.radiusSmall
                color: field.activeFocus ? Theme.glassInteractive : Theme.surfaceSecondary
                border.width: 1
                border.color: root.errorText.length ? Theme.danger : (field.activeFocus ? Theme.focus : Theme.border)
            }

            // Pass wheel events to parent Flickable when unfocused
            MouseArea {
                id: wheelFilter
                anchors.fill: parent
                enabled: !field.activeFocus
                propagateComposedEvents: true
                hoverEnabled: false
                onWheel: function(wheel) {
                    wheel.accepted = false
                }
                onPressed: function(mouse) {
                    field.forceActiveFocus()
                    mouse.accepted = false
                }
            }
        }
    }

    Text {
        visible: root.errorText.length > 0
        text: root.errorText
        color: Theme.danger
        font.pixelSize: Typography.caption
    }
}
