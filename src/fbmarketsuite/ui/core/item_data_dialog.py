"""Enhanced item-data editor inspired by the legacy Standard and Product Folder modes."""

import json
from copy import deepcopy
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSplitter,
    QSpinBox,
    QStackedWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from fbmarketsuite.automation.allocator import (
    allocate_locations,
    parse_location_entries,
)
from fbmarketsuite.storage.automation_workspace_storage import (
    AutomationWorkspaceStorage,
    DEFAULT_ITEM_GROUP,
)
from fbmarketsuite.ui.components.image_preview_gallery import ImagePreviewGallery
from fbmarketsuite.ui.components.input_dialog import CustomInputDialog



class ItemDataDialog(QDialog):
    CATEGORIES = [
        "Tools", "Furniture", "Household", "Garden", "Appliances", "Video Games",
        "Books, Movies & Music", "Bags & Luggage", "Women's clothing & shoes",
        "Men's clothing & shoes", "Jewelry & Accessories", "Health & beauty",
        "Pet Supplies", "Baby & kids", "Toys & Games", "Electronics & computers",
        "Mobile phones", "Bicycles", "Arts & Crafts", "Sports & Outdoors",
        "Auto parts", "Musical Instruments", "Antiques & Collectibles",
        "Garage Sale", "Miscellaneous",
    ]
    CATEGORY_MIGRATIONS = {
        "General": "Miscellaneous",
        "Electronics": "Electronics & computers",
        "Home & Garden": "Garden",
        "Clothing": "Miscellaneous",
        "Vehicles & Parts": "Auto parts",
        "Other": "Miscellaneous",
    }
    CONDITIONS = ["New", "Used - Like New", "Used - Good", "Used - Fair"]

    def __init__(self, selected_group: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Item Listing Data Workspace")
        self.setMinimumSize(780, 620)
        self.resize(1040, 760)
        self._loading = False
        self._loading_product = False
        self.current_product_index = -1
        self.current_group_name = ""
        self.standard_images: list[str] = []
        self.product_images: list[str] = []
        self.group_data = deepcopy(DEFAULT_ITEM_GROUP)
        self._setup_ui()
        self._populate_groups(selected_group)

    def _setup_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 18, 20, 18)
        outer.setSpacing(12)

        header = QGridLayout()
        header.setHorizontalSpacing(10)
        header.setVerticalSpacing(8)
        self.mode = QComboBox()
        self.mode.addItem("Standard Mode (Bulk)", "standard")
        self.mode.addItem("Product Folders (Multi-Image)", "products")
        self.mode.currentIndexChanged.connect(self._mode_changed)
        self.group = QComboBox()
        self.group.currentTextChanged.connect(self._group_changed)
        add_group = QPushButton("+ New data group")
        add_group.setObjectName("SecondaryButton")
        add_group.clicked.connect(self._create_group)
        delete_group = QPushButton("Delete group")
        delete_group.setObjectName("DangerButton")
        delete_group.clicked.connect(self._delete_group)
        header.addWidget(QLabel("Data entry mode"), 0, 0)
        header.addWidget(self.mode, 0, 1)
        header.addWidget(QLabel("Data group"), 0, 2)
        header.addWidget(self.group, 0, 3)
        header.addWidget(add_group, 1, 2)
        header.addWidget(delete_group, 1, 3)
        header.setColumnStretch(1, 1)
        header.setColumnStretch(3, 1)
        outer.addLayout(header)

        self.mode_stack = QStackedWidget()
        self.mode_stack.addWidget(self._build_standard_page())
        self.mode_stack.addWidget(self._build_products_page())
        outer.addWidget(self.mode_stack, 1)

        footer = QGridLayout()
        footer.setHorizontalSpacing(10)
        footer.setVerticalSpacing(8)
        reset = QPushButton("Reset tracking")
        reset.setObjectName("SecondaryButton")
        reset.clicked.connect(self._reset_tracking)
        export_button = QPushButton("Export")
        export_button.setObjectName("SecondaryButton")
        export_button.clicked.connect(self._export_group)
        import_button = QPushButton("Import")
        import_button.setObjectName("SecondaryButton")
        import_button.clicked.connect(self._import_group)
        self.message = QLabel("")
        self.message.setObjectName("MutedLabel")
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        save_btn = buttons.button(QDialogButtonBox.Save)
        cancel_btn = buttons.button(QDialogButtonBox.Cancel)
        if save_btn:
            save_btn.setObjectName("PrimaryButton")
            save_btn.setMinimumHeight(36)
        if cancel_btn:
            cancel_btn.setObjectName("SecondaryButton")
            cancel_btn.setMinimumHeight(36)
        buttons.accepted.connect(self._save_and_accept)
        buttons.rejected.connect(self.reject)
        footer.addWidget(self.message, 0, 0, 1, 5)
        footer.addWidget(reset, 1, 0)
        footer.addWidget(export_button, 1, 1)
        footer.addWidget(import_button, 1, 2)
        footer.setColumnStretch(3, 1)
        footer.addWidget(buttons, 1, 4)
        outer.addLayout(footer)

    def _scroll(self, content: QWidget) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setWidget(content)
        return scroll

    def _build_standard_page(self) -> QWidget:
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(16)

        form_grid = QGridLayout()
        form_grid.setHorizontalSpacing(24)
        form_grid.setVerticalSpacing(16)
        left = QFormLayout()
        right = QFormLayout()
        left.setVerticalSpacing(14)
        left.setHorizontalSpacing(16)
        right.setVerticalSpacing(14)
        right.setHorizontalSpacing(16)

        self.tabs = QSpinBox()
        self.tabs.setRange(1, 100)
        self.tabs.setMinimumHeight(34)
        self.min_price = QLineEdit()
        self.min_price.setMinimumHeight(34)
        self.max_price = QLineEdit()
        self.max_price.setMinimumHeight(34)
        self.category = QComboBox()
        self.category.addItems(self.CATEGORIES)
        self.category.setMinimumHeight(34)
        self.condition = QComboBox()
        self.condition.addItems(self.CONDITIONS)
        self.condition.setMinimumHeight(34)
        self.title_mode = QComboBox()
        self.title_mode.addItems(["Sequential", "Random"])
        self.title_mode.setMinimumHeight(34)
        self.tracking = QComboBox()
        self.tracking.addItems(["Disabled", "Enabled"])
        self.tracking.setMinimumHeight(34)

        self.tabs.setToolTip("How many listing forms to prepare. Titles repeat in sequence when this number is larger than the title count.")
        left.addRow("Listings / tabs to prepare", self.tabs)
        left.addRow("Minimum price", self.min_price)
        left.addRow("Category", self.category)
        left.addRow("Title mode", self.title_mode)
        right.addRow("Maximum price", self.max_price)
        right.addRow("Condition", self.condition)
        right.addRow("Tracking", self.tracking)
        form_grid.addLayout(left, 0, 0)
        form_grid.addLayout(right, 0, 1)
        layout.addLayout(form_grid)

        self.titles = QTextEdit()
        self.titles.setPlaceholderText("One title per line")
        self.titles.setMinimumHeight(110)
        self.title_count = QLabel("Titles: 0")
        self.title_count.setObjectName("CardMetaLabel")
        self.titles.textChanged.connect(lambda: self.title_count.setText(f"Titles: {self._line_count(self.titles)}"))
        layout.addWidget(self.title_count)
        layout.addWidget(self.titles)

        lower = QVBoxLayout()
        lower.setSpacing(8)
        self.description = QTextEdit()
        self.description.setPlaceholderText("Description template")
        self.description.setMinimumHeight(90)
        self.locations = QTextEdit()
        self.locations.setPlaceholderText(
            "Preferred city or state, one per line\nExample: Alaska\nThe runner selects Facebook's first matching city"
        )
        self.locations.setMinimumHeight(90)
        self.tags = QTextEdit()
        self.tags.setPlaceholderText("Comma-separated tags")
        self.tags.setMinimumHeight(90)
        # Keep every long-text field on its own full-width row. This is a little
        # taller, but it remains correct at 125-200% DPI and narrow widths.
        lower.addWidget(QLabel("Description"))
        lower.addWidget(self.description)
        location_label = QLabel("Preferred locations / states")
        location_label.setToolTip(
            "Locations rotate across listings. A state such as Alaska automatically selects Facebook's first suggested city."
        )
        lower.addWidget(location_label)
        lower.addWidget(self.locations)
        lower.addWidget(QLabel("Tags"))
        lower.addWidget(self.tags)
        layout.addLayout(lower)

        self.standard_options = self._options_row(layout)
        
        layout.addWidget(QLabel("Listing photos (Visual preview)"))
        self.standard_gallery = ImagePreviewGallery(max_images=10)
        self.standard_gallery.images_changed.connect(lambda paths: setattr(self, "standard_images", paths))
        layout.addWidget(self.standard_gallery)

        return self._scroll(content)

    def _options_row(self, layout: QVBoxLayout) -> dict[str, QCheckBox]:
        row = QGridLayout()
        row.setHorizontalSpacing(12)
        row.setVerticalSpacing(8)
        result = {}
        for index, (key, label) in enumerate((
            ("hide_from_friends", "Hide from friends"),
            ("door_dropoff", "Door drop-off"),
            ("door_pickup", "Door pickup"),
            ("public_meetup", "Public meetup"),
            ("change_browsing_location", "Change browsing location"),
        )):
            checkbox = QCheckBox(label)
            result[key] = checkbox
            row.addWidget(checkbox, index // 3, index % 3)
        for column in range(3):
            row.setColumnStretch(column, 1)
        layout.addLayout(row)
        return result

    def _build_products_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        # Batch Locations Section for Products Mode
        batch_loc_box = QWidget()
        batch_loc_layout = QVBoxLayout(batch_loc_box)
        batch_loc_layout.setContentsMargins(0, 0, 0, 4)
        batch_loc_layout.setSpacing(6)

        loc_header = QHBoxLayout()
        loc_title = QLabel("📍 Batch Target Locations (Shared across all products)")
        loc_title.setStyleSheet("font-weight: bold; font-size: 13px;")
        self.p_batch_locations_count = QLabel("0 locations entered · 0 products")
        self.p_batch_locations_count.setObjectName("CardMetaLabel")

        self.auto_arrange_btn = QPushButton("✨ Auto-Arrange by Location")
        self.auto_arrange_btn.setObjectName("PrimaryButton")
        self.auto_arrange_btn.setMinimumHeight(30)
        self.auto_arrange_btn.setToolTip("Distribute locations sequentially across all products with zero overlap so they never lap.")
        self.auto_arrange_btn.clicked.connect(self._auto_arrange_locations)

        clear_locs_btn = QPushButton("Clear")
        clear_locs_btn.setObjectName("SecondaryButton")
        clear_locs_btn.setMinimumHeight(30)
        clear_locs_btn.clicked.connect(self._clear_batch_locations)

        loc_header.addWidget(loc_title)
        loc_header.addWidget(self.p_batch_locations_count)
        loc_header.addStretch()
        loc_header.addWidget(self.auto_arrange_btn)
        loc_header.addWidget(clear_locs_btn)
        batch_loc_layout.addLayout(loc_header)

        self.p_batch_locations = QTextEdit()
        self.p_batch_locations.setPlaceholderText(
            "Enter locations separated by commas (,) or newlines (e.g. Garden Grove, California, Lancaster, California)\n"
            "Click '✨ Auto-Arrange by Location' to assign one non-repeating location to each product."
        )
        self.p_batch_locations.setMinimumHeight(60)
        self.p_batch_locations.setMaximumHeight(85)
        self.p_batch_locations.textChanged.connect(self._on_batch_locations_changed)
        batch_loc_layout.addWidget(self.p_batch_locations)

        layout.addWidget(batch_loc_box)

        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)
        self.product_splitter = splitter
        left = QVBoxLayout()
        left_panel = QWidget()
        left_panel.setMinimumWidth(165)
        left_panel.setMaximumWidth(320)
        self.product_list_panel = left_panel
        left_panel.setLayout(left)
        self.product_list = QListWidget()
        self.product_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.product_list.setTextElideMode(Qt.ElideRight)
        self.product_list.currentRowChanged.connect(self._product_selected)
        self.product_count = QLabel("Total products: 0")
        self.product_count.setObjectName("CardMetaLabel")
        left.addWidget(QLabel("Products"))
        left.addWidget(self.product_list, 1)
        left.addWidget(self.product_count)
        splitter.addWidget(left_panel)

        editor_content = QWidget()
        editor = QVBoxLayout(editor_content)
        editor.setContentsMargins(14, 4, 10, 4)
        editor.setSpacing(12)

        self.product_banner = QLabel("Editing Product #1: Enter item details below.")
        self.product_banner.setObjectName("SubHeaderLabel")
        self.product_banner.setWordWrap(True)
        editor.addWidget(self.product_banner)

        form = QGridLayout()
        form.setHorizontalSpacing(18)
        form.setVerticalSpacing(12)
        self.p_title = QLineEdit()
        self.p_title.setMinimumHeight(34)
        self.p_price = QLineEdit()
        self.p_price.setMinimumHeight(34)
        self.p_category = QComboBox()
        self.p_category.addItems(self.CATEGORIES)
        self.p_category.setMinimumHeight(34)
        self.p_condition = QComboBox()
        self.p_condition.addItems(self.CONDITIONS)
        self.p_condition.setMinimumHeight(34)
        self.p_description = QTextEdit()
        self.p_description.setMinimumHeight(70)
        self.p_tags = QLineEdit()
        self.p_tags.setMinimumHeight(34)

        # Connect live sync listeners so typing updates current product automatically
        self.p_title.textChanged.connect(self._on_title_edited)
        self.p_price.textChanged.connect(lambda: self._save_current_product())
        self.p_description.textChanged.connect(lambda: self._save_current_product())
        self.p_tags.textChanged.connect(lambda: self._save_current_product())
        self.p_category.currentTextChanged.connect(lambda: self._save_current_product())
        self.p_condition.currentTextChanged.connect(lambda: self._save_current_product())

        form.addWidget(QLabel("Title"), 0, 0)
        form.addWidget(self.p_title, 0, 1, 1, 3)
        form.addWidget(QLabel("Price"), 1, 0)
        form.addWidget(self.p_price, 1, 1)
        form.addWidget(QLabel("Category"), 1, 2)
        form.addWidget(self.p_category, 1, 3)
        form.addWidget(QLabel("Condition"), 2, 0)
        form.addWidget(self.p_condition, 2, 1)
        form.addWidget(QLabel("Tags"), 2, 2)
        form.addWidget(self.p_tags, 2, 3)
        form.addWidget(QLabel("Description"), 3, 0)
        form.addWidget(self.p_description, 3, 1, 1, 3)
        form.addWidget(QLabel("Assigned Location"), 4, 0)
        self.p_assigned_location = QLabel("None (Click 'Auto-Arrange by Location' above)")
        self.p_assigned_location.setStyleSheet("color: #0084FF; font-weight: bold; font-size: 13px;")
        form.addWidget(self.p_assigned_location, 4, 1, 1, 3)
        form.setColumnStretch(1, 1)
        form.setColumnStretch(3, 1)
        editor.addLayout(form)
        self.product_options = self._options_row(editor)
        
        editor.addWidget(QLabel("Product photos (Visual preview)"))
        self.product_gallery = ImagePreviewGallery(max_images=10)
        self.product_gallery.images_changed.connect(self._on_product_images_changed)
        editor.addWidget(self.product_gallery)
        # The product editor can be taller than a small/high-DPI window. A
        # scroll viewport prevents description, location, and photos from ever
        # drawing over one another.
        splitter.addWidget(self._scroll(editor_content))
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 4)
        splitter.setSizes([220, 720])
        layout.addWidget(splitter, 1)

        action_column = QHBoxLayout()
        for label, callback, object_name in (
            ("Add product", self._add_product, "PrimaryButton"),
            ("Duplicate", self._duplicate_product, "SecondaryButton"),
            ("Delete", self._delete_product, "DangerButton"),
            ("Delete all", self._delete_all_products, "DangerButton"),
        ):
            button = QPushButton(label)
            button.setObjectName(object_name)
            button.clicked.connect(callback)
            action_column.addWidget(button)
        action_column.addStretch()
        layout.addLayout(action_column)
        return page

    def resizeEvent(self, event):
        """Reflow product editing instead of squeezing controls into overlap."""
        if hasattr(self, "product_splitter"):
            compact = event.size().width() < 900
            wanted = Qt.Vertical if compact else Qt.Horizontal
            if self.product_splitter.orientation() != wanted:
                self.product_splitter.setOrientation(wanted)
                if compact:
                    self.product_list_panel.setMinimumWidth(0)
                    self.product_list_panel.setMaximumWidth(16777215)
                    self.product_list_panel.setMaximumHeight(220)
                    self.product_splitter.setSizes([180, 460])
                else:
                    self.product_list_panel.setMinimumWidth(165)
                    self.product_list_panel.setMaximumWidth(320)
                    self.product_list_panel.setMaximumHeight(16777215)
                    self.product_splitter.setSizes([220, 720])
        super().resizeEvent(event)

    @staticmethod
    def _line_count(widget: QTextEdit) -> int:
        return len([line for line in widget.toPlainText().splitlines() if line.strip()])

    @staticmethod
    def _lines(widget: QTextEdit) -> list[str]:
        return [line.strip() for line in widget.toPlainText().splitlines() if line.strip()]

    def _populate_groups(self, selected: str = ""):
        self._loading = True
        self.group.clear()
        self.group.addItems(AutomationWorkspaceStorage.list_groups())
        index = self.group.findText(selected)
        self.group.setCurrentIndex(index if index >= 0 else 0)
        self._loading = False
        self._load_group(self.group.currentText())

    def _group_changed(self, name: str):
        if not self._loading and name:
            if self.current_group_name and self.current_group_name != name:
                self._prepare_group_data()
                AutomationWorkspaceStorage.save_group(self.current_group_name, self.group_data)
            self._load_group(name)

    def _load_group(self, name: str):
        self._loading = True
        self.current_group_name = name
        self.group_data = AutomationWorkspaceStorage.get_group(name)
        mode = self.group_data.get("mode", "standard")
        self.mode.setCurrentIndex(0 if mode == "standard" else 1)
        standard = self.group_data.get("standard", {})
        self.tabs.setValue(int(standard.get("tabs", 1)))
        self.min_price.setText(str(standard.get("min_price", "")))
        self.max_price.setText(str(standard.get("max_price", "")))
        self.category.setCurrentText(self._category(standard.get("category", "Miscellaneous")))
        self.condition.setCurrentText(standard.get("condition", "New"))
        tracking_val = standard.get("tracking", "Disabled")
        if isinstance(tracking_val, bool):
            tracking_str = "Enabled" if tracking_val else "Disabled"
        else:
            tracking_str = str(tracking_val or "Disabled")
        self.tracking.setCurrentText(tracking_str)
        self.titles.setPlainText("\n".join(standard.get("titles", [])))
        self.description.setPlainText(standard.get("description", ""))
        self.locations.setPlainText("\n".join(standard.get("locations", [])))
        self.tags.setPlainText(", ".join(standard.get("tags", [])))
        for key, checkbox in self.standard_options.items():
            checkbox.setChecked(bool(standard.get(key, False)))
        self.standard_images = list(standard.get("images", []))
        self.standard_gallery.set_images(self.standard_images)
        batch_locs = self.group_data.get("locations") or []
        if not batch_locs:
            for p in self.group_data.get("products", []):
                if p.get("location"):
                    batch_locs.append(p.get("location"))
                if p.get("locations"):
                    batch_locs.extend(p.get("locations"))
            batch_locs = parse_location_entries(batch_locs)
        self.p_batch_locations.setPlainText("\n".join(batch_locs))
        self._update_batch_locations_count()
        self._refresh_product_list()
        self._loading = False

    def _collect_standard(self) -> dict:
        return {
            "tabs": self.tabs.value(),
            "min_price": self.min_price.text().strip(),
            "max_price": self.max_price.text().strip(),
            "category": self.category.currentText(),
            "condition": self.condition.currentText(),
            "titles": self._lines(self.titles),
            "description": self.description.toPlainText().strip(),
            "tags": [tag.strip() for tag in self.tags.toPlainText().split(",") if tag.strip()],
            "locations": self._lines(self.locations),
            "images": self.standard_gallery.get_images(),
            "title_mode": self.title_mode.currentText(),
            "tracking": self.tracking.currentText(),
            **{key: checkbox.isChecked() for key, checkbox in self.standard_options.items()},
        }

    @classmethod
    def _category(cls, value: str) -> str:
        migrated = cls.CATEGORY_MIGRATIONS.get(str(value), str(value))
        return migrated if migrated in cls.CATEGORIES else "Miscellaneous"

    def _mode_changed(self, index: int):
        self.mode_stack.setCurrentIndex(index)
        if not self._loading:
            self.group_data["mode"] = self.mode.currentData()

    def _create_group(self):
        name, ok = CustomInputDialog.get_text(self, "Create group", "Group name")
        name = name.strip()
        if ok and name:
            if name in AutomationWorkspaceStorage.list_groups():
                QMessageBox.warning(self, "Duplicate group", "That data group already exists.")
                return
            AutomationWorkspaceStorage.save_group(name, deepcopy(DEFAULT_ITEM_GROUP))
            self._populate_groups(name)

    def _delete_group(self):
        name = self.group.currentText()
        if QMessageBox.question(self, "Delete data group", f"Delete '{name}'?") == QMessageBox.Yes:
            AutomationWorkspaceStorage.delete_group(name)
            self._populate_groups()

    def _choose_images(self, product: bool):
        paths, _ = QFileDialog.getOpenFileNames(self, "Choose images", "", "Images (*.png *.jpg *.jpeg *.webp)")
        if not paths:
            return
        if product:
            self.product_images = list(dict.fromkeys(self.product_images + paths))[:10]
        else:
            self.standard_images = list(dict.fromkeys(self.standard_images + paths))[:10]
        if len(paths) > 10:
            self.message.setText("Facebook allows a maximum of 10 photos per listing; only the first 10 were kept.")
        self._render_images(product)

    def _clear_images(self, product: bool):
        if product:
            self.product_images = []
        else:
            self.standard_images = []
        self._render_images(product)

    def _render_images(self, product: bool):
        target = self.product_image_list if product else self.standard_image_list
        paths = self.product_images if product else self.standard_images
        target.clear()
        target.addItems([Path(path).name for path in paths])

    def _empty_product(self) -> dict:
        return {
            "title": "New product",
            "price": "",
            "category": "Miscellaneous",
            "condition": "New",
            "description": "",
            "location": "",
            "locations": [],
            "tags": [],
            "images": [],
            **{key: False for key in self.product_options},
        }

    def _on_batch_locations_changed(self):
        if self._loading:
            return
        self._update_batch_locations_count()
        self.group_data["locations"] = parse_location_entries(self.p_batch_locations.toPlainText())

    def _update_batch_locations_count(self):
        locs = parse_location_entries(self.p_batch_locations.toPlainText())
        p_count = len(self.group_data.get("products", []))
        self.p_batch_locations_count.setText(f"{len(locs)} locations entered · {p_count} products")

    def _auto_arrange_locations(self):
        locs = parse_location_entries(self.p_batch_locations.toPlainText())
        if not locs:
            QMessageBox.information(
                self,
                "Locations Needed",
                "Please enter or paste some locations into the Batch Target Locations box first.",
            )
            return

        products = self.group_data.setdefault("products", [])
        if not products:
            QMessageBox.information(
                self,
                "Products Needed",
                "Add at least one product before auto-arranging locations.",
            )
            return

        self._save_current_product()

        # Distribute sequentially so it never laps
        for i, prod in enumerate(products):
            assigned = locs[i % len(locs)]
            prod["location"] = assigned
            prod["locations"] = [assigned]

        self._refresh_product_list(self.current_product_index)
        self._update_batch_locations_count()

        if len(locs) >= len(products):
            self.message.setText(
                f"Auto-arranged {len(products)} products with 100% unique locations (zero overlap)!"
            )
        else:
            self.message.setText(
                f"Auto-arranged {len(products)} products across {len(locs)} locations (cycling occurred as products exceed locations)."
            )

    def _clear_batch_locations(self):
        self.p_batch_locations.clear()
        self._update_batch_locations_count()

    def _on_title_edited(self, text: str):
        if self._loading_product:
            return
        if self.current_product_index < 0:
            self._add_product()
            return
        item = self.product_list.item(self.current_product_index)
        display_title = text.strip() or "Untitled product"
        if item:
            products = self.group_data.get("products", [])
            loc = ""
            if 0 <= self.current_product_index < len(products):
                prod = products[self.current_product_index]
                loc = prod.get("location") or (prod.get("locations", [""])[0] if prod.get("locations") else "")
            if loc:
                item.setText(f"{self.current_product_index + 1}. {display_title} [📍 {loc}]")
            else:
                item.setText(f"{self.current_product_index + 1}. {display_title}")
        self._save_current_product()

    def _on_product_images_changed(self, paths: list[str]):
        if self._loading_product:
            return
        if self.current_product_index < 0 and paths:
            self._add_product()
        self.product_images = paths
        self._save_current_product()

    def _refresh_product_list(self, select: int | None = None):
        self._loading_product = True
        self.product_list.blockSignals(True)
        self.product_list.clear()
        products = self.group_data.setdefault("products", [])

        for index, product in enumerate(products, 1):
            title = product.get("title", "").strip() or "Untitled product"
            loc = product.get("location") or (product.get("locations", [""])[0] if product.get("locations") else "")
            if loc:
                self.product_list.addItem(f"{index}. {title} [📍 {loc}]")
            else:
                self.product_list.addItem(f"{index}. {title}")

        self.product_count.setText(f"Total products: {len(products)}")
        self._update_batch_locations_count()

        if products:
            target_row = min(select if select is not None else 0, len(products) - 1)
            target_row = max(0, target_row)
            self.product_list.setCurrentRow(target_row)
            self.product_list.blockSignals(False)
            self._load_product_at_row(target_row)
        else:
            self.current_product_index = -1
            self.product_list.blockSignals(False)
            self._clear_product_form()
            self.product_banner.setText(
                "No products added yet. Enter details below or click '+ Add product' to begin."
            )
            self._loading_product = False

    def _save_current_product(self):
        if self.current_product_index < 0 or self._loading_product:
            return
        products = self.group_data.setdefault("products", [])
        if self.current_product_index >= len(products):
            return
        current_prod = products[self.current_product_index]
        current_loc = current_prod.get("location", "")
        current_locs = current_prod.get("locations", [current_loc] if current_loc else [])
        products[self.current_product_index] = {
            "title": self.p_title.text().strip() or "Untitled product",
            "price": self.p_price.text().strip(),
            "category": self.p_category.currentText(),
            "condition": self.p_condition.currentText(),
            "description": self.p_description.toPlainText().strip(),
            "location": current_loc,
            "locations": current_locs,
            "tags": [tag.strip() for tag in self.p_tags.text().split(",") if tag.strip()],
            "images": self.product_gallery.get_images(),
            **{key: checkbox.isChecked() for key, checkbox in self.product_options.items()},
        }

    def _load_product_at_row(self, row: int):
        products = self.group_data.setdefault("products", [])
        if not 0 <= row < len(products):
            return
        self._loading_product = True
        self.current_product_index = row
        product = products[row]
        self.p_title.setText(product.get("title", "") if product.get("title") != "Untitled product" else "")
        self.p_price.setText(str(product.get("price", "")))
        self.p_category.setCurrentText(self._category(product.get("category", "Miscellaneous")))
        self.p_condition.setCurrentText(product.get("condition", "New"))
        self.p_description.setPlainText(product.get("description", ""))
        loc = product.get("location") or (product.get("locations", [""])[0] if product.get("locations") else "")
        if loc:
            self.p_assigned_location.setText(f"📍 {loc}")
            self.p_assigned_location.setStyleSheet("color: #0084FF; font-weight: bold; font-size: 13px;")
        else:
            self.p_assigned_location.setText("None (Click 'Auto-Arrange by Location' above)")
            self.p_assigned_location.setStyleSheet("color: #888888; font-style: italic; font-size: 13px;")
        self.p_tags.setText(", ".join(product.get("tags", [])))
        self.product_images = list(product.get("images", []))
        for key, checkbox in self.product_options.items():
            checkbox.setChecked(bool(product.get(key, False)))
        self.product_gallery.set_images(self.product_images)
        self.product_banner.setText(
            f"Editing Product #{row + 1} of {len(products)}: Any details you enter below save automatically. Click '+ Add product' to create a new item."
        )
        self._loading_product = False

    def _product_selected(self, row: int):
        if self._loading_product or row < 0:
            return
        self._save_current_product()
        self._load_product_at_row(row)

    def _clear_product_form(self):
        self.p_title.clear()
        self.p_price.clear()
        self.p_description.clear()
        self.p_assigned_location.setText("None (Click 'Auto-Arrange by Location' above)")
        self.p_assigned_location.setStyleSheet("color: #888888; font-style: italic; font-size: 13px;")
        self.p_tags.clear()
        self.product_images = []
        self.product_gallery.clear()

    def _add_product(self):
        self._save_current_product()
        products = self.group_data.setdefault("products", [])
        prod = self._empty_product()
        locs = parse_location_entries(self.p_batch_locations.toPlainText())
        if locs:
            assigned = locs[len(products) % len(locs)]
            prod["location"] = assigned
            prod["locations"] = [assigned]
        products.append(prod)
        self._refresh_product_list(len(products) - 1)

    def _duplicate_product(self):
        self._save_current_product()
        products = self.group_data.setdefault("products", [])
        if 0 <= self.current_product_index < len(products):
            cloned = deepcopy(products[self.current_product_index])
            locs = parse_location_entries(self.p_batch_locations.toPlainText())
            if locs and len(locs) > len(products):
                assigned = locs[len(products) % len(locs)]
                cloned["location"] = assigned
                cloned["locations"] = [assigned]
            products.insert(self.current_product_index + 1, cloned)
            self._refresh_product_list(self.current_product_index + 1)

    def _delete_product(self):
        products = self.group_data.setdefault("products", [])
        if 0 <= self.current_product_index < len(products):
            products.pop(self.current_product_index)
            self._refresh_product_list(max(0, self.current_product_index - 1))

    def _delete_all_products(self):
        if QMessageBox.question(self, "Delete all products", "Remove every product in this data group?") == QMessageBox.Yes:
            self.group_data["products"] = []
            self._refresh_product_list()

    def _reset_tracking(self):
        self.tracking.setCurrentText("Disabled")
        self.message.setText("Tracking reset for this data group.")

    def _export_group(self):
        self._prepare_group_data()
        path, _ = QFileDialog.getSaveFileName(self, "Export data group", f"{self.group.currentText()}.json", "JSON (*.json)")
        if path:
            Path(path).write_text(json.dumps(self.group_data, indent=2, ensure_ascii=False), encoding="utf-8")
            self.message.setText("Data group exported.")

    def _import_group(self):
        path, _ = QFileDialog.getOpenFileName(self, "Import data group", "", "JSON (*.json)")
        if not path:
            return
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("The JSON root must be an object.")
            self.group_data = data
            self._load_data_into_current_group()
            self.message.setText("Data imported. Click Save to keep it.")
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            QMessageBox.warning(self, "Import failed", str(exc))

    def _load_data_into_current_group(self):
        AutomationWorkspaceStorage.save_group(self.group.currentText(), self.group_data)
        self._load_group(self.group.currentText())

    def _prepare_group_data(self):
        self._save_current_product()
        self.group_data["mode"] = self.mode.currentData()
        self.group_data["standard"] = self._collect_standard()
        self.group_data["locations"] = parse_location_entries(self.p_batch_locations.toPlainText())
        locs = self.group_data["locations"]
        if locs:
            for i, prod in enumerate(self.group_data.get("products", [])):
                if not prod.get("location"):
                    assigned = locs[i % len(locs)]
                    prod["location"] = assigned
                    prod["locations"] = [assigned]

    def _save_and_accept(self):
        self._prepare_group_data()
        AutomationWorkspaceStorage.save_group(self.current_group_name or self.group.currentText(), self.group_data)
        self.accept()

    def selected_group(self) -> str:
        return self.group.currentText()
