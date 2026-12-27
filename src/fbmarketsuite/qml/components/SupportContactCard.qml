import QtQuick 2.15
import QtQuick.Layouts 1.15
import "../theme"

AppCard {
    id: root
    property string contactKey: ""
    property string contactName: ""
    property string role: ""
    property string number: ""
    property string avatar: ""
    property string description: ""

    content: [
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 9

            Rectangle {
                Layout.alignment: Qt.AlignHCenter
                width: 68; height: 68; radius: 20
                color: Theme.inputBackground
                border.color: Theme.primary
                border.width: 1
                clip: true
                Image {
                    anchors.fill: parent
                    anchors.margins: 3
                    source: appBridge.assetUrl(root.avatar)
                    fillMode: Image.PreserveAspectCrop
                    smooth: true
                }
            }
            Text {
                Layout.fillWidth: true
                text: root.contactName
                color: Theme.textPrimary
                font.pixelSize: 17
                font.weight: Font.DemiBold
                horizontalAlignment: Text.AlignHCenter
            }
            Text {
                Layout.fillWidth: true
                text: root.role
                color: Theme.primary
                font.pixelSize: 12
                font.weight: Font.DemiBold
                horizontalAlignment: Text.AlignHCenter
            }
            Text {
                Layout.fillWidth: true
                text: root.description
                color: Theme.textSecondary
                font.pixelSize: 12
                wrapMode: Text.WordWrap
                horizontalAlignment: Text.AlignHCenter
            }
            Text {
                Layout.fillWidth: true
                text: root.number
                color: Theme.textSecondary
                font.pixelSize: 13
                horizontalAlignment: Text.AlignHCenter
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                AppButton {
                    Layout.fillWidth: true
                    text: "Contact"
                    onClicked: appBridge.contactSupportPerson(root.contactKey)
                }
                AppButton {
                    Layout.fillWidth: true
                    text: "Copy Number"
                    variant: "secondary"
                    onClicked: appBridge.copySupportNumber(root.contactKey)
                }
            }
        }
    ]
}
