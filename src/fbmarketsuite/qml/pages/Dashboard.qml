import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../components"
import "../theme"

Flickable {
    id: root
    signal navigateRequested(int page)
    contentWidth: width
    contentHeight: content.implicitHeight + 32
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: AppScrollBar { }

    readonly property bool readyToRun: appBridge.accountsReady > 0 && appBridge.defaultListingCount > 0

    ColumnLayout {
        id: content
        width: root.width
        spacing: Spacing.lg

        PageHeader {
            Layout.fillWidth: true
            title: "Marketplace Automation"
            subtitle: "Set your profile and listing data once. From here, one click starts the saved batch."
            actions: [
                AppButton {
                    text: appBridge.running ? "VIEW AUTOMATION" : "START LISTING"
                    available: appBridge.running || root.readyToRun
                    onClicked: {
                        if (!appBridge.running)
                            appBridge.startListing()
                        root.navigateRequested(2)
                    }
                }
            ]
        }

        GridLayout {
            Layout.fillWidth: true
            columns: root.width >= 900 ? 4 : 2
            columnSpacing: Spacing.md
            rowSpacing: Spacing.md

            StatCard { Layout.fillWidth: true; label: "Profiles"; value: String(appBridge.accountsReady); note: "saved"; valueColor: Theme.info; iconSource: appBridge.assetUrl("fluent_emoji_3d/accounts.png") }
            StatCard { Layout.fillWidth: true; label: "Listings Ready"; value: String(appBridge.defaultListingCount); note: appBridge.defaultListingGroup; valueColor: Theme.accentSecondary; iconSource: appBridge.assetUrl("fluent_emoji_3d/item_listings.png") }
            StatCard { Layout.fillWidth: true; label: "Published"; value: String(appBridge.publishedTotal); note: "verified total"; valueColor: Theme.success; iconSource: appBridge.assetUrl("fluent_emoji_3d/check.png") }
            StatCard { Layout.fillWidth: true; label: "Attention"; value: String(appBridge.attentionTotal); note: appBridge.attentionTotal ? "review only failed items" : "nothing waiting"; valueColor: appBridge.attentionTotal ? Theme.warning : Theme.success; iconSource: appBridge.assetUrl("fluent_emoji_3d/bell.png") }
        }

        AppCard {
            Layout.fillWidth: true
            padding: 22
            highlighted: appBridge.running
            content: [
                RowLayout {
                    Layout.fillWidth: true
                    spacing: Spacing.lg

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 6
                        Text {
                            text: appBridge.running ? "Automation running" : root.readyToRun ? "Ready to list" : "One-time setup needed"
                            color: Theme.textPrimary
                            font.pixelSize: Typography.h1
                            font.weight: Font.Bold
                        }
                        Text {
                            Layout.fillWidth: true
                            text: appBridge.running
                                  ? appBridge.currentAction
                                  : root.readyToRun
                                    ? appBridge.defaultListingCount + " listing" + (appBridge.defaultListingCount === 1 ? "" : "s") + " will use your saved order, cover photos, location and Marketplace profile."
                                    : "Add a Marketplace profile and listing data once. You will not be asked to organize the batch again when you run it."
                            color: Theme.textSecondary
                            font.pixelSize: Typography.body
                            wrapMode: Text.WordWrap
                        }

                        RowLayout {
                            visible: root.readyToRun || appBridge.running
                            spacing: 8
                            Text { text: "Draft all"; color: Theme.textMuted; font.weight: Font.DemiBold }
                            Text { text: "→"; color: Theme.textMuted }
                            Text { text: "Open drafts"; color: Theme.textMuted; font.weight: Font.DemiBold }
                            Text { text: "→"; color: Theme.textMuted }
                            Text { text: "Locations"; color: Theme.textMuted; font.weight: Font.DemiBold }
                            Text { text: "→"; color: Theme.textMuted }
                            Text { text: "Publish"; color: Theme.textPrimary; font.weight: Font.Bold }
                        }
                    }

                    ColumnLayout {
                        Layout.preferredWidth: 210
                        spacing: Spacing.sm
                        StatusBadge { Layout.alignment: Qt.AlignRight; status: appBridge.paused ? "Paused" : appBridge.running ? "Running" : root.readyToRun ? "Ready" : "Setup Needed" }
                        AppButton {
                            Layout.fillWidth: true
                            text: appBridge.running ? "Open Live Run" : "START LISTING"
                            available: appBridge.running || root.readyToRun
                            onClicked: {
                                if (!appBridge.running)
                                    appBridge.startListing()
                                root.navigateRequested(2)
                            }
                        }
                        AppButton {
                            Layout.fillWidth: true
                            text: root.readyToRun ? "Edit Listing Data" : "Open Setup"
                            variant: "secondary"
                            onClicked: root.navigateRequested(root.readyToRun ? 2 : (appBridge.accountsReady > 0 ? 2 : 1))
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
            action: appBridge.currentAction
            leftText: "✓ " + appBridge.published + " published"
            rightText: appBridge.waiting + " waiting  •  " + appBridge.needsAttention + " attention"
        }

        AppCard {
            visible: appBridge.attentionTotal > 0 && !appBridge.running
            Layout.fillWidth: true
            cardColor: Theme.warningSurface
            content: [
                RowLayout {
                    Layout.fillWidth: true
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 2
                        Text { text: "Some listings need attention"; color: Theme.textPrimary; font.pixelSize: Typography.h3; font.weight: Font.DemiBold }
                        Text { text: "Completed listings stay completed. Review only the items that failed or could not be matched."; color: Theme.textSecondary; font.pixelSize: Typography.small; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    }
                    AppButton { text: "View Activity"; variant: "secondary"; onClicked: root.navigateRequested(7) }
                }
            ]
        }
    }
}
