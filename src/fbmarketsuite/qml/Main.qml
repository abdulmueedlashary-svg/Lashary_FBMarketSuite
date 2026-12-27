import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "components"
import "dialogs"
import "pages"
import "theme"

Rectangle {
    id: root
    objectName: "qmlWorkspace"
    color: Theme.background
    property int pageIndex: 0
    property bool userCollapsed: false
    property bool compact: width < 1120 || userCollapsed
    property var completionData: ({})
    property bool exitConfirmationVisible: false
    readonly property int pageCount: pages.length
    readonly property int outerMargin: width < 1200 || height < 750 ? 0 : 6
    readonly property var pages: [
        { title: "Dashboard", shortTitle: "Home", section: "WORKSPACE", icon: "fluent_emoji_3d/dashboard.png" },
        { title: "Accounts", shortTitle: "Accounts", section: "WORKSPACE", icon: "fluent_emoji_3d/accounts.png" },
        { title: "Item Listings", shortTitle: "Items", section: "AUTOMATION", icon: "fluent_emoji_3d/item_listings.png" },
        { title: "Vehicle Listings", shortTitle: "Vehicles", section: "AUTOMATION", icon: "fluent_emoji_3d/vehicle_listings.png" },
        { title: "Property Listings", shortTitle: "Property", section: "AUTOMATION", icon: "fluent_emoji_3d/property_listings.png" },
        { title: "Like & Comment", shortTitle: "Engagement", section: "AUTOMATION", icon: "fluent_emoji_3d/like_comment.png" },
        { title: "Scrape Data", shortTitle: "Scraping", section: "AUTOMATION", icon: "fluent_emoji_3d/scrape_data.png" },
        { title: "Job History", shortTitle: "History", section: "ACTIVITY", icon: "fluent_emoji_3d/job_history.png" },
        { title: "Restrictions", shortTitle: "Restrictions", section: "ACTIVITY", icon: "fluent_emoji_3d/shield.png" },
        { title: "Application Logs", shortTitle: "Logs", section: "ACTIVITY", icon: "fluent_emoji_3d/logs.png" },
        { title: "Settings", shortTitle: "Settings", section: "SYSTEM", icon: "fluent_emoji_3d/settings.png" },
        { title: "Contact & Support", shortTitle: "Support", section: "SYSTEM", icon: "fluent_emoji_3d/support.png" },
        { title: "How to Use", shortTitle: "Guide", section: "SYSTEM", icon: "fluent_emoji_3d/how_to_use.png" },
        { title: "About", shortTitle: "About", section: "SYSTEM", icon: "fluent_emoji_3d/check.png" }
    ]
    readonly property var paletteCommands: [
        { title: "Open Dashboard", group: "Navigate", shortcut: "Ctrl+1", page: 0 },
        { title: "Open Accounts", group: "Navigate", shortcut: "Ctrl+2", page: 1 },
        { title: "Create Item Listings", group: "Marketplace", shortcut: "Ctrl+3", page: 2 },
        { title: "Create Vehicle Listing", group: "Marketplace", shortcut: "", page: 3 },
        { title: "Create Property Listing", group: "Marketplace", shortcut: "", page: 4 },
        { title: "Open Like & Comment", group: "Tools", shortcut: "", page: 5 },
        { title: "Scrape Marketplace Data", group: "Tools", shortcut: "", page: 6 },
        { title: "View Job History", group: "Review", shortcut: "Ctrl+4", page: 7 },
        { title: "Review Restrictions", group: "Safety", shortcut: "", page: 8 },
        { title: "Open Application Logs", group: "System", shortcut: "", page: 9 },
        { title: "Open Settings", group: "System", shortcut: "Ctrl+,", page: 10 },
        { title: "Contact Support", group: "Help", shortcut: "", page: 11 },
        { title: "Read How to Use", group: "Help", shortcut: "F1", page: 12 },
        { title: "About FBMarketSuite", group: "Help", shortcut: "", page: 13 }
    ]

    function goTo(index) {
        if (index < 0 || index >= pages.length)
            return
        pageIndex = index
    }

    function syncTheme() {
        var rawMode = String(appBridge.themeMode || "DARK").toUpperCase()
        Theme.mode = rawMode === "LIGHT" ? "LIGHT" : (rawMode === "AZURE" || rawMode === "BLUE" ? "AZURE" : "DARK")
        Theme.light = Theme.mode === "LIGHT"
        Theme.azure = Theme.mode === "AZURE"
        Theme.reducedMotion = appBridge.settingsSnapshot.reduce_motion === true
        Theme.visualQuality = appBridge.settingsSnapshot.visual_quality || "AUTO"
    }

    Keys.onPressed: function(event) {
        if ((event.modifiers & Qt.ControlModifier) && event.key === Qt.Key_K) {
            commandPalette.open()
            event.accepted = true
        } else if ((event.modifiers & Qt.ControlModifier) && event.key >= Qt.Key_1 && event.key <= Qt.Key_8) {
            root.goTo(event.key - Qt.Key_1)
            event.accepted = true
        } else if (event.key === Qt.Key_F1) {
            root.goTo(12)
            event.accepted = true
        }
    }
    focus: true
    Component.onCompleted: root.syncTheme()

    Connections {
        target: appBridge
        function onSettingsChanged() { root.syncTheme() }
    }

    // Refined subtle ambient lighting
    Rectangle {
        width: Math.max(360, root.width * .45); height: width; radius: width / 2
        x: root.width - width * .62; y: -height * .55
        color: Theme.azure ? "#140284C7" : (Theme.light ? "#082563EB" : "#103B82F6")
        opacity: Theme.qualityGlowOpacity
    }
    Rectangle {
        width: Math.max(280, root.width * .34); height: width; radius: width / 2
        x: -width * .62; y: root.height - height * .48
        color: Theme.azure ? "#100EA5E9" : (Theme.light ? "#066366F1" : "#0E6366F1")
        opacity: Theme.qualityGlowOpacity * .8
    }

    Rectangle {
        id: shadowPlate
        visible: root.outerMargin > 0
        anchors.fill: parent
        anchors.margins: root.outerMargin
        radius: Theme.radiusWorkspace
        color: Theme.glassShadow
        opacity: Theme.qualityShadowOpacity
        transform: Translate { y: 4 }
    }

    Rectangle {
        id: workspace
        anchors.fill: parent
        anchors.margins: root.outerMargin
        radius: root.outerMargin > 0 ? Theme.radiusWorkspace : 0
        color: Theme.glassWorkspace
        border.width: root.outerMargin > 0 ? 1 : 0
        border.color: Theme.border
        clip: true

        Rectangle {
            anchors.fill: parent; anchors.margins: 1; radius: parent.radius > 0 ? parent.radius - 1 : 0
            opacity: Theme.qualityAccentOpacity
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: Theme.azure ? "#150EA5E9" : (Theme.light ? "#082563EB" : "#123B82F6") }
                GradientStop { position: .36; color: "transparent" }
                GradientStop { position: 1; color: Theme.azure ? "#100284C7" : (Theme.light ? "#086366F1" : "#106366F1") }
            }
        }

        RowLayout {
            anchors.fill: parent
            spacing: 0

            Rectangle {
                id: sidebar
                Layout.fillHeight: true
                Layout.preferredWidth: root.compact ? 80 : 246
                color: Theme.glassNavigation
                border.width: 0
                Behavior on Layout.preferredWidth { NumberAnimation { duration: Animation.page; easing.type: Easing.OutCubic } }

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 14
                    spacing: 7

                    RowLayout {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 56
                        spacing: 10
                        Image {
                            source: appBridge.appIconUrl
                            sourceSize.width: 84; sourceSize.height: 84
                            Layout.preferredWidth: 42; Layout.preferredHeight: 42
                            fillMode: Image.PreserveAspectFit
                        }
                        ColumnLayout {
                            visible: !root.compact
                            spacing: -1
                            Text { text: "Lashary"; color: Theme.textPrimary; font.family: Typography.family; font.pixelSize: 14; font.weight: Font.Bold }
                            Text { text: "FBMarketSuite"; color: Theme.textSecondary; font.family: Typography.family; font.pixelSize: 10; font.weight: Font.Medium; font.letterSpacing: .15 }
                        }
                        Item { Layout.fillWidth: true }
                    }

                    ListView {
                        id: navigationList
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        spacing: 3
                        model: root.pages
                        delegate: Column {
                            required property int index
                            required property var modelData
                            width: ListView.view.width
                            spacing: 3
                            readonly property bool showSection: index === 0 || root.pages[index - 1].section !== modelData.section
                            Text {
                                visible: !root.compact && parent.showSection
                                height: visible ? 20 : 0
                                text: modelData.section
                                color: Theme.textMuted; font.family: Typography.family; font.pixelSize: 9; font.weight: Font.DemiBold; font.letterSpacing: 1.1
                                leftPadding: 10; verticalAlignment: Text.AlignBottom
                            }
                            SidebarItem {
                                width: parent.width
                                text: modelData.title
                                iconSource: appBridge.assetUrl(modelData.icon)
                                compact: root.compact
                                active: index === root.pageIndex
                                onClicked: root.goTo(index)
                            }
                        }
                        ScrollBar.vertical: AppScrollBar { }
                    }

                    AppCard {
                        visible: !root.compact
                        Layout.fillWidth: true
                        padding: 12
                        cardColor: Theme.light ? "#FFFFFF" : "#A6151823"
                        highlighted: appBridge.running
                        content: [
                            RowLayout {
                                Layout.fillWidth: true
                                Rectangle { width: 8; height: 8; radius: 4; color: appBridge.running ? Theme.info : Theme.success }
                                Text { text: appBridge.running ? "Automation running" : "Systems ready"; color: Theme.textPrimary; font.family: Typography.family; font.pixelSize: 11; font.weight: Font.DemiBold; Layout.fillWidth: true }
                            },
                            Text { text: appBridge.running ? appBridge.currentAccount : "Local workspace"; color: Theme.textMuted; font.family: Typography.family; font.pixelSize: 10; elide: Text.ElideRight; Layout.fillWidth: true }
                        ]
                    }

                    Item { Layout.fillWidth: true; Layout.preferredHeight: 5 }
                    SidebarItem { Layout.fillWidth: true; text: "Sign Out"; iconSource: appBridge.assetUrl("fluent_emoji_3d/sign_out.png"); compact: root.compact; onClicked: signOutDialog.open() }
                    Text { visible: !root.compact; text: "Version " + appBridge.appVersion; color: Theme.textMuted; font.pixelSize: 10; Layout.alignment: Qt.AlignHCenter }
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 0

                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 74
                    color: Theme.glassNavigation
                    border.width: 0

                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 20
                        anchors.rightMargin: 20
                        spacing: 10

                        AppIconButton {
                            Layout.preferredWidth: 34; Layout.preferredHeight: 34
                            iconSource: appBridge.assetUrl(root.compact ? "tabler/chevron-right.svg" : "tabler/chevron-left.svg")
                            tooltip: root.compact ? "Expand navigation" : "Collapse navigation"
                            onClicked: root.userCollapsed = !root.userCollapsed
                        }

                        ColumnLayout {
                            spacing: 1
                            Layout.maximumWidth: 320
                            Text { text: root.pages[root.pageIndex].title; color: Theme.textPrimary; font.family: Typography.family; font.pixelSize: 16; font.weight: Font.DemiBold; elide: Text.ElideRight; Layout.fillWidth: true }
                            Text { text: "Lashary FBMarketSuite  /  " + root.pages[root.pageIndex].shortTitle; color: Theme.textMuted; font.family: Typography.family; font.pixelSize: 10; elide: Text.ElideRight; Layout.fillWidth: true }
                        }

                        Item { Layout.fillWidth: true }

                        StatusBadge { visible: workspace.width >= 980 && appBridge.activationCountdown.length > 0; status: (appBridge.planName || "Plan") + "  ·  " + appBridge.activationCountdown }

                        StatusBadge { visible: workspace.width < 850; status: appBridge.licenseText }

                        AppButton {
                            visible: workspace.width >= 850
                            text: "Search commands"
                            iconSource: appBridge.assetUrl("fluent_emoji_3d/search.png")
                            variant: "secondary"
                            onClicked: commandPalette.open()
                        }

                        AppIconButton {
                            Layout.preferredWidth: 36; Layout.preferredHeight: 36
                            iconSource: appBridge.assetUrl("fluent_emoji_3d/bell.png")
                            iconSize: 23
                            tooltip: appBridge.needsAttention > 0 ? appBridge.needsAttention + " items need attention" : "No new alerts"
                            iconColor: appBridge.needsAttention > 0 ? Theme.warning : Theme.textSecondary
                            onClicked: root.goTo(7)
                        }

                        StatusBadge { visible: workspace.width >= 850; status: appBridge.licenseText }

                        Rectangle {
                            width: 40; height: 40; radius: 20
                            color: Theme.surfaceSecondary; border.color: Theme.border
                            Text { anchors.centerIn: parent; text: appBridge.displayName ? appBridge.displayName.charAt(0).toUpperCase() : "U"; color: Theme.primary; font.family: Typography.family; font.weight: Font.Bold }
                        }
                    }
                }

                Item {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Loader {
                        id: pageLoader
                        anchors.fill: parent
                        anchors.margins: root.width < 1080 ? 16 : 22
                        sourceComponent: [dashboardPage, accountsPage, automationPage, vehiclePage, propertyPage, engagementPage, scrapePage, jobsPage, restrictionsPage, logsPage, settingsPage, supportPage, guidePage, aboutPage][root.pageIndex]
                        opacity: status === Loader.Ready ? 1 : 0
                        Behavior on opacity { NumberAnimation { duration: Animation.normal } }
                    }
                }

                Rectangle {
                    Layout.fillWidth: true; Layout.preferredHeight: 25
                    color: Theme.glassNavigation; border.width: 0
                    RowLayout {
                        anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14
                        Rectangle { width: 6; height: 6; radius: 3; color: appBridge.running ? Theme.info : Theme.success }
                        Text { text: appBridge.running ? appBridge.stage + " · " + appBridge.currentAction : "Ready"; color: Theme.textMuted; font.family: Typography.family; font.pixelSize: 10; elide: Text.ElideRight; Layout.fillWidth: true }
                        Text { visible: appBridge.running; text: appBridge.currentListing + " / " + appBridge.totalListings; color: Theme.textSecondary; font.pixelSize: 10 }
                    }
                }
            }
        }
    }

    Component { id: dashboardPage; Dashboard { onNavigateRequested: index => root.goTo(index) } }
    Component { id: accountsPage; Accounts {} }
    Component { id: automationPage; ListingAutomation {} }
    Component { id: vehiclePage; VehicleListings {} }
    Component { id: propertyPage; PropertyListings {} }
    Component { id: engagementPage; Engagement {} }
    Component { id: scrapePage; ScrapeData {} }
    Component { id: jobsPage; JobHistory {} }
    Component { id: restrictionsPage; Restrictions {} }
    Component { id: logsPage; Logs {} }
    Component { id: settingsPage; Settings {} }
    Component { id: guidePage; HowToUse {} }
    Component { id: supportPage; Support {} }
    Component { id: aboutPage; About {} }

    CommandPalette {
        id: commandPalette
        objectName: "commandPalette"
        anchors.centerIn: parent
        commands: root.paletteCommands
        onCommandTriggered: function(command) { root.goTo(command.page) }
    }
    Toast { id: toast; anchors.horizontalCenter: parent.horizontalCenter; z: 100 }
    DraftWarningDialog { id: decisionDialog; anchors.centerIn: parent; batchWarning: appBridge.decisionType === "batch"; onChoice: action => appBridge.resolveDecision(action) }
    CompletionDialog { id: completionDialog; anchors.centerIn: parent; summary: root.completionData }
    ConfirmationDialog { id: signOutDialog; anchors.centerIn: parent; title: "Sign out?"; message: "Your saved accounts, browser profiles, and job history will stay on this computer."; acceptText: "Sign Out"; onConfirmed: appBridge.requestSignOut() }

    Shortcut { sequence: "Ctrl+K"; onActivated: commandPalette.open() }
    Shortcut { sequence: "Ctrl+1"; onActivated: root.goTo(0) }
    Shortcut { sequence: "Ctrl+2"; onActivated: root.goTo(1) }
    Shortcut { sequence: "Ctrl+3"; onActivated: root.goTo(2) }
    Shortcut { sequence: "Ctrl+4"; onActivated: root.goTo(7) }
    Shortcut { sequence: "Ctrl+,"; onActivated: root.goTo(10) }
    Shortcut { sequence: "F1"; onActivated: root.goTo(12) }

    Connections {
        target: appBridge
        function onToastRequested(kind, message) { toast.show(kind, message) }
        function onDecisionChanged() { if (appBridge.decisionVisible) decisionDialog.open(); else decisionDialog.close() }
        function onCompletionRequested(summary) { root.completionData = summary; completionDialog.open() }
        function onSettingsChanged() { Theme.light = appBridge.themeMode === "LIGHT"; Theme.reducedMotion = appBridge.settingsSnapshot.reduce_motion === true; Theme.visualQuality = appBridge.settingsSnapshot.visual_quality || "AUTO" }
    }

    AppDialog {
        id: exitDialog; anchors.centerIn: parent; title: "Automation is still running"
        visible: root.exitConfirmationVisible
        onClosed: root.exitConfirmationVisible = false
        contentItem: ColumnLayout {
            width: 420; spacing: Spacing.md
            Text { Layout.fillWidth: true; text: "Your completed work is already saved. Keep the app open, or stop safely and exit."; color: Theme.textSecondary; wrapMode: Text.WordWrap }
            RowLayout { Layout.alignment: Qt.AlignRight; AppButton { text: "Keep Running"; variant: "ghost"; onClicked: { root.exitConfirmationVisible=false; exitDialog.close() } } AppButton { text: "Stop and Exit"; variant: "danger"; onClicked: appBridge.confirmApplicationExit(true) } }
        }
    }
}
