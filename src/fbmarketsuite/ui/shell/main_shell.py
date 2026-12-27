"""Responsive authenticated Lashary FBMarketSuite workspace shell."""

from datetime import datetime, timezone
from pathlib import Path
from PySide6.QtCore import QSize, Qt, Signal, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QFontMetrics, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLayout,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QStackedWidget,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from fbmarketsuite.constants import (
    APP_NAME,
    APP_VERSION,
    FACEBOOK_URL,
    INSTAGRAM_URL,
    TIKTOK_URL,
    YOUTUBE_URL,
)
from fbmarketsuite.branding import application_brand_image_path
from fbmarketsuite.models.user import UserProfile
from fbmarketsuite.ui.core.account_manager_page import AccountManagerPage
from fbmarketsuite.ui.core.automation_workspace_page import AutomationWorkspacePage
from fbmarketsuite.ui.core.dashboard_page import DashboardPage
from fbmarketsuite.ui.core.jobs_page import JobsPage
from fbmarketsuite.ui.core.listing_page import ListingPage
from fbmarketsuite.ui.core.settings_page import SettingsPage
from fbmarketsuite.ui.core.how_to_use_page import HowToUsePage
from fbmarketsuite.ui.core.engagement_page import EngagementPage
from fbmarketsuite.ui.core.scrape_data_page import ScrapeDataPage
from fbmarketsuite.ui.core.auto_reply_page import AutoReplyPage
from fbmarketsuite.ui.core.seller_tools_page import SellerToolsPage
from fbmarketsuite.ui.core.support_center_dialog import SupportCenterDialog, SupportChatDialog
from fbmarketsuite.ui.components.animations import animate_entry, animate_width
from fbmarketsuite.ui.components.icons import tabler_icon
from fbmarketsuite.ui.components.side_support import SideSupportDrawer


class ResponsiveSidebar(QFrame):
    """Sidebar with a preferred width that can still shrink to zero."""

    def __init__(self, preferred_width: int = 208, parent=None):
        super().__init__(parent)
        self.preferred_width = preferred_width

    def sizeHint(self):
        hint = super().sizeHint()
        return QSize(self.preferred_width, hint.height())

    def minimumSizeHint(self):
        return QSize(0, 0)

    def set_preferred_width(self, width: int):
        self.preferred_width = width
        self.updateGeometry()


