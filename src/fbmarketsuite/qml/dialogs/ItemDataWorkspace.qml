import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import QtQuick.Dialogs
import "../components"
import "../theme"

AppDialog {
    id: root
    objectName: "itemDataDialog"
    title: "Item Listing Data Workspace"
    width: Math.min(1120, parent ? parent.width - 28 : 1120)
    height: Math.min(820, parent ? parent.height - 28 : 820)
    property string groupName: ""
    property var products: []
    property int productIndex: -1
    property bool loading: false
    property string imageTarget: "standard"

    function lines(value) { return String(value || "").split("\n").map(function(v){ return v.trim() }).filter(function(v){ return v.length }) }
    function tags(value) { return String(value || "").split(",").map(function(v){ return v.trim() }).filter(function(v){ return v.length }) }
    function selectCombo(control, value) { var target=String(value || ""); for(var i=0;i<control.count;i++) if(control.textAt(i)===target){ control.currentIndex=i; return } control.currentIndex=0 }
    function optionValues() { return {hide_from_friends:hideFriends.checked,door_dropoff:doorDrop.checked,door_pickup:doorPickup.checked,public_meetup:publicMeetup.checked,change_browsing_location:browsingLocation.checked} }
    function standardPayload() {
        var options=optionValues()
        return {
            tabs:tabs.value,
            images_per_listing:imagesPerListing.value,
            min_price:minPrice.text.trim(),
            max_price:maxPrice.text.trim(),
            category:category.currentText,
            condition:condition.currentText,
            availability:availability.currentText,
            titles:lines(titles.text),
            description:description.text.trim(),
            descriptions:lines(description.text),
            description_mode:descriptionMode.currentText,
            tags:tags(tagsField.text),
            tag_sets:lines(tagsField.text),
            tag_mode:tagMode.currentText,
            locations:lines(locations.text),
            images:standardImages.model.slice(0),
            image_allocation_strategy:imageStrategy.currentText === "Random" ? "random" : "unique_first",
            title_mode:titleMode.currentText,
            tracking:tracking.currentText,
            hide_from_friends:options.hide_from_friends,
            door_dropoff:options.door_dropoff,
            door_pickup:options.door_pickup,
            public_meetup:options.public_meetup,
            change_browsing_location:options.change_browsing_location
        }
    }
    function payload() { saveProduct(); return {mode:mode.currentValue,standard:standardPayload(),products:products.slice(0)} }
    function openForGroup(name) { groupName=String(name || appBridge.listingGroups[0] || "Default"); var groups=appBridge.listingGroups; group.currentIndex=Math.max(0,groups.indexOf(groupName)); loadGroup(groupName); open() }
    function applyData(data) {
        loading=true; var s=data.standard || {}
        mode.currentIndex=data.mode === "products" ? 1 : 0; tabs.value=Number(s.tabs || 1); imagesPerListing.value=Number(s.images_per_listing || 1); minPrice.text=String(s.min_price || ""); maxPrice.text=String(s.max_price || "")
        selectCombo(category,s.category || "Miscellaneous"); selectCombo(condition,s.condition || "New"); selectCombo(availability,s.availability || "List as Single Item"); selectCombo(titleMode,s.title_mode || "Sequential"); selectCombo(tracking,s.tracking || "Disabled")
        selectCombo(descriptionMode,s.description_mode || "Rotate"); selectCombo(tagMode,s.tag_mode || "Rotate"); selectCombo(imageStrategy,s.image_allocation_strategy === "random" ? "Random" : "Unique-First")
        titles.text=(s.titles || []).join("\n"); description.text=(s.descriptions && s.descriptions.length > 1) ? s.descriptions.join("\n") : String(s.description || ""); locations.text=(s.locations || []).join("\n"); tagsField.text=(s.tag_sets && s.tag_sets.length > 1) ? s.tag_sets.join("\n") : (s.tags || []).join(", ")
        hideFriends.checked=Boolean(s.hide_from_friends); doorDrop.checked=Boolean(s.door_dropoff); doorPickup.checked=Boolean(s.door_pickup); publicMeetup.checked=Boolean(s.public_meetup); browsingLocation.checked=Boolean(s.change_browsing_location)
        standardImages.model=(s.images || []).slice(0); products=(data.products || []).slice(0); productIndex=products.length ? 0 : -1; productList.currentIndex=productIndex; loadProduct(productIndex); loading=false
    }
    function loadGroup(name) { groupName=String(name || "Default"); applyData(appBridge.itemDataGroup(groupName)) }
    function changeGroup(name) { if(loading || !name || name===groupName) return; if(groupName) appBridge.saveItemDataGroup(groupName,payload()); loadGroup(name) }
    function emptyProduct() { return {title:"New product",price:"",category:"Miscellaneous",condition:"New",availability:"List as Single Item",description:"",locations:[],tags:[],images:[],hide_from_friends:false,door_dropoff:false,door_pickup:false,public_meetup:false,change_browsing_location:false} }
    function saveProduct() { if(loading || productIndex<0 || productIndex>=products.length) return; var copy=products.slice(0); copy[productIndex]={title:pTitle.text.trim() || "Untitled product",price:pPrice.text.trim(),category:pCategory.currentText,condition:pCondition.currentText,availability:pAvailability.currentText,description:pDescription.text.trim(),locations:lines(pLocations.text),tags:tags(pTags.text),images:productImages.model.slice(0),hide_from_friends:pHideFriends.checked,door_dropoff:pDoorDrop.checked,door_pickup:pDoorPickup.checked,public_meetup:pPublicMeetup.checked,change_browsing_location:pBrowsingLocation.checked}; products=copy }
    function loadProduct(index) { loading=true; if(index<0 || index>=products.length){ pTitle.text="";pPrice.text="";pDescription.text="";pLocations.text="";pTags.text="";productImages.model=[]; loading=false; return } var p=products[index]; pTitle.text=p.title === "Untitled product" ? "" : String(p.title || "");pPrice.text=String(p.price || "");selectCombo(pCategory,p.category || "Miscellaneous");selectCombo(pCondition,p.condition || "New");selectCombo(pAvailability,p.availability || "List as Single Item");pDescription.text=String(p.description || "");pLocations.text=(p.locations || []).join("\n");pTags.text=(p.tags || []).join(", ");productImages.model=(p.images || []).slice(0);pHideFriends.checked=Boolean(p.hide_from_friends);pDoorDrop.checked=Boolean(p.door_dropoff);pDoorPickup.checked=Boolean(p.door_pickup);pPublicMeetup.checked=Boolean(p.public_meetup);pBrowsingLocation.checked=Boolean(p.change_browsing_location);loading=false }
    function chooseProduct(index){ saveProduct(); productIndex=index; loadProduct(index) }
    function addProduct(){ saveProduct(); var copy=products.slice(0);copy.push(emptyProduct());products=copy;productIndex=copy.length-1;productList.currentIndex=productIndex;loadProduct(productIndex) }
    function duplicateProduct(){ saveProduct();if(productIndex<0)return;var copy=products.slice(0);copy.splice(productIndex+1,0,JSON.parse(JSON.stringify(copy[productIndex])));products=copy;productIndex++;productList.currentIndex=productIndex;loadProduct(productIndex) }
    function deleteProduct(){ if(productIndex<0)return;var copy=products.slice(0);copy.splice(productIndex,1);products=copy;productIndex=Math.min(productIndex,copy.length-1);productList.currentIndex=productIndex;loadProduct(productIndex) }
    function appendImages(files) {
        var target = imageTarget === "product" ? productImages : standardImages
        var maxLimit = imageTarget === "product" ? 10 : 500
        var copy = target.model.slice(0)
        var knownPaths = {}
        var added = 0
        for (var existingIndex = 0; existingIndex < copy.length; existingIndex++) {
            var existingKey = appBridge.photoPathKey(copy[existingIndex])
            if (existingKey)
                knownPaths[existingKey] = true
        }
        for (var i = 0; i < files.length && copy.length < maxLimit; i++) {
            var path = appBridge.localPath(files[i])
            var key = appBridge.photoPathKey(path)
            if (path && key && !knownPaths[key]) {
                copy.push(path)
                knownPaths[key] = true
                added++
            }
        }
        target.model = copy
        if (imageTarget === "product")
            saveProduct()
        return added
    }
    function importPhotoFolder(folder) {
        var scanned = appBridge.scanImageFolder(folder)
        var files = (scanned && scanned.length) ? scanned : (appBridge.itemPhotoFiles(folder).files || [])
        if (!files || !files.length) {
            message.text = "No supported photos were found in this folder."
            return
        }
        var added = appendImages(files)
        if (added > 0)
            message.text = added + (added === 1 ? " photo added to pool" : " photos added to pool")
        else
            message.text = "All photos in the selected folder are already in the pool."
    }

    contentItem: ColumnLayout {
        spacing: Spacing.md
        RowLayout {
            Layout.fillWidth: true
            ColumnLayout { Layout.fillWidth: true; Text { text:"Data entry mode";color:Theme.textSecondary;font.pixelSize:Typography.small } AppComboBox { id:mode;Layout.fillWidth:true;textRole:"text";valueRole:"value";model:[{text:"Standard Mode (Bulk)",value:"standard"},{text:"Product Folders (Multi-Image)",value:"products"}] } }
            ColumnLayout { Layout.fillWidth: true; Text { text:"Data group";color:Theme.textSecondary;font.pixelSize:Typography.small } AppComboBox { id:group;Layout.fillWidth:true;model:appBridge.listingGroups;onCurrentTextChanged:root.changeGroup(currentText) } }
            AppButton { Layout.alignment:Qt.AlignBottom;text:"New Group";variant:"secondary";onClicked:newGroupDialog.open() }
            AppButton { Layout.alignment:Qt.AlignBottom;text:"Delete";variant:"danger";onClicked:deleteGroupDialog.open() }
        }
        StackLayout {
            Layout.fillWidth:true;Layout.fillHeight:true;currentIndex:mode.currentIndex
            Flickable {
                contentWidth: width; contentHeight: standardGrid.implicitHeight + 12; clip: true; ScrollBar.vertical: AppScrollBar{}
                GridLayout {
                    id: standardGrid
                    width: parent.width - 12
                    columns: root.width > 920 ? 2 : 1
                    columnSpacing: Spacing.md
                    rowSpacing: Spacing.md

                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.alignment: Qt.AlignTop
                        spacing: Spacing.md

                        AppCard {
                            Layout.fillWidth: true
                            content: [
                                Text { text: "General and pricing"; color: Theme.textPrimary; font.pixelSize: Typography.h2; font.weight: Font.DemiBold },
                                GridLayout {
                                    Layout.fillWidth: true
                                    columns: 2
                                    columnSpacing: Spacing.md
                                    rowSpacing: Spacing.xs
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        Text { text: "Listings / tabs to prepare"; color: Theme.textSecondary; font.pixelSize: Typography.small }
                                        AppSpinBox { id: tabs; Layout.fillWidth: true; from: 1; to: 100 }
                                    }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        Text { text: "Images per listing"; color: Theme.textSecondary; font.pixelSize: Typography.small }
                                        AppSpinBox { id: imagesPerListing; Layout.fillWidth: true; from: 1; to: 10 }
                                    }
                                    AppTextField { id: minPrice; Layout.fillWidth: true; label: "Minimum price" }
                                    AppTextField { id: maxPrice; Layout.fillWidth: true; label: "Maximum price" }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        Text { text: "Category"; color: Theme.textSecondary; font.pixelSize: Typography.small }
                                        AppComboBox { id: category; Layout.fillWidth: true; model: appBridge.itemCategories }
                                    }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        Text { text: "Condition"; color: Theme.textSecondary; font.pixelSize: Typography.small }
                                        AppComboBox { id: condition; Layout.fillWidth: true; model: appBridge.itemConditions }
                                    }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        Text { text: "Availability"; color: Theme.textSecondary; font.pixelSize: Typography.small }
                                        AppComboBox { id: availability; Layout.fillWidth: true; model: ["List as Single Item", "List as In Stock"] }
                                    }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        Text { text: "Title mode"; color: Theme.textSecondary; font.pixelSize: Typography.small }
                                        AppComboBox { id: titleMode; Layout.fillWidth: true; model: ["Sequential", "Random"] }
                                    }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        Text { text: "Image allocation"; color: Theme.textSecondary; font.pixelSize: Typography.small }
                                        AppComboBox { id: imageStrategy; Layout.fillWidth: true; model: ["Unique-First", "Random"] }
                                    }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        Text { text: "Tracking"; color: Theme.textSecondary; font.pixelSize: Typography.small }
                                        AppComboBox { id: tracking; Layout.fillWidth: true; model: ["Disabled", "Enabled"] }
                                    }
                                }
                            ]
                        }

                        AppCard {
                            Layout.fillWidth: true
                            content: [
                                Text { text: "Titles & Strategy"; color: Theme.textPrimary; font.pixelSize: Typography.h2; font.weight: Font.DemiBold },
                                AppTextArea { id: titles; Layout.fillWidth: true; label: "Titles — one per line"; preferredHeight: 80 },
                                GridLayout {
                                    Layout.fillWidth: true
                                    columns: 2
                                    columnSpacing: Spacing.md
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        Text { text: "Description mode"; color: Theme.textSecondary; font.pixelSize: Typography.small }
                                        AppComboBox { id: descriptionMode; Layout.fillWidth: true; model: ["Rotate", "Sequential", "Random", "Per-listing"] }
                                    }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        Text { text: "Tag mode"; color: Theme.textSecondary; font.pixelSize: Typography.small }
                                        AppComboBox { id: tagMode; Layout.fillWidth: true; model: ["Rotate", "Sequential", "Random", "All"] }
                                    }
                                }
                            ]
                        }
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.alignment: Qt.AlignTop
                        spacing: Spacing.md

                        AppCard {
                            Layout.fillWidth: true
                            content: [
                                AppTextArea { id: description; Layout.fillWidth: true; label: "Descriptions — one per line (or single bulk text)"; preferredHeight: 80 },
                                AppTextArea { id: locations; Layout.fillWidth: true; label: "Locations / States — one per line"; preferredHeight: 70 },
                                AppTextArea { id: tagsField; Layout.fillWidth: true; label: "Tags — one tag set per line or comma-separated"; preferredHeight: 65 }
                            ]
                        }

                        AppCard {
                            Layout.fillWidth: true
                            content: [
                                Text { text: "Options & Photo Pool"; color: Theme.textPrimary; font.pixelSize: Typography.h2; font.weight: Font.DemiBold },
                                Flow {
                                    Layout.fillWidth: true
                                    spacing: 10
                                    WorkspaceOption { id: hideFriends; text: "Hide friends" }
                                    WorkspaceOption { id: doorDrop; text: "Door drop" }
                                    WorkspaceOption { id: doorPickup; text: "Pickup" }
                                    WorkspaceOption { id: publicMeetup; text: "Meetup" }
                                    WorkspaceOption { id: browsingLocation; text: "Change location" }
                                },
                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: Spacing.sm
                                    AppButton {
                                        objectName: "chooseStandardPhotosButton"
                                        text: "Choose Photos"
                                        onClicked: { root.imageTarget = "standard"; imagePicker.open() }
                                    }
                                    AppButton {
                                        objectName: "openStandardPhotoFolderButton"
                                        text: "Open Folder"
                                        onClicked: { root.imageTarget = "standard"; photoFolderPicker.open() }
                                    }
                                    AppButton {
                                        text: "Combine Folders"
                                        variant: "secondary"
                                        onClicked: combineFolderDialog.open()
                                    }
                                    Text {
                                        text: standardImages.model.length + (standardImages.model.length === 1 ? " photo" : " photos")
                                        color: Theme.textSecondary
                                        font.weight: Font.Medium
                                        Layout.fillWidth: true
                                    }
                                    AppButton { text: "Shuffle"; variant: "secondary"; available: standardImages.model.length > 1; onClicked: standardImages.shuffleImages() }
                                    AppButton { text: "Clear"; variant: "ghost"; onClicked: standardImages.clearImages() }
                                },
                                ImageStrip { id: standardImages; Layout.fillWidth: true; productMode: false }
                            ]
                        }
                    }
                }
            }
            RowLayout {
                spacing:Spacing.md
                AppCard {
                    Layout.preferredWidth: Math.min(260, root.width * .28)
                    Layout.fillHeight: true
                    content: [
                        Text { text:"Products"; color:Theme.textPrimary; font.pixelSize:Typography.h2; font.weight:Font.DemiBold },
                        ListView {
                            id: productList
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            model: root.products
                            clip: true
                            spacing: 6
                            ScrollBar.vertical: AppScrollBar {}
                            delegate: Rectangle {
                                required property var modelData
                                required property int index
                                width: productList.width
                                height: 42
                                radius: Theme.radiusSmall
                                color: index === root.productIndex
                                       ? (Theme.light ? "#DCE9FF" : "#A824477A")
                                       : productHover.hovered ? Theme.surfaceHover : Theme.surfaceSecondary
                                border.width: 1
                                border.color: index === root.productIndex
                                              ? Theme.primary
                                              : productHover.hovered ? Theme.focus : Theme.borderStrong
                                scale: productTap.pressed ? .985 : 1
                                Text {
                                    anchors.fill: parent
                                    anchors.margins: 10
                                    text: (index+1)+". "+(modelData.title||"Untitled product")
                                    color: Theme.textPrimary
                                    font.weight: index === root.productIndex ? Font.DemiBold : Font.Medium
                                    elide: Text.ElideRight
                                    verticalAlignment: Text.AlignVCenter
                                }
                                Rectangle {
                                    anchors.left: parent.left
                                    anchors.right: parent.right
                                    anchors.top: parent.top
                                    anchors.margins: 2
                                    height: 1
                                    radius: 1
                                    color: index === root.productIndex ? Theme.glassHighlight : "transparent"
                                }
                                HoverHandler { id: productHover }
                                TapHandler { id: productTap; onTapped: root.chooseProduct(index) }
                                Behavior on color { ColorAnimation { duration: Animation.hover } }
                                Behavior on scale { NumberAnimation { duration: Animation.press; easing.type:Easing.OutCubic } }
                            }
                        },
                        Text { text:"Total products: "+root.products.length; color:Theme.textMuted; font.pixelSize:Typography.caption },
                        GridLayout {
                            Layout.fillWidth:true; columns:2
                            AppButton{Layout.fillWidth:true;text:"Add";onClicked:root.addProduct()}
                            AppButton{Layout.fillWidth:true;text:"Duplicate";variant:"secondary";available:root.productIndex>=0;onClicked:root.duplicateProduct()}
                            AppButton{Layout.fillWidth:true;text:"Delete";variant:"danger";available:root.productIndex>=0;onClicked:root.deleteProduct()}
                            AppButton{Layout.fillWidth:true;text:"Delete All";variant:"danger";available:root.products.length>0;onClicked:deleteAllDialog.open()}
                        }
                    ]
                }
                Flickable {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    contentWidth: width
                    contentHeight: productEditor.implicitHeight + 12
                    clip: true
                    ScrollBar.vertical: AppScrollBar {}
                    ColumnLayout {
                        id: productEditor
                        width: parent.width - 12
                        spacing: Spacing.md
                        Text { text:root.productIndex>=0?"Editing Product #"+(root.productIndex+1)+" of "+root.products.length:"No product selected"; color:Theme.textPrimary; font.pixelSize:Typography.h2; font.weight:Font.DemiBold }
                        AppTextField { id:pTitle; Layout.fillWidth:true; label:"Title" }
                        GridLayout {
                            Layout.fillWidth:true; columns:2; columnSpacing:Spacing.md; rowSpacing:Spacing.sm
                            AppTextField { id:pPrice; Layout.fillWidth:true; label:"Price" }
                            ColumnLayout { Layout.fillWidth:true; Text{text:"Category";color:Theme.textSecondary;font.pixelSize:Typography.small} AppComboBox{id:pCategory;Layout.fillWidth:true;model:appBridge.itemCategories} }
                            ColumnLayout { Layout.fillWidth:true; Text{text:"Condition";color:Theme.textSecondary;font.pixelSize:Typography.small} AppComboBox{id:pCondition;Layout.fillWidth:true;model:appBridge.itemConditions} }
                            ColumnLayout { Layout.fillWidth:true; Text{text:"Availability";color:Theme.textSecondary;font.pixelSize:Typography.small} AppComboBox{id:pAvailability;Layout.fillWidth:true;model:["List as Single Item","List as In Stock"]} }
                            AppTextField { id:pTags; Layout.fillWidth:true; label:"Tags — comma separated"; Layout.columnSpan: 2 }
                        }
                        AppTextArea { id:pDescription; Layout.fillWidth:true; label:"Description"; preferredHeight:100 }
                        AppTextArea { id:pLocations; Layout.fillWidth:true; label:"Locations — one per line"; preferredHeight:90 }
                        Flow {
                            Layout.fillWidth:true; spacing:12
                            WorkspaceOption { id:pHideFriends; text:"Hide from friends" }
                            WorkspaceOption { id:pDoorDrop; text:"Door drop-off" }
                            WorkspaceOption { id:pDoorPickup; text:"Door pickup" }
                            WorkspaceOption { id:pPublicMeetup; text:"Public meetup" }
                            WorkspaceOption { id:pBrowsingLocation; text:"Change browsing location" }
                        }
                        RowLayout {
                            Layout.fillWidth:true
                            spacing: Spacing.sm
                            AppButton {
                                objectName: "chooseProductPhotosButton"
                                text:"Choose Photos"
                                onClicked:{root.imageTarget="product";imagePicker.open()}
                            }
                            AppButton {
                                objectName: "openProductPhotoFolderButton"
                                text:"Open Folder"
                                onClicked:{root.imageTarget="product";photoFolderPicker.open()}
                            }
                            Text {
                                text:productImages.model.length+(productImages.model.length===1?" photo selected":" photos selected")
                                color:Theme.textSecondary
                                font.weight:Font.Medium
                                Layout.fillWidth:true
                            }
                            AppButton{text:"Shuffle";variant:"secondary";available:productImages.model.length>1;onClicked:productImages.shuffleImages()}
                            AppButton{text:"Clear";variant:"ghost";onClicked:productImages.clearImages()}
                        }
                        Text { text:"The first photo is the Marketplace cover. Remove any single photo, reorder it, or make another photo the cover."; color:Theme.textMuted; font.pixelSize:Typography.caption; wrapMode:Text.WordWrap; Layout.fillWidth:true }
                        ImageStrip{id:productImages;Layout.fillWidth:true;productMode:true}
                    }
                }
            }
        }
        Item { Layout.fillWidth:true;implicitHeight:2 }
        RowLayout { Layout.fillWidth:true;Text{id:message;text:"";color:Theme.textMuted;font.pixelSize:Typography.caption;Layout.fillWidth:true}AppButton{text:"Reset Tracking";variant:"ghost";onClicked:{tracking.currentIndex=0;message.text="Tracking reset for this data group."}}AppButton{text:"Import";variant:"secondary";onClicked:importPicker.open()}AppButton{text:"Export";variant:"secondary";onClicked:exportPicker.open()}AppButton{text:"Cancel";variant:"ghost";onClicked:root.reject()}AppButton{text:"Save";onClicked:{if(appBridge.saveItemDataGroup(root.groupName,root.payload()))root.accept()}} }
    }

    component WorkspaceOption: CheckBox {
        id: optionControl
        implicitHeight: 42
        implicitWidth: Math.max(150, optionLabel.implicitWidth + 58)
        leftPadding: 12
        rightPadding: 14
        spacing: 9
        hoverEnabled: true

        indicator: Rectangle {
            implicitWidth: 19
            implicitHeight: 19
            x: optionControl.leftPadding
            y: optionControl.height / 2 - height / 2
            radius: 6
            color: optionControl.checked ? Theme.primary : Theme.surfaceElevated
            border.width: 1
            border.color: optionControl.checked ? Theme.primary : (optionControl.hovered ? Theme.focus : Theme.borderStrong)
            Text {
                anchors.centerIn: parent
                text: "✓"
                visible: optionControl.checked
                color: Theme.textOnBrand
                font.pixelSize: 12
                font.bold: true
            }
            Behavior on color { ColorAnimation { duration: Animation.hover } }
        }

        contentItem: Text {
            id: optionLabel
            leftPadding: optionControl.indicator.width + optionControl.spacing
            rightPadding: optionControl.rightPadding
            text: optionControl.text
            color: Theme.textPrimary
            font.family: Typography.family
            font.pixelSize: Typography.small
            font.weight: optionControl.checked ? Font.DemiBold : Font.Medium
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }

        background: Rectangle {
            radius: Theme.buttonRadius
            color: optionControl.checked
                   ? (Theme.light ? "#DCE9FF" : "#A824477A")
                   : optionControl.down ? Theme.surfacePressed
                   : optionControl.hovered ? Theme.surfaceHover
                   : Theme.surfaceSecondary
            border.width: 1
            border.color: optionControl.checked
                          ? Theme.primary
                          : optionControl.hovered ? Theme.focus : Theme.borderStrong
            Rectangle {
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.margins: 2
                height: 1
                radius: 1
                color: optionControl.checked || optionControl.hovered ? Theme.glassHighlight : "transparent"
            }
            Behavior on color { ColorAnimation { duration: Animation.hover } }
        }

        scale: optionControl.down ? .985 : 1
        Behavior on scale { NumberAnimation { duration: Animation.press; easing.type:Easing.OutCubic } }
    }

    component ImageStrip: ListView {
        id: strip
        property bool productMode: false
        implicitHeight: model && model.length ? 116 : 0
        visible: model && model.length > 0
        orientation: ListView.Horizontal
        spacing: 10
        clip: true

        function commit(copy) {
            strip.model = copy
            if (strip.productMode)
                root.saveProduct()
        }
        function clearImages() { commit([]) }
        function removeImage(position) {
            var copy = strip.model.slice(0)
            if (position < 0 || position >= copy.length) return
            copy.splice(position, 1)
            commit(copy)
            message.text = "Photo removed."
        }
        function moveImage(position, delta) {
            var next = position + delta
            var copy = strip.model.slice(0)
            if (position < 0 || position >= copy.length || next < 0 || next >= copy.length) return
            var temp = copy[position]
            copy[position] = copy[next]
            copy[next] = temp
            commit(copy)
        }
        function makeCover(position) {
            var copy = strip.model.slice(0)
            if (position <= 0 || position >= copy.length) return
            var selected = copy.splice(position, 1)[0]
            copy.unshift(selected)
            commit(copy)
            message.text = "Cover photo updated."
        }
        function shuffleImages() {
            var copy = strip.model.slice(0)
            for (var i = copy.length - 1; i > 0; i--) {
                var j = Math.floor(Math.random() * (i + 1))
                var temp = copy[i]
                copy[i] = copy[j]
                copy[j] = temp
            }
            commit(copy)
            message.text = "Photo order shuffled."
        }

        delegate: Rectangle {
            id: imageTile
            required property string modelData
            required property int index
            width: 128
            height: 108
            radius: Theme.radiusSmall
            color: Theme.surfaceSecondary
            border.width: index === 0 ? 2 : 1
            border.color: index === 0 ? Theme.primary : Theme.borderStrong
            clip: true

            Image {
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: parent.top
                height: 78
                anchors.margins: 4
                source: appBridge.localFileUrl(modelData)
                fillMode: Image.PreserveAspectCrop
                asynchronous: true
            }

            Rectangle {
                visible: index === 0
                anchors.left: parent.left
                anchors.top: parent.top
                anchors.margins: 8
                radius: 5
                width: coverText.implicitWidth + 12
                height: 22
                color: Theme.primary
                Text { id:coverText; anchors.centerIn:parent; text:"COVER"; color:"white"; font.pixelSize:9; font.weight:Font.Bold }
            }

            Rectangle {
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.margins: 7
                width: 24
                height: 24
                radius: 12
                color: Theme.glassNavigation
                border.color: Theme.borderStrong
                Text { anchors.centerIn:parent; text:"×"; color:Theme.textPrimary; font.pixelSize:16; font.weight:Font.Bold }
                TapHandler { onTapped: strip.removeImage(index) }
            }

            Row {
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.bottom: parent.bottom
                anchors.bottomMargin: 5
                spacing: 3
                Rectangle {
                    width: 28; height: 22; radius:5; color:Theme.surfaceHover; opacity:index > 0 ? 1 : .35
                    Text { anchors.centerIn:parent; text:"‹"; color:Theme.textPrimary; font.pixelSize:16 }
                    TapHandler { enabled:index > 0; onTapped:strip.moveImage(index, -1) }
                }
                Rectangle {
                    width: 48; height: 22; radius:5; color:index === 0 ? Theme.surfacePressed : Theme.surfaceHover
                    Text { anchors.centerIn:parent; text:index === 0 ? "Cover" : "Cover"; color:Theme.textPrimary; font.pixelSize:9; font.weight:Font.DemiBold }
                    TapHandler { enabled:index > 0; onTapped:strip.makeCover(index) }
                }
                Rectangle {
                    width: 28; height: 22; radius:5; color:Theme.surfaceHover; opacity:index < strip.count - 1 ? 1 : .35
                    Text { anchors.centerIn:parent; text:"›"; color:Theme.textPrimary; font.pixelSize:16 }
                    TapHandler { enabled:index < strip.count - 1; onTapped:strip.moveImage(index, 1) }
                }
            }
        }
    }
    FileDialog { id:imagePicker;title:"Choose listing photos";fileMode:FileDialog.OpenFiles;nameFilters:["Images (*.png *.jpg *.jpeg *.webp)"];onAccepted:root.appendImages(selectedFiles) }
    FolderDialog { id:photoFolderPicker;title:"Choose a folder containing listing photos";onAccepted:root.importPhotoFolder(selectedFolder) }
    FolderDialog { id:bulkPicker;title:"Choose Bulk Photos Folder";onAccepted:bulkPathField.text=appBridge.localPath(selectedFolder) }
    FolderDialog { id:singlePicker;title:"Choose Single Photo Folder";onAccepted:singlePathField.text=appBridge.localPath(selectedFolder) }
    FileDialog { id:importPicker;title:"Import data group";fileMode:FileDialog.OpenFile;nameFilters:["JSON (*.json)"];onAccepted:{var result=appBridge.importItemDataGroup(root.groupName,selectedFile);if(result.ok){root.applyData(result.data);message.text=result.message+" Click Save to keep it."}} }
    FileDialog { id:exportPicker;title:"Export data group";fileMode:FileDialog.SaveFile;defaultSuffix:"json";nameFilters:["JSON (*.json)"];onAccepted:appBridge.exportItemDataGroup(root.groupName,root.payload(),selectedFile) }
    AppDialog { id:newGroupDialog;anchors.centerIn:parent;title:"Create data group";contentItem:ColumnLayout{width:380;spacing:16;AppTextField{id:newGroupName;Layout.fillWidth:true;label:"Group name"}RowLayout{Layout.alignment:Qt.AlignRight;AppButton{text:"Cancel";variant:"ghost";onClicked:newGroupDialog.reject()}AppButton{text:"Create";onClicked:{if(appBridge.createItemDataGroup(newGroupName.text)){newGroupDialog.accept();var groups=appBridge.listingGroups;group.currentIndex=groups.indexOf(newGroupName.text.trim());root.loadGroup(newGroupName.text.trim())}}}}} }
    AppDialog { id:deleteGroupDialog;anchors.centerIn:parent;title:"Delete data group?";contentItem:ColumnLayout{width:390;spacing:16;Text{Layout.fillWidth:true;text:"Delete '"+root.groupName+"'? Account assignments using it will move to another group.";color:Theme.textSecondary;wrapMode:Text.WordWrap}RowLayout{Layout.alignment:Qt.AlignRight;AppButton{text:"Cancel";variant:"ghost";onClicked:deleteGroupDialog.reject()}AppButton{text:"Delete";variant:"danger";onClicked:{if(appBridge.deleteItemDataGroup(root.groupName)){deleteGroupDialog.accept();var groups=appBridge.listingGroups;group.currentIndex=0;root.loadGroup(groups[0])}}}}} }
    AppDialog { id:deleteAllDialog;anchors.centerIn:parent;title:"Delete all products?";contentItem:ColumnLayout{width:380;spacing:16;Text{Layout.fillWidth:true;text:"Remove every product in this data group?";color:Theme.textSecondary;wrapMode:Text.WordWrap}RowLayout{Layout.alignment:Qt.AlignRight;AppButton{text:"Cancel";variant:"ghost";onClicked:deleteAllDialog.reject()}AppButton{text:"Delete All";variant:"danger";onClicked:{root.products=[];root.productIndex=-1;root.loadProduct(-1);deleteAllDialog.accept()}}}} }
    AppDialog {
        id: combineFolderDialog
        anchors.centerIn: parent
        title: "Combine Bulk & Single Photo Folders"
        contentItem: ColumnLayout {
            width: Math.min(540, root.width - 40)
            spacing: Spacing.md
            Text {
                text: "Combine 5-6 unique rotating photos from a Bulk Folder with 1 photo from a Single Folder for each draft (as per bot workflow chart)."
                color: Theme.textSecondary
                font.pixelSize: Typography.small
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
            }
            AppTextField { id: bulkPathField; label: "Bulk Photos Folder (Multiple listing photos)"; Layout.fillWidth: true; placeholderText: "Folder path with bulk photos..." }
            RowLayout {
                Layout.fillWidth: true
                AppButton { text: "Browse Bulk Folder"; variant: "secondary"; onClicked: bulkPicker.open() }
            }
            AppTextField { id: singlePathField; label: "Single Photo Folder (Hero / brand photo)"; Layout.fillWidth: true; placeholderText: "Folder path with single photo..." }
            RowLayout {
                Layout.fillWidth: true
                AppButton { text: "Browse Single Folder"; variant: "secondary"; onClicked: singlePicker.open() }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: Spacing.md
                Text { text: "Bulk photos per draft:"; color: Theme.textSecondary; font.pixelSize: Typography.small }
                AppSpinBox { id: bulkCountSpin; from: 1; to: 9; value: 5 }
            }
            RowLayout {
                Layout.fillWidth: true
                Layout.topMargin: Spacing.sm
                spacing: Spacing.sm
                AppButton {
                    text: "Generate Drafts"
                    Layout.fillWidth: true
                    onClicked: {
                        var res = appBridge.combinePhotoFolders(bulkPathField.text.trim(), singlePathField.text.trim(), bulkCountSpin.value)
                        if (!res.ok || !res.drafts || !res.drafts.length) {
                            message.text = res.message || "Failed to combine photo folders."
                            return
                        }
                        var newProds = []
                        var tList = root.lines(titles.text)
                        var dText = description.text.trim()
                        var lList = root.lines(locations.text)
                        for (var i = 0; i < res.drafts.length; i++) {
                            var p = root.emptyProduct()
                            p.title = tList.length ? tList[i % tList.length] : ("Product Draft #" + (i + 1))
                            p.price = minPrice.text.trim() || maxPrice.text.trim() || ""
                            p.category = category.currentText
                            p.condition = condition.currentText
                            p.availability = availability.currentText
                            p.description = dText
                            p.locations = lList.slice(0)
                            p.images = res.drafts[i]
                            newProds.push(p)
                        }
                        root.products = newProds
                        root.productIndex = 0
                        mode.currentIndex = 1
                        productList.currentIndex = 0
                        root.loadProduct(0)
                        combineFolderDialog.accept()
                        message.text = "Generated " + newProds.length + " multi-photo product drafts!"
                    }
                }
                AppButton { text: "Cancel"; variant: "ghost"; onClicked: combineFolderDialog.reject() }
            }
        }
    }
}
