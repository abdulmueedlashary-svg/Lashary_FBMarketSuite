import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import QtQuick.Dialogs
import "../components"
import "../theme"

Flickable {
    id: root; property string outputPath: ""; contentWidth: width; contentHeight: content.implicitHeight + 32; clip: true; boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: AppScrollBar { }
    function fields() { var result = []; if (title.checked) result.push("title"); if (price.checked) result.push("price"); if (description.checked) result.push("description"); if (condition.checked) result.push("condition"); if (image.checked) result.push("image"); if (pageText.checked) result.push("page_text"); return result }
    ColumnLayout {
        id: content; width: root.width; spacing: Spacing.lg
        PageHeader { Layout.fillWidth: true; title: "Scrape Data"; subtitle: "Collect selected fields from Marketplace URLs you provide and export real runner results to CSV." }
        AppCard {
            Layout.fillWidth: true
            content: [
                ColumnLayout { Layout.fillWidth: true; spacing: 6; Text { text: "Account profile"; color: Theme.textSecondary; font.pixelSize: Typography.small; font.weight: Font.DemiBold } AppComboBox { id: account; Layout.fillWidth: true; model: appBridge.accountChoices; textRole: "text"; valueRole: "value" } },
                Text { text: "Marketplace URLs (one per line)"; color: Theme.textSecondary; font.pixelSize: Typography.small; font.weight: Font.DemiBold },
                AppTextArea { id: urls; Layout.fillWidth: true; preferredHeight: 150; placeholderText: "https://www.facebook.com/marketplace/item/..." },
                Text { text: "Fields to collect"; color: Theme.textSecondary; font.pixelSize: Typography.small; font.weight: Font.DemiBold },
                GridLayout { Layout.fillWidth: true; columns: root.width > 620 ? 3 : 2; AppCheckBox { id: title; text: "Title"; checked: true } AppCheckBox { id: price; text: "Price"; checked: true } AppCheckBox { id: description; text: "Description"; checked: true } AppCheckBox { id: condition; text: "Condition"; checked: true } AppCheckBox { id: image; text: "Main image URL"; checked: true } AppCheckBox { id: pageText; text: "Visible page text" } },
                RowLayout { Layout.fillWidth: true; AppButton { text: "Choose CSV"; variant: "secondary"; onClicked: csvPicker.open() } Text { text: root.outputPath || "No output selected"; color: Theme.textMuted; font.pixelSize: Typography.caption; Layout.fillWidth: true; elide: Text.ElideMiddle } },
                AppButton { Layout.fillWidth: true; text: appBridge.running ? "Data collection running…" : "Start Data Collection"; available: !appBridge.running; onClicked: appBridge.startScraping(account.currentValue || "", urls.text, root.fields(), root.outputPath) }
            ]
        }
    }
    FileDialog { id:csvPicker;title:"Save collected data";fileMode:FileDialog.SaveFile;defaultSuffix:"csv";nameFilters:["CSV (*.csv)"];onAccepted:{var path=appBridge.localPath(selectedFile);root.outputPath=path.toLowerCase().endsWith(".csv")?path:path+".csv"} }
}
