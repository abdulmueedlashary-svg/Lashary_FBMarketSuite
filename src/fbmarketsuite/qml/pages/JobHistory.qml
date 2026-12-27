import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../components"
import "../theme"

Item {
    id: root; property var selectedDetails: ({})
    ColumnLayout {
        anchors.fill: parent; spacing: 14
        RowLayout { Layout.fillWidth: true; ColumnLayout { Text { text: "Job History"; color: Theme.textPrimary; font.pixelSize: 28; font.weight: Font.Bold } Text { text: "Clear results from work saved on this computer."; color: Theme.textSecondary; font.pixelSize: 13 } } Item { Layout.fillWidth: true } AppButton { text: "Refresh"; variant: "secondary"; onClicked: appBridge.refresh() } }
        ListView {
            id: jobs; Layout.fillWidth: true; Layout.fillHeight: true; spacing: 9; clip: true; model: appBridge.jobModel; ScrollBar.vertical: AppScrollBar { }
            delegate: AppCard {
                width: jobs.width; height: 88; padding: 13
                content: [ RowLayout { Layout.fillWidth: true; ColumnLayout { Layout.preferredWidth: 140; Text { text: date; color: Theme.textSecondary; font.pixelSize: 11 } Text { text: account; color: Theme.textPrimary; font.pixelSize: 14; font.weight: Font.DemiBold } } ColumnLayout { Layout.fillWidth: true; Text { text: job; color: Theme.textPrimary; font.pixelSize: 13 } Text { text: summary; color: Theme.textMuted; font.pixelSize: 11; elide: Text.ElideRight; Layout.fillWidth: true } } StatusBadge { status: result } Text { text: completed; color: Theme.textSecondary; font.pixelSize: 12 } Text { text: duration; color: Theme.textMuted; font.pixelSize: 11 } AppButton { text: "View Details"; variant: "ghost"; onClicked: { root.selectedDetails = details; detailDialog.open() } } } ]
            }
            EmptyState { anchors.fill: parent; visible: jobs.count === 0; title: "No work history yet"; message: "Completed automation results will appear here." }
        }
    }
    AppDialog {
        id: detailDialog; anchors.centerIn: parent; title: "Job details"
        contentItem: ColumnLayout { width: 430; spacing: 10; Repeater { model: ["Requested: " + (root.selectedDetails.requested || 0), "Drafts created: " + (root.selectedDetails.draftsCreated || 0), "Published: " + (root.selectedDetails.published || 0), "Waiting: " + (root.selectedDetails.waiting || 0), "Needs attention: " + (root.selectedDetails.needsAttention || 0), "Failed: " + (root.selectedDetails.failed || 0), "Reference: " + (root.selectedDetails.reference || "—")]; Text { text: modelData; color: Theme.textSecondary; font.pixelSize: 13 } } AppButton { Layout.alignment: Qt.AlignRight; text: "Close"; variant: "secondary"; onClicked: detailDialog.accept() } }
    }
}
