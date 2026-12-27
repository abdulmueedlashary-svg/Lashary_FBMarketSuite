import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../components"
import "../dialogs"
import "../theme"

Flickable {
    id: root; contentWidth: width; contentHeight: content.implicitHeight + 32; clip: true; boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: AppScrollBar { }
    ColumnLayout {
        id: content; width: root.width; spacing: Spacing.lg
        PageHeader { Layout.fillWidth: true; title: "Like & Comment"; subtitle: "Prepare a user-requested action on one Facebook post in an isolated saved profile." }
        AppCard {
            Layout.fillWidth: true
            content: [
                Text { text: "Action details"; color: Theme.textPrimary; font.pixelSize: Typography.h2; font.weight: Font.DemiBold },
                ColumnLayout { Layout.fillWidth: true; spacing: 6; Text { text: "Account profile"; color: Theme.textSecondary; font.pixelSize: Typography.small; font.weight: Font.DemiBold } AppComboBox { id: account; Layout.fillWidth: true; model: appBridge.accountChoices; textRole: "text"; valueRole: "value" } },
                AppTextField { id: url; Layout.fillWidth: true; label: "Facebook post URL"; placeholderText: "https://www.facebook.com/..." },
                RowLayout { AppCheckBox { id: like; text: "Like"; checked: true } AppCheckBox { id: comment; text: "Comment"; checked: true } Item { Layout.fillWidth: true } },
                Text { text: "Comments (one per line; the first is used for this run)"; color: Theme.textSecondary; font.pixelSize: Typography.small; font.weight: Font.DemiBold },
                AppTextArea { id: comments; Layout.fillWidth: true; preferredHeight: 150; placeholderText: "Write a genuine comment you want to use" },
                Text { text: "Automatic mode can perform the final external action. This screen always asks for confirmation first."; color: Theme.textMuted; font.pixelSize: Typography.caption; wrapMode: Text.WordWrap; Layout.fillWidth: true },
                AppButton { Layout.fillWidth: true; text: appBridge.running ? "Automation running…" : "Open and Prepare Action"; available: !appBridge.running; onClicked: confirm.open() }
            ]
        }
    }
    ConfirmationDialog { id: confirm; anchors.centerIn: parent; title: "Confirm Facebook action"; message: "The existing production runner may perform the selected Like or Comment when Automatic mode is enabled. Continue?"; acceptText: "Continue"; onConfirmed: appBridge.startEngagement(account.currentValue || "", url.text, like.checked, comment.checked, comments.text, true) }
}
