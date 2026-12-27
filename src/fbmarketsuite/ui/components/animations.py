"""Paint-safe, fluid native Qt motion used throughout the application."""

from __future__ import annotations

from PySide6.QtCore import (
    QAbstractAnimation,
    QEasingCurve,
    QEvent,
    QObject,
    QPoint,
    QPropertyAnimation,
    QSequentialAnimationGroup,
)
from PySide6.QtWidgets import QAbstractButton, QApplication, QDialog, QMenu, QWidget


def animate_width(widget: QWidget, start: int, end: int, duration: int = 360) -> QPropertyAnimation:
    """Animate a responsive panel with a soft Fluent/Apple-style deceleration."""
    animation = QPropertyAnimation(widget, b"maximumWidth", widget)
    animation.setStartValue(start)
    animation.setEndValue(end)
    animation.setDuration(duration)
    animation.setEasingCurve(QEasingCurve.OutQuint)
    animation.start()
    return animation


def animate_entry(widget: QWidget, offset: QPoint = QPoint(14, 0), duration: int = 300):
    """Slide a newly selected page into place without graphics effects or repaint glitches."""
    final_position = widget.pos()
    animation = QPropertyAnimation(widget, b"pos", widget)
    animation.setStartValue(final_position + offset)
    animation.setEndValue(final_position)
    animation.setDuration(duration)
    animation.setEasingCurve(QEasingCurve.OutQuint)
    animation.start()
    return animation


class FluidMotionController(QObject):
    """Application-wide hover lift, press bounce, and popup entrance motion.

    Only widget position and top-level opacity are animated.  This deliberately
    avoids QGraphicsEffect, which can cause stale or blank child-widget paints
    on some Windows GPU/Qt combinations.
    """

    def __init__(self, app: QApplication):
        super().__init__(app)
        self._app = app
        self._base_positions: dict[int, QPoint] = {}
        self._animations: dict[int, QAbstractAnimation] = {}
        app.installEventFilter(self)

    def _remember_base(self, button: QAbstractButton) -> QPoint:
        key = id(button)
        if key not in self._base_positions:
            self._base_positions[key] = button.pos()
            button.destroyed.connect(lambda _=None, item=key: self._forget(item))
        return self._base_positions[key]

    def _forget(self, key: int):
        self._base_positions.pop(key, None)
        self._animations.pop(key, None)

    def _move(self, widget: QWidget, target: QPoint, duration: int, curve: QEasingCurve.Type):
        key = id(widget)
        current = self._animations.pop(key, None)
        if current and current.state() == QAbstractAnimation.Running:
            current.stop()
        animation = QPropertyAnimation(widget, b"pos", self)
        animation.setStartValue(widget.pos())
        animation.setEndValue(target)
        animation.setDuration(duration)
        animation.setEasingCurve(curve)
        animation.finished.connect(lambda item=key: self._animations.pop(item, None))
        self._animations[key] = animation
        animation.start()

    def _bounce_release(self, button: QAbstractButton):
        key = id(button)
        base = self._remember_base(button)
        current = self._animations.pop(key, None)
        if current and current.state() == QAbstractAnimation.Running:
            current.stop()
        sequence = QSequentialAnimationGroup(self)
        lift = QPropertyAnimation(button, b"pos", sequence)
        lift.setStartValue(button.pos())
        lift.setEndValue(base - QPoint(0, 3))
        lift.setDuration(90)
        lift.setEasingCurve(QEasingCurve.OutCubic)
        settle = QPropertyAnimation(button, b"pos", sequence)
        settle.setStartValue(base - QPoint(0, 3))
        settle.setEndValue(base)
        settle.setDuration(180)
        settle.setEasingCurve(QEasingCurve.OutBack)
        sequence.addAnimation(lift)
        sequence.addAnimation(settle)
        sequence.finished.connect(lambda item=key: self._animations.pop(item, None))
        self._animations[key] = sequence
        sequence.start()

    def _animate_popup(self, widget: QWidget):
        if widget.property("fluidAnimationRunning"):
            return
        widget.setProperty("fluidAnimationRunning", True)
        # Fade only. Moving an already laid-out native dialog could expose a
        # stale frame or make modal popups jump on high-DPI Windows displays.
        widget.setWindowOpacity(0.96)
        opacity = QPropertyAnimation(widget, b"windowOpacity", widget)
        opacity.setStartValue(0.96)
        opacity.setEndValue(1.0)
        opacity.setDuration(140)
        opacity.setEasingCurve(QEasingCurve.OutCubic)
        opacity.finished.connect(lambda: widget.setProperty("fluidAnimationRunning", False))
        widget._fluid_show_animation = opacity
        opacity.start()

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Show and isinstance(watched, (QDialog, QMenu)):
            self._animate_popup(watched)
        return super().eventFilter(watched, event)
