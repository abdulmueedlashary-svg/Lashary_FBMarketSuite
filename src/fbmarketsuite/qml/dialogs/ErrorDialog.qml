import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../components"
import "../theme"

AppDialog {
    id: root
    property string message: "Something went wrong. Your saved work is safe."
    property string reference: ""
    signal supportRequested()
    modal: true
    title: "Needs attention"
    contentItem: ColumnLayout {
        width: 420; spacing: 12
        Text { Layout.fillWidth: true; text: root.message; wrapMode: Text.WordWrap; color: Theme.textSecondary }
        Text { visible: !!root.reference; text: "Reference: " + root.reference; color: Theme.textMuted; font.pixelSize: 11 }
        RowLayout { Layout.alignment: Qt.AlignRight; AppButton { text: "Contact Support"; variant: "secondary"; onClicked: root.supportRequested() } AppButton { text: "Done"; onClicked: root.accept() } }
    }
}
