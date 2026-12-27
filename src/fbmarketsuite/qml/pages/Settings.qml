import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../components"
import "../dialogs"
import "../theme"

Flickable {
    id: root
    contentWidth: width
    contentHeight: content.implicitHeight + 36
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: AppScrollBar { }

    ColumnLayout {
        id: content
        width: root.width
        spacing: Spacing.lg

        PageHeader {
            Layout.fillWidth: true
            title: "Settings"
            subtitle: "Common controls first. Technical options stay clear and contained."
        }

        GridLayout {
            Layout.fillWidth: true
            columns: root.width > 820 ? 2 : 1
            columnSpacing: Spacing.md
            rowSpacing: Spacing.md

            AppCard {
                Layout.fillWidth: true; Layout.fillHeight: true
                content: [
                    RowLayout { Layout.fillWidth: true; AppIcon { tile: true; active: true; source: appBridge.assetUrl("fluent_emoji_3d/bell.png"); width: 34; height: 34 } Text { text: "Notifications"; color: Theme.textPrimary; font.family: Typography.family; font.pixelSize: Typography.h2; font.weight: Font.DemiBold } Item { Layout.fillWidth: true } },
                    AppCheckBox { id: voice; text: "Use voice alerts"; checked: appBridge.voiceAlerts },
                    AppCheckBox { id: voiceErrors; text: "Speak when an error needs attention"; checked: appBridge.voiceErrors },
                    AppCheckBox { id: warnings; text: "Speak important warnings"; checked: appBridge.voiceWarnings },
                    AppCheckBox { id: completion; text: "Speak when all work finishes"; checked: appBridge.voiceCompletion },
                    Text { text: "Voice volume  " + Math.round(volume.value) + "%"; color: Theme.textSecondary; font.family: Typography.family; font.pixelSize: Typography.small },
                    AppSlider { id: volume; Layout.fillWidth: true; from: 0; to: 100; stepSize: 5; value: appBridge.voiceVolume },
                    AppButton { text: "Test Voice"; variant: "secondary"; onClicked: appBridge.testVoice() }
                ]
            }

            AppCard {
                Layout.fillWidth: true; Layout.fillHeight: true
                content: [
                    RowLayout { Layout.fillWidth: true; AppIcon { tile: true; active: true; source: appBridge.assetUrl("fluent_emoji_3d/running.png"); width: 34; height: 34 } Text { text: "Automation"; color: Theme.textPrimary; font.family: Typography.family; font.pixelSize: Typography.h2; font.weight: Font.DemiBold } Item { Layout.fillWidth: true } },
                    Text { text: "Delay between published listings"; color: Theme.textSecondary; font.family: Typography.family; font.pixelSize: Typography.small },
                    AppSpinBox { id: delayTenths; Layout.fillWidth: true; from: 5; to: 20; stepSize: 1; value: Math.round(appBridge.publishDelay * 10); textFromValue: function(value) { return (value / 10).toFixed(1) + " seconds" } },
                    Text { text: "The configured value is passed to the existing runner. This screen does not change automation timing rules."; color: Theme.textMuted; font.family: Typography.family; font.pixelSize: Typography.caption; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                ]
            }

            AppCard {
                Layout.fillWidth: true; Layout.fillHeight: true
                content: [
                    RowLayout { Layout.fillWidth: true; AppIcon { tile: true; active: true; source: appBridge.assetUrl("fluent_emoji_3d/dashboard.png"); width: 34; height: 34 } Text { text: "Appearance"; color: Theme.textPrimary; font.family: Typography.family; font.pixelSize: Typography.h2; font.weight: Font.DemiBold } Item { Layout.fillWidth: true } },
                    Text { text: "Theme"; color: Theme.textSecondary; font.family: Typography.family; font.pixelSize: Typography.small },
                    AppComboBox {
                        id: theme
                        Layout.fillWidth: true
                        textRole: "text"
                        valueRole: "value"
                        model: [
                            { text: "Professional Dark", value: "DARK" },
                            { text: "Professional Light", value: "LIGHT" },
                            { text: "Lashary Azure Blue", value: "AZURE" }
                        ]
                        Component.onCompleted: {
                            var current = String(appBridge.themeMode || "DARK").toUpperCase()
                            for (var i = 0; i < model.length; i++) {
                                if (model[i].value === current || (current === "SYSTEM" && model[i].value === "DARK")) {
                                    currentIndex = i
                                    break
                                }
                            }
                        }
                        onActivated: {
                            Theme.mode = currentValue
                            Theme.light = currentValue === "LIGHT"
                            Theme.azure = currentValue === "AZURE"
                        }
                    },
                    Text { text: "Visual quality"; color: Theme.textSecondary; font.family: Typography.family; font.pixelSize: Typography.small },
                    AppComboBox { id: visualQuality; Layout.fillWidth: true; textRole: "text"; valueRole: "value"; model: [{text:"Auto",value:"AUTO"},{text:"Balanced",value:"BALANCED"},{text:"Performance",value:"PERFORMANCE"},{text:"Highest Quality",value:"HIGHEST"}]; Component.onCompleted: { for(var i=0;i<model.length;i++) if(model[i].value === (appBridge.settingsSnapshot.visual_quality || "AUTO")) currentIndex=i } onActivated: Theme.visualQuality = currentValue },
                    AppCheckBox { id: reduceMotion; text: "Reduce motion"; checked: appBridge.settingsSnapshot.reduce_motion === true; onToggled: Theme.reducedMotion = checked },
                    Text { text: visualQuality.currentValue === "HIGHEST" ? "Highest Quality enables rich glass depth, shadows, and smooth motion." : "Auto balances visual depth for this computer. Performance optimizes for efficiency."; color: Theme.textMuted; font.family: Typography.family; font.pixelSize: Typography.caption; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                ]
            }

            AppCard {
                Layout.fillWidth: true; Layout.fillHeight: true
                content: [
                    Text { text: "Browser paths"; color: Theme.textPrimary; font.pixelSize: Typography.h2; font.weight: Font.DemiBold },
                    Text { text: "Leave blank for automatic Chrome or Edge detection."; color: Theme.textMuted; font.pixelSize: Typography.caption; wrapMode: Text.WordWrap; Layout.fillWidth: true },
                    AppTextField { id: chromePath; Layout.fillWidth: true; label: "Chrome"; placeholderText: "Automatic"; text: appBridge.settingsSnapshot.custom_chrome_path || "" },
                    AppTextField { id: edgePath; Layout.fillWidth: true; label: "Edge"; placeholderText: "Automatic"; text: appBridge.settingsSnapshot.custom_edge_path || "" },
                    AppTextField { id: ixPath; Layout.fillWidth: true; label: "iXBrowser"; placeholderText: "Optional"; text: appBridge.settingsSnapshot.custom_ixbrowser_path || "" }
                ]
            }

            AppCard {
                Layout.fillWidth: true; Layout.fillHeight: true
                content: [
                    Text { text: "Runner defaults"; color: Theme.textPrimary; font.pixelSize: Typography.h2; font.weight: Font.DemiBold },
                    Text { text: "Accounts at once"; color: Theme.textSecondary; font.pixelSize: Typography.small },
                    AppSpinBox { id: batchSize; Layout.fillWidth: true; from: 1; to: 20; value: Number(appBridge.settingsSnapshot.batch_size || 3) },
                    Text { text: "Default run"; color: Theme.textSecondary; font.pixelSize: Typography.small },
                    AppComboBox { id: executionMode; Layout.fillWidth: true; textRole: "text"; valueRole: "value"; model: [{text:"Create drafts, set locations, publish",value:"DRAFT_PUBLISH"},{text:"Save drafts only",value:"DRAFTS"},{text:"Prepare for review",value:"REVIEW"},{text:"Publish automatically",value:"AUTOMATIC"}]; Component.onCompleted: { for(var i=0;i<model.length;i++) if(model[i].value === appBridge.settingsSnapshot.automation_execution_mode) currentIndex=i } },
                    Text { text: "Publish style"; color: Theme.textSecondary; font.pixelSize: Typography.small },
                    AppComboBox { id: publishStrategy; Layout.fillWidth: true; textRole: "text"; valueRole: "value"; model: [{text:"Publish all together",value:"batch"},{text:"Publish one by one",value:"one_by_one"}]; Component.onCompleted: currentIndex = appBridge.settingsSnapshot.publish_strategy === "one_by_one" ? 1 : 0 },
                    Text { text: "Maximum steps"; color: Theme.textSecondary; font.pixelSize: Typography.small },
                    AppSpinBox { id: maxActions; Layout.fillWidth: true; from: 1; to: 200; value: Number(appBridge.settingsSnapshot.automation_max_actions || 10) },
                    Text { text: "Optional extra wait per step"; color: Theme.textSecondary; font.pixelSize: Typography.small },
                    AppSpinBox { id: slowMo; Layout.fillWidth: true; from: 0; to: 2000; stepSize: 50; value: Number(appBridge.settingsSnapshot.automation_slow_mo_ms === undefined || appBridge.settingsSnapshot.automation_slow_mo_ms === null ? 0 : appBridge.settingsSnapshot.automation_slow_mo_ms); textFromValue: function(value) { return value + " ms" } },
                    AppCheckBox { id: evidence; text: "Save screenshots when a run fails"; checked: appBridge.settingsSnapshot.capture_automation_evidence !== false }
                ]
            }

            AppCard {
                Layout.fillWidth: true; Layout.fillHeight: true
                content: [
                    Text { text: "Connection"; color: Theme.textPrimary; font.pixelSize: Typography.h2; font.weight: Font.DemiBold },
                    Text { text: "Add, test, remove, or disable a proxy without leaving the QML workspace."; color: Theme.textMuted; font.pixelSize: Typography.caption; wrapMode: Text.WordWrap; Layout.fillWidth: true },
                    AppButton { text: "Open Proxy Settings"; variant: "secondary"; onClicked: proxyDialog.openSettings() }
                ]
            }

            AppCard {
                Layout.fillWidth: true; Layout.fillHeight: true
                content: [
                    Text { text: "Setup check"; color: Theme.textPrimary; font.pixelSize: Typography.h2; font.weight: Font.DemiBold },
                    Text { text: "Read-only checks for this app, browser availability, storage and credential protection."; color: Theme.textMuted; font.pixelSize: Typography.caption; wrapMode: Text.WordWrap; Layout.fillWidth: true },
                    AppButton { text: "Check My Setup"; variant: "secondary"; onClicked: appBridge.runSystemCheck() },
                    ListView {
                        Layout.fillWidth: true; Layout.preferredHeight: appBridge.diagnosticResults.length ? 190 : 0; visible: appBridge.diagnosticResults.length > 0
                        model: appBridge.diagnosticResults; clip: true; spacing: 5; ScrollBar.vertical: AppScrollBar { }
                        delegate: RowLayout { required property var modelData; width: ListView.view.width; spacing: 8; StatusBadge { status: modelData.state } Text { text: modelData.name + " — " + modelData.message; color: Theme.textSecondary; font.pixelSize: Typography.caption; wrapMode: Text.WordWrap; Layout.fillWidth: true } }
                    }
                ]
            }

            AppCard {
                Layout.fillWidth: true; Layout.fillHeight: true
                content: [
                    RowLayout { Layout.fillWidth: true; AppIcon { tile: true; active: true; source: appBridge.assetUrl("fluent_emoji_3d/scrape_data.png"); width: 34; height: 34 } Text { text: "Storage"; color: Theme.textPrimary; font.family: Typography.family; font.pixelSize: Typography.h2; font.weight: Font.DemiBold } Item { Layout.fillWidth: true } },
                    Text { text: "Temporary and browser data  ·  " + appBridge.storageSummary; color: Theme.textSecondary; font.family: Typography.family; font.pixelSize: Typography.body },
                    RowLayout { Layout.fillWidth: true; AppButton { text: "Clean Temporary Files"; variant: "secondary"; onClicked: appBridge.cleanTemporaryFiles() } AppButton { text: "Clear Browser Cache"; variant: "ghost"; onClicked: appBridge.clearBrowserCache() } },
                    Text { text: "Saved accounts, listing data and permanent browser profiles are never deleted by temporary cleanup."; color: Theme.textMuted; font.family: Typography.family; font.pixelSize: Typography.caption; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                ]
            }
        }

        AppCard {
            Layout.fillWidth: true; cardColor: Theme.glassInteractive; padding: 12
            content: [
                RowLayout {
                    Layout.fillWidth: true
                    Text { text: "Changes are stored only when you choose Save Changes."; color: Theme.textMuted; font.pixelSize: Typography.caption; Layout.fillWidth: true }
                    AppButton {
                        text: "Save Changes"
                        onClicked: {
                            var selectedTheme = theme.currentValue || "DARK"
                            Theme.mode = selectedTheme
                            Theme.light = selectedTheme === "LIGHT"
                            Theme.azure = selectedTheme === "AZURE"
                            appBridge.saveSettings(voice.checked, warnings.checked, completion.checked, Math.round(volume.value), delayTenths.value / 10, selectedTheme)
                            Theme.visualQuality = visualQuality.currentValue
                            appBridge.saveAdvancedSettings({custom_chrome_path:chromePath.text,custom_edge_path:edgePath.text,custom_ixbrowser_path:ixPath.text,batch_size:batchSize.value,batch_delay_seconds:delayTenths.value/10,automation_execution_mode:executionMode.currentValue,publish_strategy:publishStrategy.currentValue,automation_max_actions:maxActions.value,automation_slow_mo_ms:slowMo.value,capture_automation_evidence:evidence.checked,theme:selectedTheme,color_grade:"NORMAL",visual_quality:visualQuality.currentValue,reduce_motion:reduceMotion.checked,voice_alerts:voice.checked,voice_errors:voiceErrors.checked,voice_warnings:warnings.checked,voice_completion:completion.checked,voice_volume:Math.round(volume.value)})
                        }
                    }
                }
            ]
        }
    }
    ProxySettingsDialog { id: proxyDialog; anchors.centerIn: parent }
}
