import QtQuick 2.15
import QtQuick.Layouts 1.15

ColumnLayout {
    id: root
    spacing: 8
    property var notices: []
    function show(kind, message) {
        var next = notices.filter(function(item) { return item.message !== message })
        next.unshift({"kind": kind, "message": message, "stamp": Date.now()})
        notices = next.slice(0, 3)
        clearTimer.restart()
    }
    Repeater {
        model: root.notices
        Toast { required property var modelData; shown: true; kind: modelData.kind; message: modelData.message }
    }
    Timer { id: clearTimer; interval: 4200; onTriggered: root.notices = [] }
}
