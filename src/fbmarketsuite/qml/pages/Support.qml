import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../components"
import "../theme"

Flickable {
    id: root
    objectName: "supportPage"
    contentWidth: width
    contentHeight: column.implicitHeight + 40
    clip: true
    property bool compactContacts: width < 760
    property var contactRows: appBridge.supportContacts

    ColumnLayout {
        id: column
        width: parent.width
        spacing: 16

        Text {
            text: "Contact & Support"
            color: Theme.textPrimary
            font.pixelSize: 28
            font.weight: Font.Bold
        }
        Text {
            text: "Choose who you want to contact. Never send passwords, cookies, verification codes, or private account data."
            color: Theme.textSecondary
            font.pixelSize: 13
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
        }

        GridLayout {
            id: contactGrid
            objectName: "supportContactGrid"
            Layout.fillWidth: true
            columns: root.compactContacts ? 1 : 2
            columnSpacing: 14
            rowSpacing: 14

            SupportContactCard {
                objectName: "supportCard_secondary"
                Layout.fillWidth: true
                Layout.minimumWidth: 0
                Layout.row: root.compactContacts ? 1 : 0
                Layout.column: 0
                contactKey: root.contactRows[1].key
                contactName: root.contactRows[1].name
                role: root.contactRows[1].role
                number: root.contactRows[1].number
                avatar: root.contactRows[1].avatar
                description: root.contactRows[1].description
            }
            SupportContactCard {
                objectName: "supportCard_primary"
                Layout.fillWidth: true
                Layout.minimumWidth: 0
                Layout.row: 0
                Layout.column: root.compactContacts ? 0 : 1
                contactKey: root.contactRows[0].key
                contactName: root.contactRows[0].name
                role: root.contactRows[0].role
                number: root.contactRows[0].number
                avatar: root.contactRows[0].avatar
                description: root.contactRows[0].description
            }
        }

        AppCard {
            Layout.fillWidth: true
            content: [
                Text { text: "Application Logs"; color: Theme.textPrimary; font.pixelSize: 17; font.weight: Font.DemiBold },
                Text {
                    text: "Logs contain technical details for troubleshooting. Review them before sharing."
                    color: Theme.textSecondary
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                },
                AppButton { text: "Open Logs Folder"; variant: "secondary"; onClicked: appBridge.openLogsFolder() }
            ]
        }
    }
}