class MainShell(QWidget):
    sign_out_requested = Signal()

    PAGE_KEYS = (
        "dashboard", "accounts", "item", "vehicle", "property",
        "engagement", "scrape", "auto_reply", "tools", "jobs", "settings", "guide",
    )
    PAGE_LABELS = (
        "Home",
        "Accounts",
        "Item Listings",
        "Vehicle Listings",
        "Property Listings",
        "Like & Comment",
        "Scrape Data",
        "AI Auto Reply",
        "Ultra AI Tools",
        "Job History",
        "Settings",
        "How to Use",
    )
    PAGE_ICONS = (
        "layout-dashboard", "users", "building-store", "car", "home",
        "heart", "database-search", "messages", "sparkles", "history", "settings", "help-circle",
    )

    def __init__(self, parent=None):
        super().__init__(parent)
        # Below this size complex workspace controls become unusable. Windows
        # still allows normal resizing/maximizing above this sensible floor.
        self.setMinimumSize(1040, 680)
        self.setObjectName("MainShell")
        self.user_profile = UserProfile("0", "email@example.com", "Customer")
        self.pages: dict[str, QWidget] = {}
        self._sidebar_animation = None
        self._page_animation = None
        self._sidebar_expanded = True
        self._sidebar_auto_hidden = False
        self._compact = True
        self._support_center = None
        self._support_chat = None
        self._setup_ui()

    def _setup_ui(self):
        shell = QHBoxLayout(self)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)
        shell.setSizeConstraint(QLayout.SetNoConstraint)

        self.sidebar = ResponsiveSidebar(260)
        self.sidebar.setObjectName("Sidebar")
        self.sidebar.setMinimumWidth(0)
        self.sidebar.setMaximumWidth(260)
        self.sidebar.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        side = QVBoxLayout(self.sidebar)
        side.setContentsMargins(14, 16, 14, 14)
        side.setSpacing(10)

        # Keep the full brand readable without consuming the vertical space
        # needed by all ten navigation destinations.
        brand_row = QHBoxLayout()
        brand_row.setSpacing(7)
        logo = QLabel()
        logo.setObjectName("BrandLogo")
        logo_path = application_brand_image_path()
        if logo_path.exists():
            logo.setPixmap(
                QPixmap(str(logo_path)).scaled(46, 46, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )
        logo.setFixedSize(48, 48)
        logo.setAlignment(Qt.AlignCenter)
        brand = QLabel(f"OMNISELLER\nBY LASHARY\nv{APP_VERSION}")
        brand.setObjectName("SidebarBrand")
        brand.setAlignment(Qt.AlignCenter)
        brand.setWordWrap(False)
        brand.setMinimumWidth(0)
        brand.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        brand_row.addWidget(logo, alignment=Qt.AlignVCenter)
        brand_row.addWidget(brand, 1)
        self.brand_logo = logo
        self.brand_label = brand
        side.addLayout(brand_row)

        self.navigation = QListWidget()
        self.navigation.setObjectName("NavigationList")
        self.navigation.setSpacing(4)
        self.navigation.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.navigation.setIconSize(QSize(19, 19))
        for key, label, icon_name in zip(self.PAGE_KEYS, self.PAGE_LABELS, self.PAGE_ICONS):
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, key)
            item.setIcon(tabler_icon(icon_name))
            item.setSizeHint(item.sizeHint().expandedTo(QSize(178, 40)))
            self.navigation.addItem(item)
        self.navigation.currentRowChanged.connect(self._change_page)
        side.addWidget(self.navigation, 1)

        support = QPushButton("Contact & Support")
        support.setObjectName("WhatsAppButton")
        support.clicked.connect(self._open_support_center)
        side.addWidget(support)
        sign_out = QPushButton("Sign Out")
        sign_out.setObjectName("SecondaryButton")
        sign_out.clicked.connect(self.sign_out_requested.emit)
        side.addWidget(sign_out)
        shell.addWidget(self.sidebar)

        workspace = QWidget()
        workspace_layout = QVBoxLayout(workspace)
        workspace_layout.setContentsMargins(0, 0, 0, 0)
        workspace_layout.setSpacing(0)
        topbar = QFrame()
        topbar.setObjectName("WorkspaceTopBar")
        top = QHBoxLayout(topbar)
        top.setContentsMargins(14, 8, 18, 8)
        top.setSpacing(10)
        self.menu_button = QPushButton()
        self.menu_button.setIcon(tabler_icon("menu-2", "#60A5FA", 21))
        self.menu_button.setIconSize(QSize(21, 21))
        self.menu_button.setObjectName("IconButton")
        self.menu_button.setToolTip("Show or hide navigation")
        self.menu_button.setFixedSize(38, 36)
        self.menu_button.clicked.connect(self._toggle_sidebar)
        app_title = QLabel(APP_NAME)
        app_title.setObjectName("StrongLabel")
        app_title.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        app_title.setMinimumWidth(160)

        self.activation_timer_label = QLabel("Remaining Activation Time: --")
        self.activation_timer_label.setObjectName("ActivationTimerBadge")
        self.activation_timer_label.setStyleSheet(
            "QLabel { background-color: #0F172A; color: #38BDF8; font-weight: 700; "
            "font-size: 12px; padding: 5px 12px; border-radius: 6px; border: 1px solid #0284C7; }"
        )

        self.account_summary = QLabel("")
        self.account_summary.setObjectName("MutedLabel")
        self.account_summary.setMinimumWidth(110)
        self.account_summary.setMaximumWidth(300)
        top.addWidget(self.menu_button)
        top.addWidget(app_title)
        top.addWidget(self.activation_timer_label)
        top.addStretch()
        top.addWidget(self.account_summary)

        self._countdown_timer = QTimer(self)
        self._countdown_timer.setInterval(1000)
        self._countdown_timer.timeout.connect(self._update_countdown_display)
        self._countdown_timer.start()
        self.social_buttons = []
        for label, url, icon_name, color in (
            ("Facebook", FACEBOOK_URL, "brand-facebook", "#1877F2"),
            ("Instagram", INSTAGRAM_URL, "brand-instagram", "#E1306C"),
            ("TikTok", TIKTOK_URL, "brand-tiktok", "#22D3EE"),
            ("YouTube", YOUTUBE_URL, "brand-youtube", "#FF1744"),
        ):
            button = QPushButton()
            button.setObjectName("SocialIconButton")
            button.setIcon(tabler_icon(icon_name, color, 20))
            button.setIconSize(QSize(20, 20))
            button.setFixedSize(38, 36)
            button.setToolTip(f"Open Lashary on {label}")
            button.setAccessibleName(f"Open Lashary on {label}")
            button.clicked.connect(lambda _checked=False, target=url: QDesktopServices.openUrl(QUrl(target)))
            top.addWidget(button)
            self.social_buttons.append(button)
        workspace_layout.addWidget(topbar)

        self.stack = QStackedWidget()
        self.pages = {
            "dashboard": DashboardPage(),
            "accounts": AccountManagerPage(),
            "item": AutomationWorkspacePage(),
            "vehicle": ListingPage("vehicle"),
            "property": ListingPage("property"),
            "engagement": EngagementPage(),
            "scrape": ScrapeDataPage(),
            "auto_reply": AutoReplyPage(),
            "tools": SellerToolsPage(),
            "jobs": JobsPage(),
            "settings": SettingsPage(),
            "guide": HowToUsePage(),
        }
        for key in self.PAGE_KEYS:
            self.stack.addWidget(self.pages[key])
        workspace_layout.addWidget(self.stack, 1)
        shell.addWidget(workspace, 1)

        # Keep one owned support drawer for both the sidebar button and the
        # slide-out support actions. The missing instance previously caused the
        # user-facing "Screen error" popup when Contact & Support was opened.
        self.side_support = SideSupportDrawer(self.user_profile, self)
        self.side_support.chat_requested.connect(self._open_support_chat)
        self.side_support.center_requested.connect(self._open_support_center)
        self.side_support._reposition()

        self.pages["dashboard"].navigate_requested.connect(self.show_page)
        self.pages["accounts"].accounts_changed.connect(self._refresh_workspace)
        for key in ("item", "vehicle", "property", "engagement", "scrape", "auto_reply", "tools"):
            if hasattr(self.pages[key], "workspace_changed"):
                self.pages[key].workspace_changed.connect(self._refresh_workspace)
        self.navigation.setCurrentRow(0)

    def resizeEvent(self, event):
        """Adapts secondary chrome without squeezing the working controls."""
        width = event.size().width()
        compact = width < 1180
        self._compact = compact
        self.account_summary.setVisible(width >= 1320)
        self._update_account_summary_text()
        for button in self.social_buttons:
            button.setVisible(width >= 900)
        if width < 1080 and self._sidebar_expanded:
            self._sidebar_auto_hidden = True
            self.sidebar.setMinimumWidth(0)
            self.sidebar.setMaximumWidth(0)
            self.sidebar.setVisible(False)
        elif self._sidebar_auto_hidden and self._sidebar_expanded:
            self._sidebar_auto_hidden = False
            self.sidebar.setVisible(True)
        if self._sidebar_expanded and not self._sidebar_auto_hidden and not (
            self._sidebar_animation and self._sidebar_animation.state()
        ):
            target_width = 232 if compact else 260
            self.sidebar.setVisible(True)
            self.sidebar.set_preferred_width(target_width)
            self.sidebar.setMinimumWidth(target_width)
            self.sidebar.setMaximumWidth(target_width)
        if hasattr(self, "side_support"):
            self.side_support._reposition()
        super().resizeEvent(event)

    def _toggle_sidebar(self):
        """Slides the navigation in or out instead of abruptly hiding it."""
        if self._sidebar_animation and self._sidebar_animation.state():
            self._sidebar_animation.stop()
        if self._sidebar_auto_hidden:
            self._sidebar_auto_hidden = False
            self._sidebar_expanded = True
            self.sidebar.setVisible(True)
            self.sidebar.set_preferred_width(232)
            self.sidebar.setMinimumWidth(232)
            self.sidebar.setMaximumWidth(232)
            return
        self._sidebar_expanded = not self._sidebar_expanded
        target = (232 if self._compact else 260) if self._sidebar_expanded else 0
        if target:
            self.sidebar.set_preferred_width(target)
        start = self.sidebar.width() if self.sidebar.isVisible() else 0
        if self._sidebar_expanded:
            self.sidebar.setVisible(True)
            self.sidebar.setMinimumWidth(0)
            self.sidebar.setMaximumWidth(0)
        else:
            self.sidebar.setMinimumWidth(0)
        self._sidebar_animation = animate_width(self.sidebar, start, target)
        if not self._sidebar_expanded:
            self._sidebar_animation.finished.connect(lambda: self.sidebar.setVisible(False))
        else:
            self._sidebar_animation.finished.connect(lambda: self._finish_sidebar_open(target))

    def _finish_sidebar_open(self, target: int):
        self.sidebar.setMinimumWidth(target)
        self.sidebar.setMaximumWidth(target)

    def _change_page(self, row: int):
        if row < 0:
            return
        self.stack.setCurrentIndex(row)
        key = self.PAGE_KEYS[row]
        page = self.pages[key]
        if hasattr(page, "refresh"):
            page.refresh()
        page.setUpdatesEnabled(True)
        page.update()
        self.stack.update()
        QTimer.singleShot(0, page.update)
        QTimer.singleShot(0, lambda target=page: self._animate_page(target))

    def _animate_page(self, page: QWidget):
        if self._page_animation and self._page_animation.state():
            self._page_animation.stop()
        self._page_animation = animate_entry(page)

    def show_page(self, key: str):
        if key in self.PAGE_KEYS:
            self.navigation.setCurrentRow(self.PAGE_KEYS.index(key))

    def _open_support_center(self):
        self.side_support.set_dialog_active(True)
        try:
            dialog = SupportCenterDialog(self.user_profile, self)
            dialog.chat_requested.connect(self._open_support_chat)
            dialog.finished.connect(lambda: self.side_support.set_dialog_active(False))
            self._support_center = dialog
            dialog.exec()
        finally:
            self.side_support.set_dialog_active(False)

    def _open_support_chat(self):
        if self._support_chat and self._support_chat.isVisible():
            self._support_chat.raise_()
            self._support_chat.activateWindow()
            return
        self.side_support.set_dialog_active(True)
        self._support_chat = SupportChatDialog(self.user_profile, self)
        self._support_chat.finished.connect(lambda: self.side_support.set_dialog_active(False))
        self._support_chat.show()
        self._support_chat.raise_()
        self._support_chat.activateWindow()

    def _refresh_workspace(self, *, animate_dashboard: bool = True):
        self.pages["dashboard"].refresh(animate=animate_dashboard)
        self.pages["jobs"].refresh()
        for key in ("item", "vehicle", "property", "engagement", "scrape", "auto_reply", "tools"):
            if hasattr(self.pages.get(key), "refresh"):
                self.pages[key].refresh()

    def _update_countdown_display(self):
        if not hasattr(self, "user_profile") or not self.user_profile:
            self.activation_timer_label.setText("Remaining Activation Time: --")
            return

        expires_at_str = getattr(self.user_profile, "expires_at", None)
        if not expires_at_str and self.user_profile.plan and self.user_profile.plan.expires_at:
            expires_at_str = self.user_profile.plan.expires_at

        if not expires_at_str:
            if self.user_profile.status.value == "active":
                self.activation_timer_label.setText("Remaining Activation Time: Active (30 Days)")
            else:
                self.activation_timer_label.setText(f"Remaining Activation Time: {self.user_profile.status.value.title()}")
            return

        try:
            clean_str = expires_at_str.replace("Z", "+00:00")
            if "T" in clean_str:
                exp_dt = datetime.fromisoformat(clean_str)
            else:
                exp_dt = datetime.fromisoformat(clean_str + "T00:00:00+00:00")

            now = datetime.now(timezone.utc)
            diff = (exp_dt - now).total_seconds()

            if diff <= 0:
                self.activation_timer_label.setText("Remaining Activation Time: Expired")
                self.activation_timer_label.setStyleSheet(
                    "QLabel { background-color: #451A03; color: #F59E0B; font-weight: 700; "
                    "font-size: 12px; padding: 5px 12px; border-radius: 6px; border: 1px solid #78350F; }"
                )
                return

            days = int(diff // 86400)
            hours = int((diff % 86400) // 3600)
            minutes = int((diff % 3600) // 60)
            seconds = int(diff % 60)

            time_parts = []
            if days > 0:
                time_parts.append(f"{days}d")
            time_parts.append(f"{hours:02d}h")
            time_parts.append(f"{minutes:02d}m")
            time_parts.append(f"{seconds:02d}s")

            time_str = " ".join(time_parts)
            self.activation_timer_label.setText(f"Remaining Activation Time: {time_str}")
            self.activation_timer_label.setStyleSheet(
                "QLabel { background-color: #0F172A; color: #38BDF8; font-weight: 700; "
                "font-size: 12px; padding: 5px 12px; border-radius: 6px; border: 1px solid #0284C7; }"
            )
        except Exception:
            self.activation_timer_label.setText("Remaining Activation Time: Active")

    def set_user_profile(self, profile: UserProfile):
        self.user_profile = profile
        if self._support_chat:
            self._support_chat.profile = profile
        plan = profile.plan.plan_name if profile.plan else "Not configured"
        self._account_summary_full = f"{profile.email}  •  {plan}"
        self.account_summary.setToolTip(self._account_summary_full)
        self._update_account_summary_text()
        self._update_countdown_display()
        self.pages["dashboard"].set_user_profile(profile, refresh=False)
        # Populate all pages once without launching hidden counter animations.
        self._refresh_workspace(animate_dashboard=False)

    def _update_account_summary_text(self):
        full = getattr(self, "_account_summary_full", "")
        if not full:
            self.account_summary.clear()
            return
        available = max(90, min(300, self.account_summary.maximumWidth()))
        self.account_summary.setText(
            QFontMetrics(self.account_summary.font()).elidedText(full, Qt.ElideMiddle, available)
        )


# Compatibility alias for older integration tests.
MainShellPlaceholder = MainShell
