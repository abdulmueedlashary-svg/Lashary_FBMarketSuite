import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import QtQuick.Dialogs
import "../components"
import "../theme"

Item {
    id: root
    property string editId: ""
    property string removeId: ""
    property string cookieValidationText: ""
    property bool cookieValid: false

    function resetEditor() {
        editId = ""
        profileName.text = ""
        subName.text = "Default"
        loginMethod.currentIndex = 0
        usernameField.text = ""
        passwordField.text = ""
        cookie.text = ""
        cookieValidationText = ""
        cookieValid = false
        var groups = appBridge.accountGroups
        groupSelect.model = groups
        groupSelect.currentIndex = 0
        browserSelect.currentIndex = 0
    }

    function editAccount(id) {
        var data = appBridge.accountEditorData(id)
        editId = id
        profileName.text = data.name || ""
        subName.text = data.sub_name || "Default"
        var method = data.login_method || "cookies"
        loginMethod.currentIndex = method === "browser" ? 1 : (method === "credentials" ? 2 : 0)
        usernameField.text = data.username || ""
        passwordField.text = ""
        cookie.text = data.cookies || ""
        var groups = appBridge.accountGroups
        groupSelect.model = groups
        var gIdx = groups.indexOf(data.group || "Default Group")
        groupSelect.currentIndex = Math.max(0, gIdx)
        var browsers = ["auto", "chrome", "edge", "ixbrowser", "manual"]
        var bIdx = browsers.indexOf(data.browser || "auto")
        browserSelect.currentIndex = Math.max(0, bIdx)
        if (data.cookies) {
            checkCookieInput(data.cookies)
        } else {
            cookieValidationText = ""
            cookieValid = false
        }
        accountDialog.open()
    }

    function checkCookieInput(text) {
        if (!text || !text.trim()) {
            cookieValidationText = ""
            cookieValid = false
            return
        }
        var res = appBridge.validateCookiesInput(text)
        cookieValid = Boolean(res.ok)
        cookieValidationText = String(res.message || "")
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: Spacing.lg

        PageHeader {
            Layout.fillWidth: true
            title: "Marketplace Profiles"
            subtitle: "Add profiles with cookies, browser sign-in, or credentials. Select once; Start Listing will reuse them automatically."
            actions: [
                AppButton {
                    text: "Add Profile"
                    iconSource: appBridge.assetUrl("fluent_emoji_3d/accounts.png")
                    onClicked: { root.resetEditor(); accountDialog.open() }
                }
            ]
        }

        AppCard {
            Layout.fillWidth: true
            padding: 18
            content: [
                RowLayout {
                    Layout.fillWidth: true
                    spacing: Spacing.md
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 3
                        Text { text: "Marketplace profile management"; color: Theme.textPrimary; font.pixelSize: Typography.h3; font.weight: Font.DemiBold }
                        Text {
                            Layout.fillWidth: true
                            text: "Paste Facebook cookies or sign in once through the browser. Automation will reuse your saved session automatically."
                            color: Theme.textSecondary
                            font.pixelSize: Typography.small
                            wrapMode: Text.WordWrap
                        }
                    }
                    StatusBadge { status: appBridge.accountsReady > 0 ? (appBridge.accountsReady + " Ready") : "Setup Needed" }
                }
            ]
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: Spacing.sm
            AppTextField {
                id: search
                Layout.fillWidth: true
                label: "Search profiles"
                placeholderText: "Search by profile name or username"
            }
            AppButton { text: "Refresh"; variant: "secondary"; Layout.alignment: Qt.AlignBottom; onClicked: appBridge.refresh() }
        }

        ListView {
            id: list
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 10
            clip: true
            model: appBridge.accountModel
            ScrollBar.vertical: AppScrollBar { }

            delegate: AppCard {
                property bool matches: !search.text || name.toLowerCase().indexOf(search.text.toLowerCase()) >= 0 || username.toLowerCase().indexOf(search.text.toLowerCase()) >= 0
                width: list.width
                height: matches ? 104 : 0
                visible: matches
                padding: 14
                highlighted: selected
                content: [
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: Spacing.md

                        AppCheckBox {
                            checked: selected
                            onToggled: appBridge.selectAccount(accountId, checked)
                        }

                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 3
                            RowLayout {
                                spacing: 8
                                Text { text: name; color: Theme.textPrimary; font.pixelSize: 15; font.weight: Font.DemiBold }
                                Rectangle {
                                    radius: 4
                                    color: Theme.surfaceSecondary
                                    border.color: Theme.border
                                    implicitHeight: 20
                                    implicitWidth: groupText.implicitWidth + 10
                                    Text { id: groupText; anchors.centerIn: parent; text: group; color: Theme.textMuted; font.pixelSize: Typography.caption }
                                }
                            }
                            Text {
                                text: loginMethod + "  •  " + username + (lastActivity === "Not yet" ? "  •  Not used yet" : "  •  Last activity: " + lastActivity)
                                color: Theme.textSecondary
                                font.pixelSize: Typography.small
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                            }
                            Text {
                                text: selected ? "Used automatically by Start Listing" : "Select once to use this profile for automation"
                                color: selected ? Theme.success : Theme.textMuted
                                font.pixelSize: Typography.caption
                            }
                        }

                        StatusBadge { status: readiness }
                        AppButton { text: "Open"; variant: "secondary"; onClicked: appBridge.launchAccount(accountId) }
                        AppButton { text: "Sync Session"; variant: "secondary"; onClicked: appBridge.syncAccountCookies(accountId) }
                        AppButton { text: "Edit"; variant: "ghost"; onClicked: root.editAccount(accountId) }
                        AppButton {
                            text: "Remove"
                            variant: "ghost"
                            onClicked: { root.removeId = accountId; removeDialog.open() }
                        }
                    }
                ]
            }

            EmptyState {
                anchors.fill: parent
                visible: list.count === 0
                title: "No Marketplace profiles saved"
                message: "Click 'Add Profile' to add your Facebook cookies or browser profile."
            }
        }
    }

    AppDialog {
        id: removeDialog
        anchors.centerIn: parent
        title: "Remove this profile?"
        contentItem: ColumnLayout {
            width: 390
            spacing: 18
            Text {
                Layout.fillWidth: true
                text: "The saved profile entry will be removed from MarketSuite."
                color: Theme.textSecondary
                wrapMode: Text.WordWrap
            }
            RowLayout {
                Layout.alignment: Qt.AlignRight
                AppButton { text: "Cancel"; variant: "ghost"; onClicked: removeDialog.reject() }
                AppButton { text: "Remove"; variant: "danger"; onClicked: { appBridge.removeAccount(root.removeId); removeDialog.accept() } }
            }
        }
    }

    AppDialog {
        id: accountDialog
        objectName: "accountDialog"
        anchors.centerIn: parent
        title: root.editId ? "Edit Marketplace Profile" : "Add Marketplace Profile"
        contentItem: ColumnLayout {
            width: 540
            spacing: Spacing.md

            GridLayout {
                Layout.fillWidth: true
                columns: 2
                columnSpacing: Spacing.md
                rowSpacing: Spacing.sm

                AppTextField {
                    id: profileName
                    Layout.fillWidth: true
                    label: "Profile name"
                    placeholderText: "e.g. Main Store"
                }

                AppTextField {
                    id: subName
                    Layout.fillWidth: true
                    label: "Short label"
                    placeholderText: "e.g. Store 1"
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    Text { text: "Login method"; color: Theme.textSecondary; font.pixelSize: Typography.small }
                    AppComboBox {
                        id: loginMethod
                        Layout.fillWidth: true
                        model: ["Cookies (Recommended)", "Saved Browser Sign-in", "Email & Password"]
                    }
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    Text { text: "Account group"; color: Theme.textSecondary; font.pixelSize: Typography.small }
                    AppComboBox {
                        id: groupSelect
                        Layout.fillWidth: true
                        model: appBridge.accountGroups
                    }
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.columnSpan: 2
                    Text { text: "Preferred browser"; color: Theme.textSecondary; font.pixelSize: Typography.small }
                    AppComboBox {
                        id: browserSelect
                        Layout.fillWidth: true
                        textRole: "text"
                        valueRole: "value"
                        model: [
                            { text: "Automatic (Chrome or Edge)", value: "auto" },
                            { text: "Google Chrome", value: "chrome" },
                            { text: "Microsoft Edge", value: "edge" },
                            { text: "iXBrowser API", value: "ixbrowser" }
                        ]
                    }
                }
            }

            // --- View 1: Cookies Mode ---
            ColumnLayout {
                visible: loginMethod.currentIndex === 0
                Layout.fillWidth: true
                spacing: 8

                AppTextArea {
                    id: cookie
                    Layout.fillWidth: true
                    Layout.preferredHeight: 130
                    label: "Facebook cookies"
                    placeholderText: root.editId ? "Leave blank to keep saved cookies, or paste new cookies (JSON, Netscape, Header, Base64)" : "Paste Facebook cookies here (JSON, Netscape, Header, or Base64 format)"
                    onTextChanged: root.checkCookieInput(text)
                }

                RowLayout {
                    Layout.fillWidth: true
                    AppButton { text: "Import Cookie File"; variant: "secondary"; onClicked: cookieFilePicker.open() }
                    Item { Layout.fillWidth: true }
                    Text {
                        text: root.cookieValidationText
                        color: root.cookieValid ? Theme.success : Theme.warning
                        font.pixelSize: Typography.caption
                        font.weight: Font.DemiBold
                        Layout.maximumWidth: 320
                        elide: Text.ElideRight
                    }
                }
            }

            // --- View 2: Browser Sign-in Mode ---
            ColumnLayout {
                visible: loginMethod.currentIndex === 1
                Layout.fillWidth: true
                spacing: 8
                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: 70
                    radius: Theme.radiusSmall
                    color: Theme.surfaceSecondary
                    border.color: Theme.border
                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 12
                        Text { text: "Saved Browser Sign-in"; color: Theme.textPrimary; font.weight: Font.DemiBold }
                        Text {
                            Layout.fillWidth: true
                            text: "Click 'Save Profile', then click 'Open' to sign in on Facebook. The browser keeps your session permanently."
                            color: Theme.textSecondary
                            font.pixelSize: Typography.small
                            wrapMode: Text.WordWrap
                        }
                    }
                }
            }

            // --- View 3: Credentials Mode ---
            GridLayout {
                visible: loginMethod.currentIndex === 2
                Layout.fillWidth: true
                columns: 2
                columnSpacing: Spacing.md
                AppTextField {
                    id: usernameField
                    Layout.fillWidth: true
                    label: "Facebook email / phone"
                    placeholderText: "name@example.com"
                }
                AppTextField {
                    id: passwordField
                    Layout.fillWidth: true
                    label: "Password"
                    placeholderText: root.editId ? "Leave blank to keep password" : "••••••••"
                    echoMode: TextInput.Password
                }
            }

            Text {
                Layout.fillWidth: true
                text: "Credentials and cookies are encrypted securely with Windows DPAPI on this computer."
                color: Theme.textMuted
                font.pixelSize: Typography.caption
                wrapMode: Text.WordWrap
            }

            RowLayout {
                Layout.alignment: Qt.AlignRight
                AppButton { text: "Cancel"; variant: "ghost"; onClicked: accountDialog.reject() }
                AppButton {
                    text: root.editId ? "Save Profile" : "Add Profile"
                    onClicked: {
                        var methodCode = loginMethod.currentIndex === 1 ? "browser" : (loginMethod.currentIndex === 2 ? "credentials" : "cookies")
                        var bCode = browserSelect.currentValue || "auto"
                        if (appBridge.saveAccountDetails(root.editId, {
                            name: profileName.text,
                            sub_name: subName.text,
                            username: usernameField.text,
                            password: passwordField.text,
                            login_method: methodCode,
                            cookies: cookie.text,
                            group: groupSelect.currentText || "Default Group",
                            browser: bCode,
                            browser_path: "",
                            ix_profile_id: ""
                        })) {
                            accountDialog.accept()
                        }
                    }
                }
            }
        }
    }

    FileDialog {
        id: cookieFilePicker
        title: "Import Cookies File"
        fileMode: FileDialog.OpenFile
        nameFilters: ["Cookie files (*.json *.txt *.cookie)", "All files (*)"]
        onAccepted: {
            var imported = appBridge.importCookieFile(selectedFile)
            if (imported) {
                cookie.text = imported
                root.checkCookieInput(imported)
            }
        }
    }
}

