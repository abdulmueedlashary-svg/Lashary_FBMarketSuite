pragma Singleton
import QtQuick 2.15
QtObject {
    readonly property int press: Theme.reducedMotion ? 0 : 80
    readonly property int hover: Theme.reducedMotion ? 0 : 110
    readonly property int state: Theme.reducedMotion ? 0 : 150
    readonly property int normal: Theme.reducedMotion ? 0 : 190
    readonly property int page: Theme.reducedMotion ? 0 : 220
    readonly property int slow: Theme.reducedMotion ? 0 : 240
}
