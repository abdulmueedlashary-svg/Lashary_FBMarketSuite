import QtQuick 2.15
import QtQuick.Layouts 1.15
import "../theme"

AppCard {
    id: root
    property string label: "Metric"
    property string value: "0"
    property string note: "Live local data"
    property color valueColor: Theme.primary
    property url iconSource: ""
    Layout.preferredHeight: 138
    interactive: true
    content: [
        RowLayout {
            Layout.fillWidth: true
            AppIcon { visible: String(root.iconSource).length > 0; source: root.iconSource; tile: true; width: 28; height: 28 }
            Text { text: root.label; color: Theme.textSecondary; font.family: Typography.family; font.pixelSize: 11; font.weight: Font.DemiBold; Layout.fillWidth: true }
            Rectangle { width: 7; height: 7; radius: 4; color: root.valueColor }
        },
        Text { text: root.value; color: root.valueColor; font.family: Typography.family; font.pixelSize: 29; font.weight: Font.Bold },
        Text { text: root.note; color: Theme.textMuted; font.pixelSize: 10 }
    ]
}
