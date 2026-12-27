import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../components"
import "../theme"

AppDialog {
    id: root
    property string message: "Are you sure?"
    property string acceptText: "Continue"
    signal confirmed()
    modal: true
    closePolicy: Popup.CloseOnEscape
    contentItem: ColumnLayout {
        width: 390; spacing: 16
        Text { Layout.fillWidth: true; text: root.message; color: Theme.textSecondary; wrapMode: Text.WordWrap }
        RowLayout {
            Layout.alignment: Qt.AlignRight
            AppButton { text: "Cancel"; variant: "ghost"; onClicked: root.reject() }
            AppButton { text: root.acceptText; onClicked: { root.confirmed(); root.accept() } }
        }
    }
}
