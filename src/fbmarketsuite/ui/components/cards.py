"""
Fluent Card Widgets & Pricing Display Components for Lashary FBMarketSuite
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QWidget
)
from fbmarketsuite.licensing.plan_models import PlanTier


class CardFrame(QFrame):
    """Container frame with Windows 11 Fluent rounded border styling."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("CardFrame")


class PricingCardWidget(CardFrame):
    """Displays commercial plan options, prices, annual discounts, and seat limits."""
    selected = Signal(str)

    def __init__(self, plan: PlanTier, is_annual: bool = False, parent=None):
        super().__init__(parent)
        self.plan = plan
        self.is_annual = is_annual
        self.setProperty("selected", False)
        self.setMinimumWidth(235)
        self.setMinimumHeight(285)
        self.setCursor(Qt.PointingHandCursor)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(10)

        # Plan Name
        title_label = QLabel(self.plan.name)
        title_label.setObjectName("CardTitleLabel")
        title_label.setWordWrap(True)
        layout.addWidget(title_label)

        # Seats Count
        seats_text = f"Custom Seats ({self.plan.seats}+)" if self.plan.is_custom else f"{self.plan.seats} Seat{'s' if self.plan.seats > 1 else ''}"
        seats_label = QLabel(seats_text)
        seats_label.setObjectName("CardMetaLabel")
        layout.addWidget(seats_label)

        # Pricing Display
        if self.plan.is_custom:
            price_text = "Custom Quote"
            sub_text = "Contact us for enterprise volume pricing"
        else:
            if self.is_annual:
                price_text = f"PKR {self.plan.annual_price_pkr:,} / yr"
                sub_text = f"Saves PKR {self.plan.annual_savings_pkr:,} / year (20% Off)"
            else:
                price_text = f"PKR {self.plan.monthly_price_pkr:,} / mo"
                sub_text = "Billed monthly"

        price_label = QLabel(price_text)
        price_label.setObjectName("PriceLabel")
        layout.addWidget(price_label)

        sub_label = QLabel(sub_text)
        sub_label.setObjectName("SuccessLabel")
        sub_label.setWordWrap(True)
        layout.addWidget(sub_label)

        # Description
        desc_label = QLabel(self.plan.description)
        desc_label.setObjectName("CardDescriptionLabel")
        desc_label.setWordWrap(True)
        layout.addWidget(desc_label)

        layout.addStretch()

        # Select Button
        self.select_btn = QPushButton("Select Plan")
        self.select_btn.setObjectName("SecondaryButton")
        self.select_btn.setCursor(Qt.PointingHandCursor)
        self.select_btn.clicked.connect(lambda: self.selected.emit(self.plan.id))
        layout.addWidget(self.select_btn)

    def set_selected(self, selected: bool) -> None:
        """Updates the visual selection state without rebuilding the card."""
        self.setProperty("selected", selected)
        self.select_btn.setObjectName("PrimaryButton" if selected else "SecondaryButton")
        self.select_btn.setText("Selected ✓" if selected else "Select Plan")

        # Dynamic Qt properties/object names need an explicit style refresh.
        self.style().unpolish(self)
        self.style().polish(self)
        self.select_btn.style().unpolish(self.select_btn)
        self.select_btn.style().polish(self.select_btn)
        self.update()
        self.select_btn.update()

    def mousePressEvent(self, event) -> None:
        """Allow customers to select a plan by clicking anywhere on its card."""
        if event.button() == Qt.LeftButton:
            self.selected.emit(self.plan.id)
        super().mousePressEvent(event)
