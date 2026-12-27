import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../components"
import "../theme"

AppDialog {
    id: root
    objectName: "proxySettingsDialog"
    title: "Proxy & Multi-Proxy Pool Settings"
    width: Math.min(760, parent ? parent.width - 28 : 760)
    height: Math.min(720, parent ? parent.height - 28 : 720)
    property bool syncing: false

    function selectCombo(control, value) { for(var i=0;i<control.count;i++) if(control.textAt(i)===String(value)){control.currentIndex=i;return} control.currentIndex=0 }
    function openSettings() {
        var data=appBridge.proxySettingsSnapshot;syncing=true
        selectCombo(proxyType,data.proxy_type || "HTTP");rawPaste.text=data.formatted || "";host.text=data.host || "";port.text=data.port || "";username.text=data.user || "";password.text=data.password || "";poolLines.text=data.proxy_lines || ""
        poolMode.currentIndex=data.proxy_pool_mode === "round_robin" ? 1 : 0;syncing=false;refreshCount();open()
    }
    function applyParsed(value) { var parsed=appBridge.parseProxyInput(value,proxyType.currentText);if(!parsed.ok)return false;syncing=true;host.text=parsed.host;port.text=parsed.port;username.text=parsed.user;password.text=parsed.password;rawPaste.text=parsed.formatted || value;if(!poolLines.text.trim() || poolCount()<=1)poolLines.text=rawPaste.text;syncing=false;refreshCount();return true }
    function singleLine() { var result=host.text.trim();if(port.text.trim())result += ":"+port.text.trim();if(username.text.trim()){result += ":"+username.text.trim();if(password.text)result += ":"+password.text}return result }
    function syncSingle() { if(syncing)return;syncing=true;rawPaste.text=singleLine();if(!poolLines.text.trim() || poolCount()<=1)poolLines.text=rawPaste.text;syncing=false;refreshCount() }
    function poolCount() { return appBridge.proxyCount(poolLines.text,proxyType.currentText) }
    function refreshCount() { var count=poolCount();poolStatus.text=count ? count+" valid proxy"+(count===1?"":"ies")+" detected." : "No valid proxies detected.";poolStatus.color=count?Theme.success:Theme.danger }
    function save() { var lines=poolLines.text.trim() || rawPaste.text.trim();if(appBridge.saveProxySettings({proxy_type:proxyType.currentText,proxy_lines:lines,proxy_pool_mode:poolMode.currentValue}))accept() }

    contentItem: ColumnLayout {
        spacing:Spacing.md
        RowLayout { Layout.fillWidth:true;AppIcon{tile:true;active:true;source:appBridge.assetUrl("fluent_emoji_3d/shield.png");width:40;height:40}ColumnLayout{Layout.fillWidth:true;Text{text:"Private connection settings";color:Theme.textPrimary;font.pixelSize:Typography.h2;font.weight:Font.DemiBold}Text{text:"Configure one proxy or a saved pool. Existing runner behavior and failover rules are unchanged.";color:Theme.textSecondary;font.pixelSize:Typography.small;wrapMode:Text.WordWrap;Layout.fillWidth:true}} }
        AppSegmentedControl { id:section;Layout.fillWidth:true;options:["Single Proxy","Multi-Proxy Pool"] }
        StackLayout {
            Layout.fillWidth:true;Layout.fillHeight:true;currentIndex:section.currentIndex
            Flickable { contentWidth:width;contentHeight:singleForm.implicitHeight+12;clip:true;ScrollBar.vertical:AppScrollBar{} ColumnLayout{id:singleForm;width:parent.width-12;spacing:Spacing.md
                AppCard { Layout.fillWidth:true;content:[ColumnLayout{Layout.fillWidth:true;Text{text:"Proxy type";color:Theme.textSecondary;font.pixelSize:Typography.small}AppComboBox{id:proxyType;Layout.fillWidth:true;model:["SOCKS5","HTTP","NONE"];onCurrentTextChanged:root.refreshCount()}},RowLayout{Layout.fillWidth:true;AppTextField{id:rawPaste;Layout.fillWidth:true;label:"Smart proxy paste";placeholderText:"host:port:user:pass or socks5://user:pass@host:port"}AppButton{Layout.alignment:Qt.AlignBottom;text:"Paste Clipboard";variant:"secondary";onClicked:{var value=appBridge.clipboardText();rawPaste.text=value;root.applyParsed(value)}}},AppButton{text:"Read Smart Paste";variant:"ghost";available:rawPaste.text.trim().length>0;onClicked:root.applyParsed(rawPaste.text)},GridLayout{Layout.fillWidth:true;columns:root.width>620?2:1;columnSpacing:Spacing.md;rowSpacing:Spacing.sm;AppTextField{id:host;Layout.fillWidth:true;label:"Proxy host";placeholderText:"global.example.com";onTextChanged:root.syncSingle()}AppTextField{id:port;Layout.fillWidth:true;label:"Proxy port";placeholderText:"20000";onTextChanged:root.syncSingle()}AppTextField{id:username;Layout.fillWidth:true;label:"Username";placeholderText:"Optional";onTextChanged:root.syncSingle()}AppTextField{id:password;Layout.fillWidth:true;label:"Password";placeholderText:"Optional";echoMode:TextInput.PasswordEchoOnEdit;onTextChanged:root.syncSingle()}}]}
            } }
            Flickable { contentWidth:width;contentHeight:poolForm.implicitHeight+12;clip:true;ScrollBar.vertical:AppScrollBar{} ColumnLayout{id:poolForm;width:parent.width-12;spacing:Spacing.md
                AppCard { Layout.fillWidth:true;content:[Text{text:"Multi-proxy pool";color:Theme.textPrimary;font.pixelSize:Typography.h2;font.weight:Font.DemiBold},Text{text:"Enter one proxy per line. The existing runner may use the next saved proxy after its normal timeout handling.";color:Theme.textSecondary;font.pixelSize:Typography.small;wrapMode:Text.WordWrap;Layout.fillWidth:true},AppTextArea{id:poolLines;Layout.fillWidth:true;label:"Proxy lines";preferredHeight:250;placeholderText:"host1:port1:user1:pass1\nhost2:port2:user2:pass2";onTextChanged:root.refreshCount()},Text{id:poolStatus;text:"No valid proxies detected.";color:Theme.textMuted;font.pixelSize:Typography.small;font.weight:Font.DemiBold},ColumnLayout{Layout.fillWidth:true;Text{text:"Pool mode";color:Theme.textSecondary;font.pixelSize:Typography.small}AppComboBox{id:poolMode;Layout.fillWidth:true;textRole:"text";valueRole:"value";model:[{text:"Auto-Failover Backup Pool (Recommended)",value:"auto_failover"},{text:"Round-Robin Account Assignment",value:"round_robin"}]}}]}
            } }
        }
        AppCard { Layout.fillWidth:true;content:[RowLayout{Layout.fillWidth:true;Text{text:appBridge.proxyTestStatus;color:Theme.textSecondary;font.pixelSize:Typography.caption;wrapMode:Text.WordWrap;Layout.fillWidth:true}AppButton{text:"Test Connectivity";variant:"secondary";available:proxyType.currentText!=="NONE";onClicked:appBridge.testProxyConnectivity(poolLines.text.trim() || rawPaste.text.trim(),proxyType.currentText)}}] }
        RowLayout { Layout.fillWidth:true;Text{text:"Proxy credentials remain in the existing local settings store.";color:Theme.textMuted;font.pixelSize:Typography.caption;Layout.fillWidth:true}AppButton{text:"Cancel";variant:"ghost";onClicked:root.reject()}AppButton{text:"Save & Apply";onClicked:root.save()} }
    }
}
