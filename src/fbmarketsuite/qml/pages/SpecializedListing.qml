import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import QtQuick.Dialogs
import "../components"
import "../dialogs"
import "../theme"

Flickable {
    id: root
    property string listingType: "vehicle"
    property var schema: appBridge.listingSchema(listingType)
    property var values: ({})
    property string draftId: ""
    property var images: []
    contentWidth: width
    contentHeight: content.implicitHeight + 32
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: AppScrollBar { }

    function setValue(key, value) {
        var copy = Object.assign({}, values); copy[key] = value; values = copy
    }
    function payload() {
        var data = Object.assign({}, values)
        // Account selection is a saved preference. The bridge resolves the active profile.
        data.title = titleField.text.trim(); data.price = priceField.text.trim()
        data.description = description.text.trim()
        data.locations = locations.text.split("\n").map(function(v){ return v.trim() }).filter(function(v){ return v.length })
        data.images = images
        return data
    }
    function loadDraft(row) {
        draftId = row.draftId; values = Object.assign({}, row.payload)
        titleField.text = row.payload.title || ""; priceField.text = row.payload.price || ""
        description.text = row.payload.description || ""; locations.text = (row.payload.locations || []).join("\n")
        images = row.payload.images || []
        fields.model = []; fields.model = schema.fields
    }
    function save() {
        var result = appBridge.saveSpecializedDraft(listingType, draftId, payload())
        if (result.ok) { draftId = result.draftId; drafts.model = appBridge.listingDrafts(listingType) }
    }
    function removeImage(index) {
        var copy = images.slice(0); if (index < 0 || index >= copy.length) return; copy.splice(index, 1); images = copy
    }
    function moveImage(index, delta) {
        var next = index + delta; var copy = images.slice(0); if (index < 0 || index >= copy.length || next < 0 || next >= copy.length) return
        var temp = copy[index]; copy[index] = copy[next]; copy[next] = temp; images = copy
    }
    function makeCover(index) {
        var copy = images.slice(0); if (index <= 0 || index >= copy.length) return; var selected = copy.splice(index, 1)[0]; copy.unshift(selected); images = copy
    }
    function shuffleImages() {
        var copy = images.slice(0); for (var i = copy.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)); var temp = copy[i]; copy[i] = copy[j]; copy[j] = temp } images = copy
    }

    ColumnLayout {
        id: content; width: root.width; spacing: Spacing.lg
        PageHeader { Layout.fillWidth: true; title: root.schema.title; subtitle: root.schema.subtitle }

        GridLayout {
            Layout.fillWidth: true; columns: root.width >= 820 ? 2 : 1; columnSpacing: Spacing.md; rowSpacing: Spacing.md
            AppCard {
                Layout.fillWidth: true; Layout.alignment: Qt.AlignTop
                content: [
                    Text { text: "Listing details"; color: Theme.textPrimary; font.pixelSize: Typography.h2; font.weight: Font.DemiBold },
                    Text { text: "Uses your saved Marketplace profile automatically."; color: Theme.textMuted; font.pixelSize: Typography.caption; wrapMode: Text.WordWrap; Layout.fillWidth: true },
                    AppTextField { id: titleField; Layout.fillWidth: true; label: "Title"; placeholderText: "Listing title" },
                    AppTextField { id: priceField; Layout.fillWidth: true; label: "Price"; placeholderText: "Price" },
                    Repeater {
                        id: fields; model: root.schema.fields
                        delegate: ColumnLayout {
                            required property var modelData
                            Layout.fillWidth: true; spacing: 6
                            Text { text: modelData.label; color: Theme.textSecondary; font.pixelSize: Typography.small; font.weight: Font.DemiBold }
                            Loader {
                                Layout.fillWidth: true
                                property var field: modelData
                                sourceComponent: field.kind === "combo" ? comboEditor : field.kind === "check" ? checkEditor : field.kind === "spin" ? spinEditor : lineEditor
                            }
                        }
                    }
                ]
            }
            AppCard {
                Layout.fillWidth: true; Layout.alignment: Qt.AlignTop
                content: [
                    Text { text: "Description, locations and photos"; color: Theme.textPrimary; font.pixelSize: Typography.h2; font.weight: Font.DemiBold },
                    AppTextArea { id: description; Layout.fillWidth: true; preferredHeight: 110; label: "Description"; placeholderText: "Description" },
                    AppTextArea { id: locations; Layout.fillWidth: true; preferredHeight: 92; label: "Locations"; placeholderText: "One target location per line" },
                    RowLayout {
                        Layout.fillWidth: true
                        AppButton { text: "Choose Photos"; variant: "secondary"; onClicked: imagePicker.open() }
                        Text { text: root.images.length + " / 10 selected"; color: Theme.textMuted; font.pixelSize: Typography.caption; Layout.fillWidth: true }
                        AppButton { text: "Shuffle"; variant: "secondary"; available: root.images.length > 1; onClicked: root.shuffleImages() }
                        AppButton { text: "Clear"; variant: "ghost"; available: root.images.length > 0; onClicked: root.images = [] }
                    },
                    Text { text: "Photo #1 is the Marketplace cover. Remove one photo, move it, or make another photo the cover before starting."; color:Theme.textMuted; font.pixelSize:Typography.caption; wrapMode:Text.WordWrap; Layout.fillWidth:true },
                    ListView {
                        id: imageList
                        Layout.fillWidth: true; Layout.preferredHeight: root.images.length ? 116 : 0; visible: root.images.length > 0; orientation: ListView.Horizontal; spacing: 10; model: root.images; clip: true
                        delegate: Rectangle {
                            required property string modelData; required property int index
                            width: 128; height: 108; radius: Theme.radiusSmall; color: Theme.surfaceSecondary; border.width:index===0?2:1; border.color:index===0?Theme.primary:Theme.border; clip:true
                            Image { anchors.left:parent.left; anchors.right:parent.right; anchors.top:parent.top; height:78; anchors.margins:4; source:appBridge.localFileUrl(modelData); fillMode:Image.PreserveAspectCrop; asynchronous:true }
                            Rectangle { visible:index===0; anchors.left:parent.left; anchors.top:parent.top; anchors.margins:8; width:48; height:22; radius:5; color:Theme.primary; Text{anchors.centerIn:parent;text:"COVER";color:"white";font.pixelSize:9;font.weight:Font.Bold} }
                            Rectangle { anchors.right:parent.right; anchors.top:parent.top; anchors.margins:7; width:24; height:24; radius:12; color:Theme.glassNavigation; border.color:Theme.borderStrong; Text{anchors.centerIn:parent;text:"×";color:Theme.textPrimary;font.pixelSize:16;font.weight:Font.Bold} TapHandler{onTapped:root.removeImage(index)} }
                            Row { anchors.horizontalCenter:parent.horizontalCenter; anchors.bottom:parent.bottom; anchors.bottomMargin:5; spacing:3
                                Rectangle { width:28;height:22;radius:5;color:Theme.surfaceHover;opacity:index>0?1:.35;Text{anchors.centerIn:parent;text:"‹";color:Theme.textPrimary;font.pixelSize:16}TapHandler{enabled:index>0;onTapped:root.moveImage(index,-1)} }
                                Rectangle { width:48;height:22;radius:5;color:Theme.surfaceHover;Text{anchors.centerIn:parent;text:"Cover";color:Theme.textPrimary;font.pixelSize:9;font.weight:Font.DemiBold}TapHandler{enabled:index>0;onTapped:root.makeCover(index)} }
                                Rectangle { width:28;height:22;radius:5;color:Theme.surfaceHover;opacity:index<imageList.count-1?1:.35;Text{anchors.centerIn:parent;text:"›";color:Theme.textPrimary;font.pixelSize:16}TapHandler{enabled:index<imageList.count-1;onTapped:root.moveImage(index,1)} }
                            }
                        }
                    },
                    RowLayout {
                        Layout.fillWidth: true
                        AppButton { text: "New Draft"; variant: "ghost"; onClicked: { root.draftId = ""; root.values = ({}); titleField.text = ""; priceField.text = ""; description.text = ""; locations.text = ""; root.images = []; fields.model = []; fields.model = root.schema.fields } }
                        AppButton { text: "Save Draft"; variant: "secondary"; onClicked: root.save() }
                        AppButton { Layout.fillWidth: true; text: appBridge.running ? "Running…" : "START LISTING"; available: !appBridge.running; onClicked: { root.save(); appBridge.startSpecializedListing(root.listingType, root.draftId, root.payload(), true) } }
                    }
                ]
            }
        }

        AppCard {
            Layout.fillWidth: true
            content: [
                Text { text: "Recent " + root.listingType + " drafts"; color: Theme.textPrimary; font.pixelSize: Typography.h2; font.weight: Font.DemiBold },
                ListView {
                    id: drafts; Layout.fillWidth: true; Layout.preferredHeight: Math.min(210, Math.max(70, count * 56)); model: appBridge.listingDrafts(root.listingType); spacing: 6; clip: true
                    delegate: Rectangle {
                        required property var modelData; width: drafts.width; height: 50; radius: Theme.radiusSmall; color: tap.hovered ? Theme.surfaceHover : Theme.surfaceSecondary; border.color: Theme.border
                        RowLayout { anchors.fill: parent; anchors.margins: 10; Text { text: modelData.title; color: Theme.textPrimary; font.weight: Font.DemiBold; Layout.fillWidth: true; elide: Text.ElideRight } Text { text: modelData.price + "  ·  " + modelData.updatedAt; color: Theme.textMuted; font.pixelSize: Typography.caption } }
                        HoverHandler { id: tap } TapHandler { onTapped: root.loadDraft(modelData) }
                    }
                    EmptyState { anchors.fill: parent; visible: drafts.count === 0; title: "No saved drafts"; message: "Save a draft and it will appear here." }
                }
            ]
        }
    }

    Component { id: lineEditor; AppTextField { Layout.fillWidth: true; placeholderText: field.options || ""; text: String(root.values[field.key] || ""); onTextChanged: root.setValue(field.key, text) } }
    Component { id: comboEditor; AppComboBox { Layout.fillWidth: true; model: field.options; Component.onCompleted: currentIndex = Math.max(0, model.indexOf(String(root.values[field.key] || model[0]))); onCurrentTextChanged: root.setValue(field.key, currentText) } }
    Component { id: checkEditor; AppCheckBox { text: "Yes"; checked: Boolean(root.values[field.key]); onToggled: root.setValue(field.key, checked) } }
    Component { id: spinEditor; AppSpinBox { Layout.fillWidth: true; from: field.options[0]; to: field.options[1]; value: Number(root.values[field.key] || field.options[0]); onValueChanged: root.setValue(field.key, value) } }

    FileDialog { id:imagePicker;title:"Choose listing photos";fileMode:FileDialog.OpenFiles;nameFilters:["Images (*.png *.jpg *.jpeg *.webp)"];onAccepted:{var copy=root.images.slice(0);for(var i=0;i<selectedFiles.length;i++){var path=appBridge.localPath(selectedFiles[i]);if(path && copy.indexOf(path)<0 && copy.length<10)copy.push(path)}root.images=copy} }
}
