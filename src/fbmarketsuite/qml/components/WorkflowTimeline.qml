import QtQuick 2.15
import QtQuick.Layouts 1.15
import "../theme"

ColumnLayout {
    id: root
    property string activeStage: "Ready"
    property var steps: ["Create drafts", "Open newest batch", "Set locations", "Publish", "Finish"]
    readonly property bool idle: activeStage === "Ready" || activeStage === "" || activeStage === "Finished"
    readonly property string normalizedStage: activeStage.toLowerCase()
    readonly property int currentIndex: idle ? -1 : normalizedStage.indexOf("draft") >= 0 ? 0 : normalizedStage.indexOf("open") >= 0 || normalizedStage.indexOf("newest") >= 0 ? 1 : normalizedStage.indexOf("location") >= 0 || normalizedStage.indexOf("condition") >= 0 ? 2 : normalizedStage.indexOf("publish") >= 0 || normalizedStage.indexOf("settle") >= 0 ? 3 : 4
    spacing: 8
    Repeater {
        model: root.steps
        RowLayout {
            required property int index
            required property string modelData
            property int activeIndex: root.currentIndex
            spacing: 10
            Rectangle {
                width: 18; height: 18; radius: 9
                color: index < activeIndex ? Theme.success : index === activeIndex ? Theme.primary : Theme.surfaceElevated
                border.color: index <= activeIndex ? color : Theme.border
                Text { anchors.centerIn: parent; text: index < parent.parent.activeIndex ? "✓" : index === parent.parent.activeIndex ? "•" : ""; color: "white"; font.pixelSize: 11; font.bold: true }
            }
            Text { text: modelData; color: index <= activeIndex && activeIndex >= 0 ? Theme.textPrimary : Theme.textMuted; font.family: Typography.family; font.pixelSize: 12; Layout.fillWidth: true }
        }
    }
}
