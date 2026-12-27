import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../components"
import "../theme"

Item {
    id: root
    property string filterText: ""
    Shortcut { sequence: "Ctrl+F"; onActivated: logFilter.focusInput() }

    ColumnLayout {
        anchors.fill: parent
        spacing: 14

        PageHeader {
            Layout.fillWidth: true
            title: "Application Logs"
            subtitle: "A redacted, read-only view for troubleshooting. Passwords and Facebook session values are hidden."
            actions: [
                AppButton { text: "Open folder"; variant: "secondary"; onClicked: appBridge.openLogsFolder() },
                AppButton { text: "Refresh"; onClicked: appBridge.refreshLogs() }
            ]
        }

        AppTextField {
            id: logFilter
            Layout.fillWidth: true
            label: "Filter logs"
            placeholderText: "Type error, warning, browser, or another word"
            onTextChanged: root.filterText = text.toLowerCase()
        }

        ListView {
            id: logList
            Layout.fillWidth: true
            Layout.fillHeight: true
            model: appBridge.logEntries
            spacing: 6
            clip: true
            ScrollBar.vertical: AppScrollBar { }
            delegate: Rectangle {
                required property var modelData
                property bool matches: !root.filterText || String(modelData.message).toLowerCase().indexOf(root.filterText) >= 0 || String(modelData.level).toLowerCase().indexOf(root.filterText) >= 0
                width: logList.width
                height: matches ? Math.max(52, messageText.implicitHeight + 22) : 0
                visible: matches
                radius: Theme.radiusSmall
                color: Theme.surface
                border.color: modelData.level === "ERROR" || modelData.level === "CRITICAL" ? Theme.danger : modelData.level === "WARNING" ? Theme.warning : Theme.border
                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 10
                    spacing: 10
                    StatusBadge { status: modelData.level }
                    Text { text: modelData.time; color: Theme.textMuted; font.pixelSize: 10; Layout.preferredWidth: 112 }
                    Text { id: messageText; text: modelData.message; color: Theme.textSecondary; font.pixelSize: 11; wrapMode: Text.WrapAnywhere; Layout.fillWidth: true; textFormat: Text.PlainText }
                }
            }
            EmptyState {
                anchors.fill: parent
                visible: logList.count === 0
                title: "No log entries yet"
                message: "New application activity will appear here."
            }
        }
    }
}
