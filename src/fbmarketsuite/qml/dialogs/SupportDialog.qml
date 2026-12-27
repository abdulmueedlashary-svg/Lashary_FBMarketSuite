import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../components"
import "../theme"

AppDialog {
    id: root
    signal contactRequested()
    modal: true
    title: "Contact Support"
    contentItem: ColumnLayout {
        width: 420; spacing: 12
        Text { Layout.fillWidth: true; wrapMode: Text.WordWrap; color: Theme.textSecondary; text: "WhatsApp will open with the app version and a safe support reference. Passwords and cookies are never added." }
        RowLayout { Layout.alignment: Qt.AlignRight; AppButton { text: "Cancel"; variant: "ghost"; onClicked: root.reject() } AppButton { text: "Open WhatsApp"; onClicked: { root.contactRequested(); root.accept() } } }
    }
}
