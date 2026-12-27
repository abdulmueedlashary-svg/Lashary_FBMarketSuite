import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../components"
import "../dialogs"
import "../theme"

Item {
    id: root; property string selectedAccount: ""; property string selectedOperation: ""; property string selectedName: ""
    ColumnLayout {
        anchors.fill: parent; spacing: Spacing.lg
        PageHeader { Layout.fillWidth: true; title: "Marketplace Restrictions"; subtitle: "Review persisted platform blocks. Clearing is explicit, profile-scoped, logged, and never starts automation."; actions: [ AppButton { text: "Refresh"; variant: "secondary"; onClicked: appBridge.refresh() } ] }
        ListView {
            id: list; Layout.fillWidth: true; Layout.fillHeight: true; model: appBridge.restrictionModel; spacing: 8; clip: true; ScrollBar.vertical: AppScrollBar { }
            delegate: AppCard {
                required property string accountId; required property string account; required property string operation; required property string state; required property string reason; required property string detectedAt; required property string resetAt; required property string runId; required property int requested; required property int completed; required property int remaining
                width: list.width; padding: 14; highlighted: state !== "Cleared"
                content: [
                    RowLayout { Layout.fillWidth: true; ColumnLayout { Layout.fillWidth: true; Text { text: account + "  ·  " + operation; color: Theme.textPrimary; font.weight: Font.DemiBold; font.pixelSize: Typography.h3 } Text { text: reason; color: Theme.textSecondary; font.pixelSize: Typography.small; wrapMode: Text.WordWrap; Layout.fillWidth: true } } StatusBadge { status: state } },
                    Text { text: "Detected " + detectedAt + "  ·  Reset " + resetAt + "  ·  Run " + (runId || "—") + "  ·  Requested " + requested + "  ·  Completed " + completed + "  ·  Remaining " + remaining; color: Theme.textMuted; font.pixelSize: Typography.caption; wrapMode: Text.WordWrap; Layout.fillWidth: true },
                    AppButton { visible: state !== "Cleared" && state !== "PENDING_NOT_STARTED"; text: "Clear Selected Restriction"; variant: "danger"; onClicked: { root.selectedAccount = accountId; root.selectedOperation = operation; root.selectedName = account; clearDialog.open() } }
                ]
            }
            EmptyState { anchors.fill: parent; visible: list.count === 0; title: "No restrictions saved"; message: "Profile restrictions detected by the production runner will appear here." }
        }
    }
    ConfirmationDialog { id: clearDialog; anchors.centerIn: parent; title: "Clear restriction for " + root.selectedName + "?"; message: "Only continue after you manually confirmed Facebook Marketplace allows new listing creation again. This will not start automation."; acceptText: "Clear Restriction"; onConfirmed: appBridge.clearRestriction(root.selectedAccount, root.selectedOperation, "User confirmed Facebook allows the operation again") }
}
