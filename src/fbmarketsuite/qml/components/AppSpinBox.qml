import QtQuick 2.15
import QtQuick.Controls 2.15
import "../theme"

SpinBox {
    id: control
    implicitHeight: 42
    editable: true

    function restoreEditor() {
        editor.editingText = false
        editor.text = control.textFromValue(control.value, control.locale)
    }

    function commitEditor() {
        var parsed = control.valueFromText(editor.text, control.locale)
        if (typeof parsed !== "number" || !isFinite(parsed)) {
            restoreEditor()
            return false
        }

        // QML SpinBox values are integers. Callers that need decimals keep a
        // scaled integer (for example 15 == 1.5 seconds), which also prevents
        // floating-point drift.
        control.value = Math.max(control.from, Math.min(control.to, Math.round(parsed)))
        restoreEditor()
        return true
    }

    function stepUp() {
        commitEditor()
        if (control.value < control.to)
            control.value = Math.min(control.to, control.value + control.stepSize)
        restoreEditor()
    }

    function stepDown() {
        commitEditor()
        if (control.value > control.from)
            control.value = Math.max(control.from, control.value - control.stepSize)
        restoreEditor()
    }

    Keys.onUpPressed: function(event) {
        control.stepUp()
        event.accepted = true
    }
    Keys.onDownPressed: function(event) {
        control.stepDown()
        event.accepted = true
    }

    onValueChanged: {
        if (!editor.editingText)
            restoreEditor()
    }

    contentItem: TextInput {
        id: editor
        objectName: "appSpinBoxEditor"
        property bool editingText: false
        color: Theme.inputText; selectionColor: Theme.inputSelection
        selectedTextColor: "white"
        font.family: Typography.family; font.pixelSize: 13
        verticalAlignment: TextInput.AlignVCenter; leftPadding: 13; rightPadding: 76
        readOnly: false
        selectByMouse: true
        persistentSelection: true
        activeFocusOnTab: true
        validator: control.validator
        inputMethodHints: Qt.ImhFormattedNumbersOnly
        onTextEdited: editingText = true
        onEditingFinished: control.commitEditor()
        Keys.onReturnPressed: function(event) {
            control.commitEditor()
            event.accepted = true
        }
        Keys.onEnterPressed: function(event) {
            control.commitEditor()
            event.accepted = true
        }
        Keys.onEscapePressed: function(event) {
            control.restoreEditor()
            event.accepted = true
        }
        Keys.onUpPressed: function(event) {
            control.stepUp()
            event.accepted = true
        }
        Keys.onDownPressed: function(event) {
            control.stepDown()
            event.accepted = true
        }
        Component.onCompleted: control.restoreEditor()
    }
    up.indicator: Rectangle {
        id: upIndicator
        objectName: "appSpinBoxUpIndicator"
        x: control.width - width - 5; y: 5; width: 32; height: control.height - 10
        z: 3
        enabled: control.enabled && control.value < control.to
        opacity: enabled ? 1 : 0.42
        radius: 7
        color: upMouse.pressed ? Theme.primaryPressed : (upMouse.containsMouse ? Theme.primaryHover : Theme.surfaceElevated)
        border.color: upMouse.containsMouse && enabled ? Theme.primary : Theme.border
        Text { anchors.centerIn: parent; text: "+"; color: Theme.textPrimary; font.pixelSize: 17; font.weight: Font.DemiBold }
        MouseArea {
            id: upMouse
            anchors.fill: parent
            enabled: upIndicator.enabled
            hoverEnabled: true
            cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
            onClicked: control.stepUp()
        }
        Behavior on color { ColorAnimation { duration: Theme.fast } }
        Behavior on opacity { NumberAnimation { duration: Theme.fast } }
    }
    down.indicator: Rectangle {
        id: downIndicator
        objectName: "appSpinBoxDownIndicator"
        x: control.width - 72; y: 5; width: 32; height: control.height - 10
        z: 3
        enabled: control.enabled && control.value > control.from
        opacity: enabled ? 1 : 0.42
        radius: 7
        color: downMouse.pressed ? Theme.primaryPressed : (downMouse.containsMouse ? Theme.primaryHover : Theme.surfaceElevated)
        border.color: downMouse.containsMouse && enabled ? Theme.primary : Theme.border
        Text { anchors.centerIn: parent; text: "−"; color: Theme.textPrimary; font.pixelSize: 17; font.weight: Font.DemiBold }
        MouseArea {
            id: downMouse
            anchors.fill: parent
            enabled: downIndicator.enabled
            hoverEnabled: true
            cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
            onClicked: control.stepDown()
        }
        Behavior on color { ColorAnimation { duration: Theme.fast } }
        Behavior on opacity { NumberAnimation { duration: Theme.fast } }
    }
    background: Rectangle {
        radius: Theme.radiusSmall
        color: !control.enabled ? Theme.inputBackground : (control.activeFocus ? Theme.inputBackgroundFocus : (control.hovered ? Theme.inputBackgroundHover : Theme.inputBackground))
        opacity: control.enabled ? 1 : 0.58
        border.width: control.activeFocus ? 2 : 1
        border.color: control.activeFocus ? Theme.inputBorderFocus : (control.hovered ? Theme.inputBorderHover : Theme.inputBorder)
        Behavior on color { ColorAnimation { duration: Theme.fast } }
        Behavior on border.color { ColorAnimation { duration: Theme.fast } }
    }
}
