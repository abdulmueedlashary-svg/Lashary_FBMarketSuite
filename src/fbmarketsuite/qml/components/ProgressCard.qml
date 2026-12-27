import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../theme"

AppCard {
    id: root
    property string title: "Ready"
    property string action: ""
    property int current: 0
    property int total: 0
    property string leftText: ""
    property string rightText: ""
    content: [
        RowLayout {
            Layout.fillWidth: true
            Text { text: root.title; color: Theme.textPrimary; font.pixelSize: 18; font.weight: Font.DemiBold }
            Item { Layout.fillWidth: true }
            Text { text: root.current + " / " + root.total; color: Theme.primary; font.pixelSize: 18; font.weight: Font.Bold }
        },
        ProgressBar {
            Layout.fillWidth: true
            from: 0
            to: Math.max(1, root.total)
            value: root.current
            background: Rectangle { implicitHeight: 8; radius: 4; color: Theme.surfaceSecondary }
            contentItem: Item {
                implicitHeight: 8
                Rectangle {
                    width: parent.width * Math.min(1, root.current / Math.max(1, root.total))
                    height: parent.height
                    radius: 4
                    gradient: Gradient {
                        GradientStop { position: 0; color: Theme.primary }
                        GradientStop { position: 1; color: Theme.accent }
                    }
                    Behavior on width { NumberAnimation { duration: Theme.normal } }
                }
            }
        },
        Text { text: root.action; color: Theme.textSecondary; font.pixelSize: 13; wrapMode: Text.WordWrap; Layout.fillWidth: true },
        RowLayout {
            Layout.fillWidth: true
            Text { text: root.leftText; color: Theme.success; font.pixelSize: 12 }
            Item { Layout.fillWidth: true }
            Text { text: root.rightText; color: Theme.textMuted; font.pixelSize: 12 }
        }
    ]
}
