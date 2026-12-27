import QtQuick 2.15
import QtQuick.Controls 2.15
import "../theme"

Slider {
    id: control
    implicitHeight: 28
    background: Rectangle {
        x: control.leftPadding; y: control.topPadding + control.availableHeight / 2 - height / 2
        implicitWidth: 200; implicitHeight: 5
        width: control.availableWidth; height: implicitHeight; radius: 3; color: Theme.border
        Rectangle {
            width: control.visualPosition * parent.width; height: parent.height; radius: 3
            gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: Colors.blueStart } GradientStop { position: 0.55; color: Colors.blueMid } GradientStop { position: 1; color: Colors.blueEnd } }
        }
    }
    handle: Rectangle {
        x: control.leftPadding + control.visualPosition * (control.availableWidth - width)
        y: control.topPadding + control.availableHeight / 2 - height / 2
        implicitWidth: control.pressed ? 17 : 15; implicitHeight: implicitWidth
        radius: width / 2; color: Theme.surfaceElevated; border.width: 3; border.color: Theme.primary
        Behavior on implicitWidth { NumberAnimation { duration: Theme.fast } }
    }
}
