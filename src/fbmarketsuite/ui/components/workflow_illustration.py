"""PowerPoint-style painted workflow scenes for the in-app visual guide."""

from PySide6.QtCore import Property, QEasingCurve, QPointF, QPropertyAnimation, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget


class WorkflowIllustration(QWidget):
    SCENE_TITLES = (
        "1. Read your dashboard",
        "2. Add marketplace IDs",
        "3. Build a reusable data group",
        "4. Select accounts and automation",
        "5. Review the isolated browser",
        "6. Prepare Like and Comment",
        "7. Collect listing data to CSV",
        "8. Confirm results and readiness",
    )

    def __init__(self, parent=None):
        super().__init__(parent)
        self.scene = 0
        self._reveal = 1.0
        self._animation = None
        self.setMinimumHeight(230)

    def get_reveal(self) -> float:
        return self._reveal

    def set_reveal(self, value: float):
        self._reveal = value
        self.update()

    reveal = Property(float, get_reveal, set_reveal)

    def set_scene(self, scene: int, animate: bool = True):
        self.scene = max(0, min(scene, len(self.SCENE_TITLES) - 1))
        if not animate:
            self.set_reveal(1.0)
            return
        self._animation = QPropertyAnimation(self, b"reveal", self)
        self._animation.setStartValue(0.0)
        self._animation.setEndValue(1.0)
        self._animation.setDuration(360)
        self._animation.setEasingCurve(QEasingCurve.OutCubic)
        self._animation.start()

    @staticmethod
    def _rounded(painter: QPainter, rect: QRectF, color: QColor, radius: float = 10, pen: QColor | None = None):
        painter.setBrush(color)
        painter.setPen(QPen(pen, 1) if pen else Qt.NoPen)
        painter.drawRoundedRect(rect, radius, radius)

    @staticmethod
    def _text(painter: QPainter, rect: QRectF, text: str, size: int = 10, color: str = "#E2E8F0", bold: bool = False, align=Qt.AlignLeft | Qt.AlignVCenter):
        font = QFont("Segoe UI", size)
        font.setBold(bold)
        painter.setFont(font)
        painter.setPen(QColor(color))
        painter.drawText(rect, align, text)

    def _arrow(self, painter: QPainter, start: QPointF, end: QPointF):
        pen = QPen(QColor("#FBBF24"), 3)
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)
        painter.drawLine(start, end)
        direction = start - end
        length = max(1.0, (direction.x() ** 2 + direction.y() ** 2) ** 0.5)
        unit = QPointF(direction.x() / length, direction.y() / length)
        normal = QPointF(-unit.y(), unit.x())
        painter.drawLine(end, end + unit * 11 + normal * 6)
        painter.drawLine(end, end + unit * 11 - normal * 6)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        outer = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        gradient = QLinearGradient(outer.topLeft(), outer.bottomRight())
        gradient.setColorAt(0, QColor("#0B1220"))
        gradient.setColorAt(0.55, QColor("#14213A"))
        gradient.setColorAt(1, QColor("#24164D"))
        painter.setBrush(gradient)
        painter.setPen(QPen(QColor("#334155"), 1))
        painter.drawRoundedRect(outer, 20, 20)

        painter.save()
        painter.setOpacity(max(0.15, self._reveal))
        painter.translate((1.0 - self._reveal) * 55, 0)
        self._text(painter, QRectF(28, 12, outer.width() - 56, 30), self.SCENE_TITLES[self.scene], 13, "#FFFFFF", True)
        canvas = QRectF(28, 48, outer.width() - 56, outer.height() - 68)
        self._rounded(painter, canvas, QColor("#111C30"), 14, QColor("#3B82F6"))
        sidebar = QRectF(canvas.left() + 10, canvas.top() + 10, 96, canvas.height() - 20)
        self._rounded(painter, sidebar, QColor("#0F172A"), 10)
        self._text(painter, QRectF(sidebar.left() + 10, sidebar.top() + 8, 76, 24), "LASHARY", 9, "#60A5FA", True, Qt.AlignCenter)
        for row in range(8):
            y = sidebar.top() + 39 + row * 21
            color = QColor("#1E3A5F") if row == min(self.scene, 7) else QColor("#172033")
            self._rounded(painter, QRectF(sidebar.left() + 9, y, 78, 16), color, 5)

        work = QRectF(sidebar.right() + 12, canvas.top() + 10, canvas.width() - sidebar.width() - 34, canvas.height() - 20)
        if self.scene == 0:
            self._draw_dashboard(painter, work)
        elif self.scene == 1:
            self._draw_accounts(painter, work)
        elif self.scene == 2:
            self._draw_data(painter, work)
        elif self.scene == 3:
            self._draw_automation(painter, work)
        elif self.scene == 4:
            self._draw_browser(painter, work)
        elif self.scene == 5:
            self._draw_engagement(painter, work)
        elif self.scene == 6:
            self._draw_scrape(painter, work)
        else:
            self._draw_results(painter, work)
        painter.restore()

    def _draw_dashboard(self, painter: QPainter, r: QRectF):
        self._text(painter, QRectF(r.left(), r.top(), r.width(), 24), "OVERVIEW — live work analytics", 11, "#F8FAFC", True)
        gap = 8
        card_w = (r.width() - gap * 2) / 3
        for index in range(6):
            x = r.left() + (index % 3) * (card_w + gap)
            y = r.top() + 32 + (index // 3) * 58
            self._rounded(painter, QRectF(x, y, card_w, 50), QColor("#1E293B"), 8, QColor("#294B78"))
            self._text(painter, QRectF(x + 10, y + 5, card_w - 20, 15), ("IDs", "Drafts", "Jobs", "Today", "Worked", "Health")[index], 8, "#94A3B8")
            self._text(painter, QRectF(x + 10, y + 20, card_w - 20, 24), str((12, 8, 36, 5, 9, "94%")[index]), 14, "#60A5FA", True)
        self._arrow(painter, QPointF(r.right() - 18, r.bottom() - 18), QPointF(r.left() + card_w * 2.4, r.top() + 55))

    def _draw_accounts(self, painter: QPainter, r: QRectF):
        self._text(painter, QRectF(r.left(), r.top(), r.width(), 24), "MARKETPLACE ACCOUNTS", 11, "#F8FAFC", True)
        button = QRectF(r.right() - 125, r.top(), 125, 28)
        self._rounded(painter, button, QColor("#2563EB"), 7)
        self._text(painter, button, "+ ADD ACCOUNT", 9, "#FFFFFF", True, Qt.AlignCenter)
        table = QRectF(r.left(), r.top() + 38, r.width(), r.height() - 38)
        self._rounded(painter, table, QColor("#172033"), 8, QColor("#334155"))
        headers = ("PROFILE", "GROUP", "BROWSER", "STATUS")
        for col, text in enumerate(headers):
            x = table.left() + col * table.width() / 4
            self._text(painter, QRectF(x + 8, table.top() + 4, table.width() / 4 - 12, 20), text, 8, "#CBD5E1", True)
        for row in range(3):
            y = table.top() + 30 + row * 36
            painter.setPen(QPen(QColor("#334155"), 1))
            painter.drawLine(QPointF(table.left(), y), QPointF(table.right(), y))
            self._text(painter, QRectF(table.left() + 8, y + 5, 130, 24), f"Account {row + 1}", 9)
            self._rounded(painter, QRectF(table.right() - 78, y + 7, 62, 20), QColor("#064E3B"), 6)
            self._text(painter, QRectF(table.right() - 78, y + 7, 62, 20), "READY", 8, "#6EE7B7", True, Qt.AlignCenter)
        self._arrow(painter, QPointF(button.center().x(), button.bottom() + 48), button.center())

    def _draw_data(self, painter: QPainter, r: QRectF):
        self._text(painter, QRectF(r.left(), r.top(), r.width(), 24), "DATA WORKSPACE — reusable listing group", 11, "#F8FAFC", True)
        left = QRectF(r.left(), r.top() + 34, r.width() * 0.58, r.height() - 34)
        right = QRectF(left.right() + 10, left.top(), r.right() - left.right() - 10, left.height())
        for index, label in enumerate(("Data group: Furniture", "Titles: 24 ready", "Description", "Locations: 8")):
            y = left.top() + index * 36
            self._rounded(painter, QRectF(left.left(), y, left.width(), 28), QColor("#1E293B"), 7, QColor("#334155"))
            self._text(painter, QRectF(left.left() + 10, y, left.width() - 20, 28), label, 9)
        self._rounded(painter, right, QColor("#1E293B"), 8, QColor("#334155"))
        self._text(painter, QRectF(right.left(), right.top() + 6, right.width(), 22), "PRODUCT IMAGES", 8, "#94A3B8", True, Qt.AlignCenter)
        for index in range(4):
            x = right.left() + 10 + (index % 2) * (right.width() - 26) / 2
            y = right.top() + 35 + (index // 2) * 52
            self._rounded(painter, QRectF(x, y, (right.width() - 34) / 2, 42), QColor("#294B78"), 6)
        self._arrow(painter, QPointF(right.left() - 25, right.center().y()), QPointF(right.left() + 8, right.center().y()))

    def _draw_automation(self, painter: QPainter, r: QRectF):
        selector = QRectF(r.left(), r.top(), r.width(), 34)
        self._rounded(painter, selector, QColor("#1E293B"), 8, QColor("#3B82F6"))
        self._text(painter, QRectF(selector.left() + 12, selector.top(), selector.width() - 24, 34), "AUTOMATION: New Account Slow Listings  ▾", 9, "#E2E8F0", True)
        tabs_y = r.top() + 44
        for index, label in enumerate(("AUTH", "COOKIES", "BATCH AUTH", "BATCH COOKIES")):
            x = r.left() + index * 90
            self._rounded(painter, QRectF(x, tabs_y, 84, 25), QColor("#1E3A5F") if index == 3 else QColor("#172033"), 6)
            self._text(painter, QRectF(x, tabs_y, 84, 25), label, 7, "#BFDBFE", True, Qt.AlignCenter)
        table = QRectF(r.left(), tabs_y + 35, r.width(), r.height() - 113)
        self._rounded(painter, table, QColor("#172033"), 8, QColor("#334155"))
        for row in range(3):
            y = table.top() + 12 + row * 27
            self._rounded(painter, QRectF(table.left() + 10, y, 16, 16), QColor("#2563EB"), 4)
            self._text(painter, QRectF(table.left() + 38, y - 2, 150, 20), f"ID 1000{row + 1}", 8)
            self._text(painter, QRectF(table.right() - 90, y - 2, 75, 20), "READY", 8, "#6EE7B7", True)
        start = QRectF(r.left(), r.bottom() - 32, r.width(), 30)
        self._rounded(painter, start, QColor("#2563EB"), 8)
        self._text(painter, start, "START AUTOMATION", 9, "#FFFFFF", True, Qt.AlignCenter)
        self._arrow(painter, QPointF(start.center().x(), start.top() - 38), QPointF(start.center().x(), start.top() - 2))

    def _draw_browser(self, painter: QPainter, r: QRectF):
        browser = QRectF(r.left(), r.top(), r.width(), r.height())
        self._rounded(painter, browser, QColor("#F8FAFC"), 10, QColor("#60A5FA"))
        self._rounded(painter, QRectF(browser.left(), browser.top(), browser.width(), 30), QColor("#CBD5E1"), 10)
        for index, color in enumerate(("#EF4444", "#F59E0B", "#22C55E")):
            painter.setBrush(QColor(color))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPointF(browser.left() + 14 + index * 16, browser.top() + 15), 5, 5)
        self._rounded(painter, QRectF(browser.left() + 70, browser.top() + 7, browser.width() - 90, 17), QColor("#FFFFFF"), 6)
        self._text(painter, QRectF(browser.left() + 80, browser.top() + 7, browser.width() - 110, 17), "facebook.com/marketplace/create", 7, "#475569")
        self._text(painter, QRectF(browser.left() + 22, browser.top() + 42, browser.width() * .48, 22), "CREATE LISTING", 11, "#0F172A", True)
        for index, text in enumerate(("Title", "Price", "Category", "Location")):
            y = browser.top() + 72 + index * 29
            self._rounded(painter, QRectF(browser.left() + 20, y, browser.width() * .46, 22), QColor("#E2E8F0"), 5)
            self._text(painter, QRectF(browser.left() + 28, y, browser.width() * .42, 22), text, 8, "#475569")
        preview = QRectF(browser.center().x() + 25, browser.top() + 48, browser.width() * .40, browser.height() - 65)
        self._rounded(painter, preview, QColor("#DBEAFE"), 8, QColor("#60A5FA"))
        self._text(painter, QRectF(preview.left(), preview.top() + 8, preview.width(), 20), "LIVE PREVIEW", 8, "#1D4ED8", True, Qt.AlignCenter)
        self._arrow(painter, QPointF(browser.center().x() - 18, browser.center().y()), QPointF(preview.left() + 8, preview.center().y()))

    def _draw_engagement(self, painter: QPainter, r: QRectF):
        self._text(painter, QRectF(r.left(), r.top(), r.width(), 24), "LIKE & COMMENT — review first", 11, "#F8FAFC", True)
        post = QRectF(r.left(), r.top() + 34, r.width() * .58, r.height() - 34)
        self._rounded(painter, post, QColor("#F8FAFC"), 10, QColor("#60A5FA"))
        self._rounded(painter, QRectF(post.left() + 14, post.top() + 12, 34, 34), QColor("#3B82F6"), 17)
        self._text(painter, QRectF(post.left() + 58, post.top() + 12, post.width() - 70, 20), "Example marketplace post", 8, "#0F172A", True)
        self._rounded(painter, QRectF(post.left() + 14, post.top() + 56, post.width() - 28, 52), QColor("#DBEAFE"), 7)
        self._text(painter, QRectF(post.left() + 18, post.top() + 116, post.width() - 36, 24), "Like     Comment     Share", 8, "#334155", True, Qt.AlignCenter)
        comment = QRectF(post.left() + 18, post.bottom() - 35, post.width() - 36, 24)
        self._rounded(painter, comment, QColor("#E2E8F0"), 10)
        self._text(painter, QRectF(comment.left() + 9, comment.top(), comment.width() - 18, 24), "Your prepared comment…", 8, "#475569")
        settings = QRectF(post.right() + 12, post.top(), r.right() - post.right() - 12, post.height())
        self._rounded(painter, settings, QColor("#172033"), 9, QColor("#334155"))
        self._text(painter, QRectF(settings.left(), settings.top() + 10, settings.width(), 22), "SAFE MODE", 9, "#F8FAFC", True, Qt.AlignCenter)
        for index, text in enumerate(("✓ Isolated profile", "✓ Comment prepared", "○ Final submit paused")):
            self._text(painter, QRectF(settings.left() + 16, settings.top() + 48 + index * 31, settings.width() - 28, 23), text, 8, "#6EE7B7" if index < 2 else "#FBBF24")
        self._arrow(painter, QPointF(settings.left() - 4, settings.bottom() - 25), QPointF(comment.right() - 8, comment.center().y()))

    def _draw_scrape(self, painter: QPainter, r: QRectF):
        self._text(painter, QRectF(r.left(), r.top(), r.width(), 24), "SCRAPE DATA — selected fields to CSV", 11, "#F8FAFC", True)
        url_box = QRectF(r.left(), r.top() + 34, r.width() * .48, r.height() - 34)
        self._rounded(painter, url_box, QColor("#172033"), 9, QColor("#334155"))
        self._text(painter, QRectF(url_box.left() + 12, url_box.top() + 8, url_box.width() - 24, 20), "MARKETPLACE URLS", 8, "#94A3B8", True)
        for index in range(3):
            y = url_box.top() + 37 + index * 31
            self._rounded(painter, QRectF(url_box.left() + 12, y, url_box.width() - 24, 23), QColor("#1E293B"), 5)
            self._text(painter, QRectF(url_box.left() + 20, y, url_box.width() - 40, 23), f"…/marketplace/item/100{index + 1}", 7)
        csv_box = QRectF(url_box.right() + 36, url_box.top(), r.right() - url_box.right() - 36, url_box.height())
        self._rounded(painter, csv_box, QColor("#ECFDF5"), 9, QColor("#22C55E"))
        self._text(painter, QRectF(csv_box.left(), csv_box.top() + 8, csv_box.width(), 22), "marketplace_data.csv", 9, "#065F46", True, Qt.AlignCenter)
        headers = ("TITLE", "PRICE", "CONDITION")
        for col, text in enumerate(headers):
            x = csv_box.left() + col * csv_box.width() / 3
            self._text(painter, QRectF(x, csv_box.top() + 41, csv_box.width() / 3, 18), text, 7, "#047857", True, Qt.AlignCenter)
        for row in range(3):
            y = csv_box.top() + 68 + row * 27
            painter.setPen(QPen(QColor("#A7F3D0"), 1))
            painter.drawLine(QPointF(csv_box.left() + 8, y), QPointF(csv_box.right() - 8, y))
        self._arrow(painter, QPointF(url_box.right() + 6, url_box.center().y()), QPointF(csv_box.left() - 5, csv_box.center().y()))

    def _draw_results(self, painter: QPainter, r: QRectF):
        left = QRectF(r.left(), r.top(), r.width() * .58, r.height())
        right = QRectF(left.right() + 12, r.top(), r.right() - left.right() - 12, r.height())
        self._text(painter, QRectF(left.left(), left.top(), left.width(), 22), "JOB HISTORY", 10, "#F8FAFC", True)
        for index, (label, color) in enumerate((("Browser opened", "#22C55E"), ("Data loaded", "#22C55E"), ("Review required", "#F59E0B"), ("Completed", "#22C55E"))):
            y = left.top() + 31 + index * 32
            painter.setBrush(QColor(color))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPointF(left.left() + 10, y + 10), 6, 6)
            self._text(painter, QRectF(left.left() + 26, y, left.width() - 30, 22), label, 9)
            if index < 3:
                painter.setPen(QPen(QColor("#475569"), 2))
                painter.drawLine(QPointF(left.left() + 10, y + 17), QPointF(left.left() + 10, y + 31))
        self._rounded(painter, right, QColor("#172033"), 9, QColor("#334155"))
        self._text(painter, QRectF(right.left(), right.top() + 8, right.width(), 22), "SYSTEM READINESS", 9, "#F8FAFC", True, Qt.AlignCenter)
        for index, label in enumerate(("Browser", "Storage", "Account", "Data", "Runner")):
            y = right.top() + 39 + index * 26
            self._rounded(painter, QRectF(right.left() + 12, y, 18, 18), QColor("#064E3B"), 5)
            self._text(painter, QRectF(right.left() + 12, y, 18, 18), "✓", 8, "#6EE7B7", True, Qt.AlignCenter)
            self._text(painter, QRectF(right.left() + 38, y, right.width() - 48, 18), label, 8)
