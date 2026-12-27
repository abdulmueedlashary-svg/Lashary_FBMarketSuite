import QtQuick 2.15
import QtQuick.Layouts 1.15
import "../theme"

RowLayout {
    id: root
    property string title: "Page"
    property string subtitle: ""
    property alias actions: actionsHost.data
    spacing: 16
    ColumnLayout {
        Layout.fillWidth: true; spacing: 4
        Text { text: root.title; color: Theme.textPrimary; style: Text.Raised; styleColor: Theme.textShadow; font.pixelSize: 28; font.weight: Font.Bold; elide: Text.ElideRight; Layout.fillWidth: true }
        Text { visible: root.subtitle.length > 0; text: root.subtitle; color: Theme.textSecondary; font.pixelSize: 13; wrapMode: Text.WordWrap; Layout.fillWidth: true }
    }
    RowLayout { id: actionsHost; spacing: 8 }
}
