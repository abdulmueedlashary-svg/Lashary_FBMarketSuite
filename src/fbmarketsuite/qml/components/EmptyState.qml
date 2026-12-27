import QtQuick 2.15
import "../theme"
Item { property string title: "Nothing here yet"; property string message: ""; implicitHeight: 160; Text { anchors.centerIn: parent; width: parent.width - 40; text: title + "\n\n" + message; color: Theme.textSecondary; font.pixelSize: 14; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap } }
