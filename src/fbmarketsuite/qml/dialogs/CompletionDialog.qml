import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../components"
import "../theme"

AppDialog {
    id: root
    property var summary: ({})
    modal: true
    title: "Work finished"
    contentItem: ColumnLayout {
        width: 420; spacing: 12
        Text { text: (root.summary.published || 0) + " listings published"; color: Theme.success; font.pixelSize: 20; font.bold: true }
        Text { Layout.fillWidth: true; wrapMode: Text.WordWrap; color: Theme.textSecondary; text: (root.summary.waiting || 0) + " waiting and " + (root.summary.needsAttention || 0) + " need attention." }
        AppButton { Layout.alignment: Qt.AlignRight; text: "Done"; onClicked: root.accept() }
    }
}
