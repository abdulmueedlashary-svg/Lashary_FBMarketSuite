import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../components"
import "../theme"

AppDialog {
    id: root
    property bool batchWarning: false
    signal choice(string action)
    modal: true
    closePolicy: Popup.NoAutoClose
    title: batchWarning ? "Check the saved drafts" : "This listing needs attention"
    contentItem: ColumnLayout {
        width: 450; spacing: 14
        Text { Layout.fillWidth: true; wrapMode: Text.WordWrap; color: Theme.textSecondary; text: batchWarning ? "Facebook shows fewer drafts than expected. Choose what to do next. Completed work is safe." : "The app could not confirm this draft. Choose a safe next step." }
        RowLayout {
            AppButton { visible: batchWarning; text: "Try Again"; onClicked: { root.choice("retry"); root.close() } }
            AppButton { text: batchWarning ? "Continue With Found" : "Skip Listing"; variant: "secondary"; onClicked: { root.choice(batchWarning ? "continue" : "skip"); root.close() } }
            AppButton { text: "Pause"; variant: "danger"; onClicked: { root.choice("pause"); root.close() } }
        }
    }
}
