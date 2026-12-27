import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../components"
import "../dialogs"
import "../theme"

Flickable {
    id: root
    contentWidth: width
    contentHeight: content.implicitHeight + 40
    clip: true
    ScrollBar.vertical: AppScrollBar { }

    readonly property bool readyToRun: appBridge.accountsReady > 0 && appBridge.defaultListingCount > 0
    property string chosenWorkflow: "FB Old Account Fast Listings"
    property string chosenGroup: appBridge.defaultListingGroup || "Default"
    property string chosenMode: "DRAFT_PUBLISH"

    ColumnLayout {
        id: content
        width: root.width
        spacing: Spacing.lg

        PageHeader {
            Layout.fillWidth: true
            title: "Automated Listing"
            subtitle: "Your profile and listing data are already saved. Start once and let MarketSuite handle the batch."
        }

        AppCard {
            Layout.fillWidth: true
            padding: 22
            highlighted: appBridge.running
            content: [
                RowLayout {
                    Layout.fillWidth: true
                    spacing: Spacing.md
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 3
                        Text {
                            text: appBridge.running ? "Automation is running" : "Ready to list"
                            color: Theme.textPrimary
                            font.pixelSize: Typography.h1
                            font.weight: Font.Bold
                        }
                        Text {
                            text: appBridge.running
                                  ? appBridge.currentAction
                                  : "No setup questions during the run. Saved order, cover photo, location and profile are used automatically."
                            color: Theme.textSecondary
                            font.pixelSize: Typography.body
                            wrapMode: Text.WordWrap
                            Layout.fillWidth: true
                        }
                    }
                    StatusBadge { status: appBridge.paused ? "Paused" : appBridge.running ? "Running" : root.readyToRun ? "Ready" : "Setup Needed" }
                },

                GridLayout {
                    Layout.fillWidth: true
                    columns: root.width >= 760 ? 3 : 1
                    columnSpacing: Spacing.sm
                    rowSpacing: Spacing.sm

                    Rectangle {
                        Layout.fillWidth: true; implicitHeight: 76; radius: Theme.radius
                        color: Theme.surfaceSecondary; border.color: Theme.border
                        Column { anchors.centerIn: parent; spacing: 3
                            Text { anchors.horizontalCenter: parent.horizontalCenter; text: appBridge.selectedAccountCount > 0 ? appBridge.selectedAccountCount : appBridge.accountsReady; color: Theme.textPrimary; font.pixelSize: 24; font.weight: Font.Bold }
                            Text { anchors.horizontalCenter: parent.horizontalCenter; text: "Saved profile" + ((appBridge.selectedAccountCount > 1 || (appBridge.selectedAccountCount === 0 && appBridge.accountsReady > 1)) ? "s" : ""); color: Theme.textMuted; font.pixelSize: Typography.caption }
                        }
                    }
                    Rectangle {
                        Layout.fillWidth: true; implicitHeight: 76; radius: Theme.radius
                        color: Theme.surfaceSecondary; border.color: Theme.border
                        Column { anchors.centerIn: parent; spacing: 3
                            Text { anchors.horizontalCenter: parent.horizontalCenter; text: appBridge.defaultListingCount; color: Theme.textPrimary; font.pixelSize: 24; font.weight: Font.Bold }
                            Text { anchors.horizontalCenter: parent.horizontalCenter; text: "Listings ready"; color: Theme.textMuted; font.pixelSize: Typography.caption }
                        }
                    }
                    Rectangle {
                        Layout.fillWidth: true; implicitHeight: 76; radius: Theme.radius
                        color: Theme.surfaceSecondary; border.color: Theme.border
                        Column { anchors.centerIn: parent; spacing: 3
                            Text { anchors.horizontalCenter: parent.horizontalCenter; text: appBridge.defaultListingGroup; color: Theme.textPrimary; font.pixelSize: Typography.h3; font.weight: Font.DemiBold; elide: Text.ElideRight; width: Math.min(220, implicitWidth) }
                            Text { anchors.horizontalCenter: parent.horizontalCenter; text: "Saved listing data"; color: Theme.textMuted; font.pixelSize: Typography.caption }
                        }
                    }
                },

                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: 54
                    radius: Theme.radius
                    color: Theme.operationalSurface
                    border.color: Theme.border
                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 16
                        anchors.rightMargin: 16
                        spacing: 8
                        Text { text: "Draft all"; color: Theme.textSecondary; font.weight: Font.DemiBold }
                        Text { text: "→"; color: Theme.textMuted }
                        Text { text: "Open all drafts"; color: Theme.textSecondary; font.weight: Font.DemiBold }
                        Text { text: "→"; color: Theme.textMuted }
                        Text { text: "Add locations"; color: Theme.textSecondary; font.weight: Font.DemiBold }
                        Text { text: "→"; color: Theme.textMuted }
                        Text { text: "Publish batch"; color: Theme.textPrimary; font.weight: Font.Bold }
                        Item { Layout.fillWidth: true }
                        Text { visible: root.width > 900; text: "Hands-free"; color: Theme.success; font.weight: Font.DemiBold }
                    }
                }
            ]
        }

        AppCard {
            visible: !appBridge.running
            Layout.fillWidth: true
            padding: 20
            content: [
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: Spacing.md
                    Text {
                        text: "Listing Workflows & Action Types"
                        color: Theme.textPrimary
                        font.pixelSize: Typography.h2
                        font.weight: Font.Bold
                    }
                    GridLayout {
                        Layout.fillWidth: true
                        columns: root.width >= 800 ? 3 : 1
                        columnSpacing: Spacing.md
                        rowSpacing: Spacing.sm

                        ColumnLayout {
                            Layout.fillWidth: true
                            Text { text: "Automation Workflow Type"; color: Theme.textSecondary; font.pixelSize: Typography.small }
                            AppComboBox {
                                id: workflowCombo
                                Layout.fillWidth: true
                                textRole: "text"
                                valueRole: "value"
                                model: appBridge.allAutomationTypes
                                onCurrentValueChanged: {
                                    root.chosenWorkflow = String(currentValue || "FB Old Account Fast Listings")
                                }
                            }
                        }

                        ColumnLayout {
                            Layout.fillWidth: true
                            Text { text: "Listing Data Group"; color: Theme.textSecondary; font.pixelSize: Typography.small }
                            AppComboBox {
                                id: groupCombo
                                Layout.fillWidth: true
                                model: appBridge.listingGroups
                                onCurrentTextChanged: {
                                    root.chosenGroup = currentText || "Default"
                                }
                            }
                        }

                        ColumnLayout {
                            Layout.fillWidth: true
                            Text { text: "Execution Mode"; color: Theme.textSecondary; font.pixelSize: Typography.small }
                            AppComboBox {
                                id: execModeCombo
                                Layout.fillWidth: true
                                textRole: "text"
                                valueRole: "value"
                                model: [
                                    { text: "Draft First, then Publish (Recommended)", value: "DRAFT_PUBLISH" },
                                    { text: "Direct Automatic", value: "AUTOMATIC" },
                                    { text: "Save Drafts Only", value: "DRAFT_ONLY" }
                                ]
                                onCurrentValueChanged: {
                                    root.chosenMode = String(currentValue || "DRAFT_PUBLISH")
                                }
                            }
                        }
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: 48
                        radius: Theme.radiusSmall
                        color: Theme.surfaceSecondary
                        border.color: Theme.border
                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 12
                            anchors.rightMargin: 12
                            spacing: Spacing.sm
                            Text {
                                text: "Workflow Summary: "
                                color: Theme.textPrimary
                                font.weight: Font.DemiBold
                                font.pixelSize: Typography.small
                            }
                            Text {
                                text: workflowCombo.model && workflowCombo.currentIndex >= 0 && workflowCombo.model[workflowCombo.currentIndex] ? workflowCombo.model[workflowCombo.currentIndex].description : ""
                                color: Theme.textSecondary
                                font.pixelSize: Typography.small
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                            }
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: Spacing.md
                        AppButton {
                            text: "Edit Listing Data"
                            variant: "secondary"
                            onClicked: itemData.openForGroup(root.chosenGroup)
                        }
                        Item { Layout.fillWidth: true }
                        AppButton {
                            text: "START " + root.chosenWorkflow.toUpperCase()
                            Layout.preferredWidth: 260
                            available: appBridge.accountsReady > 0
                            onClicked: {
                                var selectedItem = workflowCombo.model && workflowCombo.currentIndex >= 0 ? workflowCombo.model[workflowCombo.currentIndex] : null
                                if (selectedItem && selectedItem.destructive) {
                                    confirmDestructiveDialog.open()
                                } else {
                                    appBridge.startAutomationType(root.chosenGroup, root.chosenMode, root.chosenWorkflow, true)
                                }
                            }
                        }
                    }
                }
            ]
        }

        ProgressCard {
            visible: appBridge.running || appBridge.totalListings > 0
            Layout.fillWidth: true
            title: appBridge.stage
            current: appBridge.stage === "Creating Drafts" || appBridge.stage === "Opening Drafts" ? appBridge.draftsSaved : appBridge.published
            total: appBridge.totalListings
            action: appBridge.currentAccount ? appBridge.currentAccount + "  •  " + appBridge.currentAction : appBridge.currentAction
            leftText: "✓ " + appBridge.published + " published"
            rightText: appBridge.waiting + " waiting  •  " + appBridge.needsAttention + " attention"
        }

        GridLayout {
            visible: appBridge.running || appBridge.totalListings > 0
            Layout.fillWidth: true
            columns: root.width >= 760 ? 4 : 2
            columnSpacing: Spacing.sm
            rowSpacing: Spacing.sm

            RunMetric { title: "Drafts"; value: appBridge.draftsSaved; hint: "saved" }
            RunMetric { title: "Locations"; value: appBridge.automationMetrics.locationsVerified === undefined || appBridge.automationMetrics.locationsVerified === null ? 0 : appBridge.automationMetrics.locationsVerified; hint: "prepared" }
            RunMetric { title: "Published"; value: appBridge.published; hint: "verified" }
            RunMetric { title: "Attention"; value: appBridge.needsAttention; hint: "only if needed"; warning: appBridge.needsAttention > 0 }
        }

        RowLayout {
            visible: appBridge.running
            Layout.fillWidth: true
            spacing: Spacing.sm
            AppButton {
                Layout.fillWidth: true
                text: appBridge.paused ? "Resume" : "Pause"
                variant: "secondary"
                onClicked: appBridge.togglePauseAutomation()
            }
            AppButton {
                Layout.preferredWidth: 180
                text: "Stop Safely"
                variant: "danger"
                onClicked: appBridge.stopAutomation()
            }
        }
    }

    component RunMetric: Rectangle {
        property string title: ""
        property var value: 0
        property string hint: ""
        property bool warning: false
        Layout.fillWidth: true
        implicitHeight: 86
        radius: Theme.radius
        color: Theme.surfaceSecondary
        border.color: warning ? Theme.warning : Theme.border
        Column {
            anchors.centerIn: parent
            spacing: 2
            Text { anchors.horizontalCenter: parent.horizontalCenter; text: String(value); color: warning ? Theme.warning : Theme.textPrimary; font.pixelSize: 24; font.weight: Font.Bold }
            Text { anchors.horizontalCenter: parent.horizontalCenter; text: title; color: Theme.textSecondary; font.pixelSize: Typography.small; font.weight: Font.DemiBold }
            Text { anchors.horizontalCenter: parent.horizontalCenter; text: hint; color: Theme.textMuted; font.pixelSize: Typography.caption }
        }
    }

    AppDialog {
        id: confirmDestructiveDialog
        anchors.centerIn: parent
        title: "Confirm " + root.chosenWorkflow
        contentItem: ColumnLayout {
            width: 380
            spacing: Spacing.md
            Text {
                text: "Are you sure you want to run '" + root.chosenWorkflow + "'? This action may permanently delete or modify your Marketplace items."
                color: Theme.warning
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
            }
            RowLayout {
                Layout.alignment: Qt.AlignRight
                AppButton { text: "Cancel"; variant: "ghost"; onClicked: confirmDestructiveDialog.reject() }
                AppButton {
                    text: "Proceed"; variant: "danger"
                    onClicked: {
                        confirmDestructiveDialog.accept()
                        appBridge.startAutomationType(root.chosenGroup, root.chosenMode, root.chosenWorkflow, true)
                    }
                }
            }
        }
    }

    ItemDataWorkspace { id: itemData; anchors.centerIn: parent }
}
