"""
Reusable Visual Image Thumbnail Preview Gallery with Folder & File Upload Support.
"""

from __future__ import annotations

from pathlib import Path
from typing import List

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from fbmarketsuite.ui.components.icons import tabler_icon

VALID_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}


class ThumbnailCard(QFrame):
    """Visual 64x64 rounded thumbnail card with an overlay delete button."""
    remove_requested = Signal(str)

    def __init__(self, path: str, parent=None):
        super().__init__(parent)
        self.image_path = path
        self.setFixedSize(74, 74)
        self.setObjectName("ThumbnailCard")
        self.setStyleSheet("""
            QFrame#ThumbnailCard {
                background: rgba(255, 255, 255, 0.04);
                border: 1px solid rgba(255, 255, 255, 0.12);
                border-radius: 8px;
            }
            QPushButton#ThumbnailDeleteBtn {
                background: #EF4444;
                color: #FFFFFF;
                border: none;
                border-radius: 10px;
                font-weight: bold;
                font-size: 13px;
            }
            QPushButton#ThumbnailDeleteBtn:hover {
                background: #DC2626;
            }
        """)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(3, 3, 3, 3)
        layout.setSpacing(0)

        self.preview = QLabel()
        self.preview.setFixedSize(68, 68)
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setToolTip(f"{Path(self.image_path).name}\n({self.image_path})")

        pixmap = QPixmap(self.image_path)
        if not pixmap.isNull():
            scaled = pixmap.scaled(68, 68, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            circular = QPixmap(68, 68)
            circular.fill(Qt.transparent)
            painter = QPainter(circular)
            painter.setRenderHint(QPainter.Antialiasing)
            path = QPainterPath()
            path.addRoundedRect(0, 0, 68, 68, 8, 8)
            painter.setClipPath(path)
            painter.drawPixmap(0, 0, scaled)
            painter.end()
            self.preview.setPixmap(circular)
        else:
            self.preview.setText("Image\nError")
            self.preview.setObjectName("MutedLabel")

        delete_btn = QPushButton("×", self)
        delete_btn.setObjectName("ThumbnailDeleteBtn")
        delete_btn.setFixedSize(20, 20)
        delete_btn.move(51, 3)
        delete_btn.clicked.connect(lambda: self.remove_requested.emit(self.image_path))

        layout.addWidget(self.preview)


class ImagePreviewGallery(QWidget):
    """
    Visual Image Preview Gallery supporting both file and folder uploads.
    Shows crisp 68x68 rounded thumbnails in a horizontal scroll area.
    """
    images_changed = Signal(list)

    def __init__(self, max_images: int = 10, parent=None):
        super().__init__(parent)
        self.max_images = max_images
        self.image_paths: List[str] = []
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        # Action Toolbar
        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)
        
        self.count_label = QLabel("Photos: 0 / 10")
        self.count_label.setObjectName("CardMetaLabel")

        upload_files_btn = QPushButton("Upload files")
        upload_files_btn.setObjectName("SecondaryButton")
        upload_files_btn.setIcon(tabler_icon("photo", "#60A5FA", 16))
        upload_files_btn.clicked.connect(self._upload_files)

        upload_folder_btn = QPushButton("Upload folder")
        upload_folder_btn.setObjectName("SecondaryButton")
        upload_folder_btn.setIcon(tabler_icon("folder-plus", "#38BDF8", 16))
        upload_folder_btn.setToolTip("Select a folder containing images. All images inside will be loaded automatically.")
        upload_folder_btn.clicked.connect(self._upload_folder)

        clear_btn = QPushButton("Clear all")
        clear_btn.setObjectName("LinkButton")
        clear_btn.clicked.connect(self.clear)

        toolbar.addWidget(self.count_label)
        toolbar.addStretch()
        toolbar.addWidget(upload_files_btn)
        toolbar.addWidget(upload_folder_btn)
        toolbar.addWidget(clear_btn)
        layout.addLayout(toolbar)

        # Horizontal Scroll Container for Thumbnails
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFixedHeight(92)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.scroll.setFrameShape(QScrollArea.NoFrame)

        self.scroll_content = QWidget()
        self.scroll_layout = QHBoxLayout(self.scroll_content)
        self.scroll_layout.setContentsMargins(4, 4, 4, 4)
        self.scroll_layout.setSpacing(10)
        self.scroll_layout.setAlignment(Qt.AlignLeft)

        self.empty_placeholder = QLabel("No photos uploaded yet. Select files or choose an entire folder.")
        self.empty_placeholder.setObjectName("MutedLabel")
        self.empty_placeholder.setAlignment(Qt.AlignCenter)
        self.scroll_layout.addWidget(self.empty_placeholder)

        self.scroll.setWidget(self.scroll_content)
        layout.addWidget(self.scroll)

    def set_images(self, paths: List[str]):
        """Sets the image paths list and re-renders visual thumbnails."""
        unique_valid = []
        for p in paths:
            p_str = str(p).strip()
            if p_str and Path(p_str).is_file() and p_str not in unique_valid:
                unique_valid.append(p_str)
        self.image_paths = unique_valid[: self.max_images]
        self._render()

    def get_images(self) -> List[str]:
        return list(self.image_paths)

    def add_images(self, new_paths: List[str]):
        combined = self.image_paths + new_paths
        self.set_images(combined)
        self.images_changed.emit(self.image_paths)

    def remove_image(self, path: str):
        if path in self.image_paths:
            self.image_paths.remove(path)
            self._render()
            self.images_changed.emit(self.image_paths)

    def clear(self):
        self.image_paths = []
        self._render()
        self.images_changed.emit(self.image_paths)

    def _upload_files(self):
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Select product photos",
            "",
            "Images (*.png *.jpg *.jpeg *.webp *.bmp *.gif)",
        )
        if files:
            self.add_images(files)

    def _upload_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self,
            "Select folder containing product photos",
            "",
            QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks,
        )
        if not folder:
            return
        folder_path = Path(folder)
        found_images = []
        if folder_path.is_dir():
            # Scan directory for image files
            for file_item in sorted(folder_path.iterdir()):
                if file_item.is_file() and file_item.suffix.lower() in VALID_IMAGE_EXTENSIONS:
                    found_images.append(str(file_item.resolve()))
        if found_images:
            self.add_images(found_images)

    def _render(self):
        # Clear existing scroll items
        while self.scroll_layout.count():
            item = self.scroll_layout.takeAt(0)
            w = item.widget()
            if w and w != self.empty_placeholder:
                w.deleteLater()

        self.count_label.setText(f"Photos: {len(self.image_paths)} / {self.max_images}")

        if not self.image_paths:
            self.scroll_layout.addWidget(self.empty_placeholder)
            self.empty_placeholder.show()
            return

        self.empty_placeholder.hide()
        for path in self.image_paths:
            card = ThumbnailCard(path)
            card.remove_requested.connect(self.remove_image)
            self.scroll_layout.addWidget(card)

        self.scroll_layout.addStretch()
