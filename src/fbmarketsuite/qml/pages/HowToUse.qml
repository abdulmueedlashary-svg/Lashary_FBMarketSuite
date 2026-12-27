import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../components"
import "../theme"

Flickable {
    id: root
    property int stepIndex: 0
    property var copy: appBridge.guideCopy(language.currentText || "English")
    property var step: appBridge.guideStep(language.currentText || "English", stepIndex)
    contentWidth: width; contentHeight: content.implicitHeight + 32; clip: true; boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: AppScrollBar { }
    function refreshStep() { copy = appBridge.guideCopy(language.currentText || "English"); step = appBridge.guideStep(language.currentText || "English", stepIndex) }
    ColumnLayout {
        id: content; width: root.width; spacing: Spacing.lg
        PageHeader { Layout.fillWidth: true; title: root.copy.title || "How to Use"; subtitle: root.copy.subtitle || "Follow the real application screens."; actions: [ AppComboBox { id: language; Layout.preferredWidth: 170; model: appBridge.guideLanguages; onCurrentTextChanged: { root.stepIndex = 0; root.refreshStep() } } ] }
        GridLayout {
            Layout.fillWidth: true; columns: root.width >= 900 ? 2 : 1; columnSpacing: Spacing.lg; rowSpacing: Spacing.md
            AppCard {
                Layout.fillWidth: true; Layout.alignment: Qt.AlignTop; padding: 12
                content: [
                    Rectangle {
                        Layout.fillWidth: true; Layout.preferredHeight: Math.max(240, Math.min(470, root.width * .43)); radius: Theme.radiusLarge; color: Theme.surfaceSecondary; clip: true
                        Image { anchors.fill: parent; anchors.margins: 8; source: appBridge.assetUrl("guide/" + root.step.image); fillMode: Image.PreserveAspectFit; asynchronous: true; cache: true }
                    },
                    Text { text: root.copy.screenshot || "REAL APP SCREEN"; color: Theme.primary; font.pixelSize: Typography.caption; font.weight: Font.DemiBold; Layout.alignment: Qt.AlignHCenter }
                ]
            }
            AppCard {
                Layout.fillWidth: true; Layout.alignment: Qt.AlignTop; highlighted: true
                content: [
                    Text { text: (root.copy.step || "STEP {current} OF {total}").replace("{current}", root.stepIndex + 1).replace("{total}", root.step.total || 8); color: Theme.primary; font.pixelSize: Typography.caption; font.weight: Font.Bold },
                    Text { text: root.step.title || ""; color: Theme.textPrimary; font.pixelSize: Typography.h1; font.weight: Font.Bold; wrapMode: Text.WordWrap; Layout.fillWidth: true },
                    Text { text: root.step.description || ""; color: Theme.textSecondary; font.pixelSize: Typography.body; lineHeight: 1.25; wrapMode: Text.WordWrap; Layout.fillWidth: true },
                    Rectangle { Layout.fillWidth: true; implicitHeight: pathText.implicitHeight + 22; radius: Theme.radiusSmall; color: Theme.surfaceSecondary; Text { id: pathText; anchors.fill: parent; anchors.margins: 11; text: root.step.path || ""; color: Theme.primary; font.pixelSize: Typography.small; font.weight: Font.DemiBold; wrapMode: Text.WordWrap } },
                    RowLayout { Layout.fillWidth: true; AppButton { text: root.copy.back || "Back"; variant: "secondary"; available: root.stepIndex > 0; onClicked: { root.stepIndex--; root.refreshStep() } } Item { Layout.fillWidth: true } AppButton { text: root.stepIndex >= 7 ? (root.copy.restart || "Start again") : (root.copy.next || "Next"); onClicked: { root.stepIndex = root.stepIndex >= 7 ? 0 : root.stepIndex + 1; root.refreshStep() } } }
                ]
            }
        }
    }
}
