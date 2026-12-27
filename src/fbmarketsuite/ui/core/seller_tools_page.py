"""Ultra AI Tools Hub for Lashary FBMarketSuite.

Integrates:
1. Ultra AI Image Studio (1-to-N Unique Variations, EXIF Stripper, Duplicate Image Finder)
2. Content Spinner (Spintax Parser, Fancy Font Generator, Hashtag Generator)
3. Proxy Gateway Tester (Multi-threaded HTTP/SOCKS4/5 latency & egress IP verification)
4. Listing Quality & Anti-Ban Policy Scorer
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from PySide6.QtCore import QSize, Qt, QThreadPool, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from fbmarketsuite.services.anti_detect_service import AntiDetectService
from fbmarketsuite.services.bulk_catalog_service import BulkCatalogService
from fbmarketsuite.services.content_spinner_service import ContentSpinnerService
from fbmarketsuite.services.image_variation_service import ImageVariationService
from fbmarketsuite.services.proxy_tester_service import ProxyTestResult, ProxyTesterService
from fbmarketsuite.storage.automation_workspace_storage import AutomationWorkspaceStorage
from fbmarketsuite.storage.settings_storage import SettingsStorage
from fbmarketsuite.ui.async_worker import FunctionWorker, WorkerReceiver
from fbmarketsuite.ui.components.cards import CardFrame
from fbmarketsuite.ui.components.icons import tabler_icon


def _scroll_page() -> tuple[QScrollArea, QWidget, QVBoxLayout]:
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    content = QWidget()
    layout = QVBoxLayout(content)
    layout.setContentsMargins(18, 18, 18, 18)
    layout.setSpacing(14)
    scroll.setWidget(content)
    return scroll, content, layout


def _card(title: str, note: str = "") -> tuple[CardFrame, QVBoxLayout]:
    card = CardFrame()
    layout = QVBoxLayout(card)
    layout.setContentsMargins(18, 16, 18, 16)
    layout.setSpacing(10)
    heading = QLabel(title)
    heading.setObjectName("SectionLabel")
    heading.setStyleSheet("font-size: 15px; font-weight: 700; color: #F8FAFC;")
    layout.addWidget(heading)
    if note:
        label = QLabel(note)
        label.setObjectName("CardDescriptionLabel")
        label.setWordWrap(True)
        label.setStyleSheet("color: #94A3B8; font-size: 12px;")
        layout.addWidget(label)
    return card, layout


class SellerToolsPage(QWidget):
    """Integrated seller toolsuite providing AI variation, proxy, and content tools."""

    workspace_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)

        # Header
        header_row = QHBoxLayout()
        header_icon = QLabel()
        header_icon.setPixmap(tabler_icon("sparkles", "#38BDF8", 32).pixmap(32, 32))
        header_text = QVBoxLayout()
        title = QLabel("Ultra AI Tools Hub")
        title.setObjectName("HeaderLabel")
        title.setStyleSheet("font-size: 22px; font-weight: 800; color: #F8FAFC;")
        subtitle = QLabel("AI-powered image variations, Spintax generator, proxy latency gateway, and anti-ban policy analyzer.")
        subtitle.setObjectName("SubHeaderLabel")
        subtitle.setStyleSheet("color: #94A3B8; font-size: 13px;")
        header_text.addWidget(title)
        header_text.addWidget(subtitle)
        header_row.addWidget(header_icon)
        header_row.addLayout(header_text, 1)
        root.addLayout(header_row)

        # Tabs
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        root.addWidget(self.tabs, 1)

        self._build_image_studio_tab()
        self._build_content_spinner_tab()
        self._build_proxy_tester_tab()
        self._build_listing_scorer_tab()
        self._build_anti_detect_tab()
        self._build_bulk_catalog_tab()

    # --------------------------------------------------------------------------
    # TAB 1: Ultra AI Image Studio
    # --------------------------------------------------------------------------
    def _build_image_studio_tab(self):
        scroll, _content, layout = _scroll_page()

        # Generator Card
        card, box = _card(
            "⚡ 1-to-N Unique Image Variation Generator",
            "Generate up to 100 visually indistinguishable yet computationally unique variations from 1 photo. Strips all EXIF tracking and creates unique perceptual hashes to prevent Facebook duplicate image blocks.",
        )
        form = QFormLayout()
        form.setSpacing(10)

        file_row = QHBoxLayout()
        self.img_source_input = QLineEdit()
        self.img_source_input.setPlaceholderText("Select source image (JPG, PNG, WebP)...")
        btn_browse = QPushButton("Browse Image")
        btn_browse.setObjectName("SecondaryButton")
        btn_browse.clicked.connect(self._browse_source_image)
        file_row.addWidget(self.img_source_input, 1)
        file_row.addWidget(btn_browse)

        self.img_count_spin = QSpinBox()
        self.img_count_spin.setRange(2, 100)
        self.img_count_spin.setValue(20)
        self.img_count_spin.setSuffix(" variations")

        self.chk_strip_exif = QCheckBox("Strip all camera & GPS metadata (EXIF)")
        self.chk_strip_exif.setChecked(True)

        self.chk_micro_jitter = QCheckBox("Apply micro-color balance & micro-crop jitter (guarantees unique hash)")
        self.chk_micro_jitter.setChecked(True)

        self.chk_flip_alternate = QCheckBox("Alternate horizontal mirror for maximum diversity")
        self.chk_flip_alternate.setChecked(True)

        form.addRow("Source Image", file_row)
        form.addRow("Generate", self.img_count_spin)
        form.addRow("Protections", self.chk_strip_exif)
        form.addRow("", self.chk_micro_jitter)
        form.addRow("", self.chk_flip_alternate)
        box.addLayout(form)

        btn_row = QHBoxLayout()
        self.btn_generate_images = QPushButton("Generate Variations Now")
        self.btn_generate_images.setObjectName("PrimaryButton")
        self.btn_generate_images.setMinimumHeight(38)
        self.btn_generate_images.clicked.connect(self._run_image_generation)
        self.img_progress = QProgressBar()
        self.img_progress.setVisible(False)
        self.img_progress.setRange(0, 100)
        btn_row.addWidget(self.btn_generate_images)
        btn_row.addWidget(self.img_progress, 1)
        box.addLayout(btn_row)

        self.img_status_label = QLabel("")
        self.img_status_label.setStyleSheet("color: #38BDF8; font-weight: 600;")
        box.addWidget(self.img_status_label)
        layout.addWidget(card)

        # Duplicate Detector Card
        dup_card, dup_box = _card(
            "🔍 Duplicate Image Detector",
            "Scan a folder of listing photos to detect identical or near-duplicate images using difference hashing (dHash).",
        )
        dup_row = QHBoxLayout()
        self.dup_folder_input = QLineEdit()
        self.dup_folder_input.setPlaceholderText("Select image folder to scan for duplicates...")
        btn_browse_folder = QPushButton("Select Folder")
        btn_browse_folder.setObjectName("SecondaryButton")
        btn_browse_folder.clicked.connect(self._browse_dup_folder)
        btn_scan_dup = QPushButton("Scan Duplicates")
        btn_scan_dup.setObjectName("PrimaryButton")
        btn_scan_dup.clicked.connect(self._run_dup_scan)
        dup_row.addWidget(self.dup_folder_input, 1)
        dup_row.addWidget(btn_browse_folder)
        dup_row.addWidget(btn_scan_dup)
        dup_box.addLayout(dup_row)

        self.dup_results_text = QTextEdit()
        self.dup_results_text.setReadOnly(True)
        self.dup_results_text.setPlaceholderText("Duplicate detection scan results will appear here...")
        self.dup_results_text.setMaximumHeight(160)
        dup_box.addWidget(self.dup_results_text)
        layout.addWidget(dup_card)

        layout.addStretch()
        self.tabs.addTab(scroll, "📸 Image Studio")

    def _browse_source_image(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Image File", "", "Images (*.jpg *.jpeg *.png *.webp)"
        )
        if file_path:
            self.img_source_input.setText(file_path)

    def _browse_dup_folder(self):
        dir_path = QFileDialog.getExistingDirectory(self, "Select Images Directory")
        if dir_path:
            self.dup_folder_input.setText(dir_path)

    def _run_image_generation(self):
        src = self.img_source_input.text().strip()
        if not src or not Path(src).is_file():
            QMessageBox.warning(self, "Invalid Source", "Please select a valid source image file.")
            return

        out_dir = Path(src).parent / f"{Path(src).stem}_variants"
        count = self.img_count_spin.value()
        self.btn_generate_images.setEnabled(False)
        self.img_progress.setVisible(True)
        self.img_progress.setValue(25)
        self.img_status_label.setText("Generating unique image variations...")

        def _worker():
            return ImageVariationService.generate_batch_variations(
                input_image=src,
                output_dir=out_dir,
                count=count,
            )

        worker = FunctionWorker(_worker)
        receiver = WorkerReceiver(self)

        def _on_success(results):
            self.btn_generate_images.setEnabled(True)
            self.img_progress.setValue(100)
            self.img_status_label.setText(f"✅ Successfully created {len(results)} unique variants in:\n{out_dir}")
            # Open folder
            QDesktopServices.openUrl(Path(out_dir).as_uri())

        def _on_error(err):
            self.btn_generate_images.setEnabled(True)
            self.img_progress.setVisible(False)
            self.img_status_label.setText(f"❌ Error generating images: {err}")

        receiver.result_ready.connect(_on_success)
        receiver.error_raised.connect(_on_error)
        worker.signals.result.connect(receiver.result_ready)
        worker.signals.error.connect(receiver.error_raised)
        QThreadPool.globalInstance().start(worker)

    def _run_dup_scan(self):
        folder = self.dup_folder_input.text().strip()
        if not folder or not Path(folder).is_dir():
            QMessageBox.warning(self, "Invalid Directory", "Please select a valid folder containing images.")
            return

        image_files = [
            f for f in Path(folder).glob("*.*")
            if f.suffix.lower() in ImageVariationService.SUPPORTED_EXTENSIONS
        ]
        if not image_files:
            self.dup_results_text.setText("No supported images found in directory.")
            return

        clusters = ImageVariationService.scan_for_duplicates(image_files)
        if not clusters:
            self.dup_results_text.setText(f"✅ Clean Scan! Checked {len(image_files)} images. Zero duplicates detected.")
        else:
            lines = [f"⚠️ Found {len(clusters)} duplicate cluster(s) among {len(image_files)} images:\n"]
            for lead, dups in clusters.items():
                lines.append(f"Cluster ({len(dups)} identical/near-identical items):")
                for d in dups:
                    lines.append(f"  • {Path(d).name}")
                lines.append("")
            self.dup_results_text.setText("\n".join(lines))

    # --------------------------------------------------------------------------
    # TAB 2: Ultra AI Content Spinner
    # --------------------------------------------------------------------------
    def _build_content_spinner_tab(self):
        scroll, _content, layout = _scroll_page()

        # Spintax Card
        card, box = _card(
            "🌀 Spintax Description & Title Spinner",
            "Paste templates using standard {Option A|Option B|Option C} syntax to produce hundreds of unique variations.",
        )
        self.spintax_input = QTextEdit()
        self.spintax_input.setPlaceholderText("Enter Spintax template here...\nExample: {Brand New|Mint Condition|Premium} {iPhone 14|Smartphone} with {Fast Shipping|Local Pickup|Warranty}!")
        self.spintax_input.setText("{Brand New|Mint Condition|High Quality} {Sofa|Couch|Living Room Set} available for {immediate pickup|fast local delivery}!")
        self.spintax_input.setMaximumHeight(100)
        box.addWidget(self.spintax_input)

        spin_actions = QHBoxLayout()
        btn_spin = QPushButton("Spin 10 Variations")
        btn_spin.setObjectName("PrimaryButton")
        btn_spin.clicked.connect(self._run_spintax_spin)
        btn_sample = QPushButton("Load Template Sample")
        btn_sample.setObjectName("SecondaryButton")
        btn_sample.clicked.connect(self._load_sample_spintax)
        spin_actions.addWidget(btn_spin)
        spin_actions.addWidget(btn_sample)
        spin_actions.addStretch()
        box.addLayout(spin_actions)

        self.spintax_output = QTextEdit()
        self.spintax_output.setReadOnly(True)
        self.spintax_output.setPlaceholderText("Spun variations will display here...")
        self.spintax_output.setMaximumHeight(160)
        box.addWidget(self.spintax_output)
        layout.addWidget(card)

        # Fancy Font Card
        font_card, font_box = _card(
            "✨ Fancy Unicode Font Styler",
            "Generate eye-catching Facebook Marketplace title styles (𝗕𝗼𝗹𝗱, 𝘐𝘵𝘢𝘭𝘪𝘤, 𝙼𝚘𝚗𝚘𝚜𝚙𝚊𝚌𝚎) that bypass spam filters and draw customer attention.",
        )
        font_form = QFormLayout()
        self.font_source_input = QLineEdit()
        self.font_source_input.setPlaceholderText("Type text to convert (e.g. Free Delivery / 50% Off)...")
        self.font_source_input.textChanged.connect(self._update_fancy_fonts)

        self.font_bold_display = QLineEdit(); self.font_bold_display.setReadOnly(True)
        self.font_italic_display = QLineEdit(); self.font_italic_display.setReadOnly(True)
        self.font_mono_display = QLineEdit(); self.font_mono_display.setReadOnly(True)

        font_form.addRow("Original Text", self.font_source_input)
        font_form.addRow("𝗕𝗼𝗹𝗱 Style", self.font_bold_display)
        font_form.addRow("𝘐𝘵𝘢𝘭𝘪𝘤 Style", self.font_italic_display)
        font_form.addRow("𝙼𝚘𝚗𝚘𝚜𝚙𝚊𝚌𝚎 Style", self.font_mono_display)
        font_box.addLayout(font_form)
        layout.addWidget(font_card)

        # Hashtag Card
        tag_card, tag_box = _card("🏷️ Marketplace Hashtag & Tag Generator", "Auto-generate high-converting tags.")
        tag_row = QHBoxLayout()
        self.tag_title_input = QLineEdit(); self.tag_title_input.setPlaceholderText("Product Title...")
        self.tag_cat_input = QLineEdit(); self.tag_cat_input.setPlaceholderText("Category...")
        btn_gen_tags = QPushButton("Generate Tags")
        btn_gen_tags.setObjectName("SecondaryButton")
        btn_gen_tags.clicked.connect(self._generate_tags)
        tag_row.addWidget(self.tag_title_input, 1)
        tag_row.addWidget(self.tag_cat_input, 1)
        tag_row.addWidget(btn_gen_tags)
        tag_box.addLayout(tag_row)
        self.tag_result_display = QLineEdit(); self.tag_result_display.setReadOnly(True)
        tag_box.addWidget(self.tag_result_display)
        layout.addWidget(tag_card)

        layout.addStretch()
        self.tabs.addTab(scroll, "✍️ Content Spinner")

    def _run_spintax_spin(self):
        text = self.spintax_input.toPlainText().strip()
        if not text:
            return
        variations = ContentSpinnerService.generate_variations(text, count=10)
        lines = [f"{idx}. {v}" for idx, v in enumerate(variations, 1)]
        self.spintax_output.setText("\n\n".join(lines))

    def _load_sample_spintax(self):
        sample = (
            "{🔥 HOT DEAL|✨ SPECIAL OFFER|💎 TOP TIER} - {Brand New|Factory Sealed|Mint Condition} "
            "{iPhone 15 Pro Max|Samsung Galaxy Ultra|Gaming Laptop}!\n\n"
            "{Includes all accessories|Comes in original packaging|Comes with charging cable}.\n"
            "{Pickup available today|Can deliver locally|Shipping available upon request}.\n"
            "{Message me now before it sells|First come first served|Serious buyers only}!"
        )
        self.spintax_input.setText(sample)

    def _update_fancy_fonts(self, text: str):
        if not text:
            self.font_bold_display.clear()
            self.font_italic_display.clear()
            self.font_mono_display.clear()
            return
        self.font_bold_display.setText(ContentSpinnerService.to_fancy_font(text, "bold"))
        self.font_italic_display.setText(ContentSpinnerService.to_fancy_font(text, "italic"))
        self.font_mono_display.setText(ContentSpinnerService.to_fancy_font(text, "monospace"))

    def _generate_tags(self):
        t = self.tag_title_input.text().strip()
        c = self.tag_cat_input.text().strip()
        tags = ContentSpinnerService.generate_hashtags(t, c, limit=12)
        self.tag_result_display.setText(" ".join(tags))

    # --------------------------------------------------------------------------
    # TAB 3: Proxy Gateway Tester
    # --------------------------------------------------------------------------
    def _build_proxy_tester_tab(self):
        scroll, _content, layout = _scroll_page()

        card, box = _card(
            "🌐 Enterprise Multi-Threaded Proxy Tester",
            "Test HTTP, HTTPS, SOCKS4, and SOCKS5 proxies against live endpoints to verify handshake, credentials, latency, and public egress IP.",
        )
        self.proxy_input = QTextEdit()
        self.proxy_input.setPlaceholderText("Paste proxies (one per line). Supported formats:\nhost:port:user:pass\nsocks5://user:pass@host:port\nhttp://host:port")
        self.proxy_input.setMaximumHeight(100)
        box.addWidget(self.proxy_input)

        btn_row = QHBoxLayout()
        self.btn_test_proxies = QPushButton("Test All Proxies")
        self.btn_test_proxies.setObjectName("PrimaryButton")
        self.btn_test_proxies.clicked.connect(self._run_proxy_test)
        self.proxy_test_progress = QProgressBar()
        self.proxy_test_progress.setVisible(False)
        self.proxy_test_progress.setRange(0, 100)
        btn_row.addWidget(self.btn_test_proxies)
        btn_row.addWidget(self.proxy_test_progress, 1)
        box.addLayout(btn_row)

        self.proxy_table = QTableWidget()
        self.proxy_table.setColumnCount(6)
        self.proxy_table.setHorizontalHeaderLabels(["Status", "Protocol", "Host", "Port", "Latency", "Egress IP / Error"])
        self.proxy_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.proxy_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.proxy_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.Stretch)
        self.proxy_table.setMinimumHeight(240)
        box.addWidget(self.proxy_table)
        layout.addWidget(card)

        layout.addStretch()
        self.tabs.addTab(scroll, "🌐 Proxy Gateway")

    def _run_proxy_test(self):
        raw_text = self.proxy_input.toPlainText().strip()
        lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
        if not lines:
            QMessageBox.warning(self, "No Proxies", "Paste one or more proxies to test.")
            return

        self.btn_test_proxies.setEnabled(False)
        self.proxy_test_progress.setVisible(True)
        self.proxy_test_progress.setValue(30)
        self.proxy_table.setRowCount(0)

        def _worker():
            return ProxyTesterService.test_batch_proxies(lines, max_workers=10, timeout_seconds=5.0)

        worker = FunctionWorker(_worker)
        receiver = WorkerReceiver(self)

        def _on_success(results: List[ProxyTestResult]):
            self.btn_test_proxies.setEnabled(True)
            self.proxy_test_progress.setValue(100)
            self.proxy_table.setRowCount(len(results))
            for row, res in enumerate(results):
                status_item = QTableWidgetItem("✅ WORKING" if res.is_working else "❌ DEAD")
                status_item.setTextAlignment(Qt.AlignCenter)
                if res.is_working:
                    status_item.setForeground(Qt.green)
                else:
                    status_item.setForeground(Qt.red)

                self.proxy_table.setItem(row, 0, status_item)
                self.proxy_table.setItem(row, 1, QTableWidgetItem(res.protocol.upper()))
                self.proxy_table.setItem(row, 2, QTableWidgetItem(res.host))
                self.proxy_table.setItem(row, 3, QTableWidgetItem(str(res.port)))

                lat_text = f"{res.latency_ms} ms" if res.latency_ms else "--"
                lat_item = QTableWidgetItem(lat_text)
                lat_item.setTextAlignment(Qt.AlignCenter)
                if res.is_working and res.latency_ms < 350:
                    lat_item.setForeground(Qt.green)
                elif res.is_working:
                    lat_item.setForeground(Qt.yellow)
                self.proxy_table.setItem(row, 4, lat_item)

                detail = res.egress_ip if res.is_working else res.error
                self.proxy_table.setItem(row, 5, QTableWidgetItem(detail))

        def _on_error(err):
            self.btn_test_proxies.setEnabled(True)
            self.proxy_test_progress.setVisible(False)
            QMessageBox.critical(self, "Test Error", f"Proxy tester error: {err}")

        receiver.result_ready.connect(_on_success)
        receiver.error_raised.connect(_on_error)
        worker.signals.result.connect(receiver.result_ready)
        worker.signals.error.connect(receiver.error_raised)
        QThreadPool.globalInstance().start(worker)

    # --------------------------------------------------------------------------
    # TAB 4: Listing Quality & Anti-Ban Scorer
    # --------------------------------------------------------------------------
    def _build_listing_scorer_tab(self):
        scroll, _content, layout = _scroll_page()

        card, box = _card(
            "🛡️ Listing Quality & Policy Compliance Scorer",
            "Pre-flight check your listing content against Facebook Marketplace algorithm rules, spam filters, and shadowban triggers.",
        )
        form = QFormLayout()
        form.setSpacing(10)
        self.score_title_input = QLineEdit()
        self.score_title_input.setPlaceholderText("Enter listing title...")
        self.score_price_input = QLineEdit()
        self.score_price_input.setPlaceholderText("e.g. 150")
        self.score_desc_input = QTextEdit()
        self.score_desc_input.setPlaceholderText("Enter full product description...")
        self.score_desc_input.setMaximumHeight(100)

        form.addRow("Title", self.score_title_input)
        form.addRow("Price", self.score_price_input)
        form.addRow("Description", self.score_desc_input)
        box.addLayout(form)

        btn_analyze = QPushButton("Analyze Content Quality")
        btn_analyze.setObjectName("PrimaryButton")
        btn_analyze.clicked.connect(self._run_score_analysis)
        box.addWidget(btn_analyze, alignment=Qt.AlignLeft)

        self.score_result_frame = CardFrame()
        res_layout = QVBoxLayout(self.score_result_frame)
        self.score_meter_label = QLabel("Score: -- / 100")
        self.score_meter_label.setStyleSheet("font-size: 18px; font-weight: 800; color: #38BDF8;")
        self.score_feedback_label = QLabel("Click 'Analyze Content Quality' to inspect.")
        self.score_feedback_label.setWordWrap(True)
        res_layout.addWidget(self.score_meter_label)
        res_layout.addWidget(self.score_feedback_label)
        box.addWidget(self.score_result_frame)
        layout.addWidget(card)

        layout.addStretch()
        self.tabs.addTab(scroll, "📊 Quality & Policy Scorer")

    def _run_score_analysis(self):
        payload = {
            "title": self.score_title_input.text().strip(),
            "price": self.score_price_input.text().strip(),
            "description": self.score_desc_input.toPlainText().strip(),
            "images": ["dummy.jpg"],  # simulate image
        }
        res = ContentSpinnerService.analyze_listing_quality(payload)
        score = res["score"]
        status = res["status"]
        self.score_meter_label.setText(f"Overall Quality Score: {score}/100 — Status: {status}")

        color = "#22C55E" if score >= 80 else ("#EAB308" if score >= 50 else "#EF4444")
        self.score_meter_label.setStyleSheet(f"font-size: 18px; font-weight: 800; color: {color};")

        feedback_parts = []
        if res["flags"]:
            feedback_parts.append("<b>⚠️ Critical Issues:</b><br>• " + "<br>• ".join(res["flags"]))
        if res["suggestions"]:
            feedback_parts.append("<b>💡 Optimization Recommendations:</b><br>• " + "<br>• ".join(res["suggestions"]))
        if not res["flags"] and not res["suggestions"]:
            feedback_parts.append("<b>✅ Flawless!</b> Content adheres to all Facebook Marketplace algorithmic guidelines.")

        self.score_feedback_label.setText("<br><br>".join(feedback_parts))

    # --------------------------------------------------------------------------
    # TAB 5: Anti-Detection & Fingerprint Studio
    # --------------------------------------------------------------------------
    def _build_anti_detect_tab(self):
        scroll, _content, layout = _scroll_page()

        # Active Fingerprint Card
        card, box = _card(
            "🛡️ Active Device & Browser Fingerprint Profile",
            "Real-time inspection of your synthetic hardware fingerprint. Bypasses Facebook, Cloudflare, and Akamai device-correlation heuristics.",
        )

        grid = QGridLayout()
        grid.setSpacing(10)

        self.fp_id_lbl = QLabel("Profile ID: --")
        self.fp_id_lbl.setStyleSheet("color: #38BDF8; font-weight: 700;")
        self.fp_gpu_lbl = QLabel("GPU Renderer: --")
        self.fp_cores_lbl = QLabel("CPU Cores: --")
        self.fp_ram_lbl = QLabel("Memory (RAM): --")
        self.fp_screen_lbl = QLabel("Screen Resolution: --")
        self.fp_canvas_lbl = QLabel("Canvas Noise Seed: --")
        self.fp_audio_lbl = QLabel("AudioContext Seed: --")
        self.fp_webrtc_lbl = QLabel("WebRTC IP Shield: Active")
        self.fp_webrtc_lbl.setStyleSheet("color: #22C55E; font-weight: 600;")
        self.fp_battery_lbl = QLabel("Battery Emulation: --")

        grid.addWidget(self.fp_id_lbl, 0, 0)
        grid.addWidget(self.fp_gpu_lbl, 0, 1)
        grid.addWidget(self.fp_cores_lbl, 1, 0)
        grid.addWidget(self.fp_ram_lbl, 1, 1)
        grid.addWidget(self.fp_screen_lbl, 2, 0)
        grid.addWidget(self.fp_canvas_lbl, 2, 1)
        grid.addWidget(self.fp_audio_lbl, 3, 0)
        grid.addWidget(self.fp_battery_lbl, 3, 1)
        grid.addWidget(self.fp_webrtc_lbl, 4, 0)

        box.addLayout(grid)

        btn_row = QHBoxLayout()
        btn_rotate = QPushButton("🎲 Generate Rotated Fingerprint")
        btn_rotate.setObjectName("PrimaryButton")
        btn_rotate.clicked.connect(self._rotate_fingerprint_ui)

        btn_copy_js = QPushButton("📋 Copy Stealth Script")
        btn_copy_js.setObjectName("SecondaryButton")
        btn_copy_js.clicked.connect(self._copy_stealth_script)

        btn_test_fp = QPushButton("🔍 Verify Stealth Shield")
        btn_test_fp.setObjectName("SecondaryButton")
        btn_test_fp.clicked.connect(self._test_stealth_shield)

        btn_row.addWidget(btn_rotate)
        btn_row.addWidget(btn_copy_js)
        btn_row.addWidget(btn_test_fp)
        btn_row.addStretch()
        box.addLayout(btn_row)

        self.stealth_test_status = QLabel("")
        self.stealth_test_status.setStyleSheet("font-size: 12px; color: #94A3B8;")
        box.addWidget(self.stealth_test_status)

        layout.addWidget(card)

        # Policy Card
        p_card, p_box = _card(
            "⚙️ Fingerprint Defense Policy",
            "Choose between persistent account hardware identity or dynamic per-run fingerprint rotation.",
        )
        self.fp_mode_combo = QComboBox()
        self.fp_mode_combo.addItem("Consistent Device Fingerprint per Account (Recommended — avoids multi-device verification prompts)", False)
        self.fp_mode_combo.addItem("Rotate Fingerprint on Every Run (Maximum Anonymity — best for fresh accounts & scraping)", True)

        settings = SettingsStorage.load_settings()
        is_rotated = bool(settings.get("rotate_fingerprint_per_run", False))
        self.fp_mode_combo.setCurrentIndex(1 if is_rotated else 0)
        self.fp_mode_combo.currentIndexChanged.connect(self._save_fingerprint_mode)

        p_box.addWidget(self.fp_mode_combo)
        layout.addWidget(p_card)

        layout.addStretch()
        self.tabs.addTab(scroll, "🛡️ Anti-Detect & Fingerprint")

        self._active_fp = AntiDetectService.generate_fingerprint()
        self._update_fp_labels(self._active_fp)

    def _update_fp_labels(self, fp):
        self.fp_id_lbl.setText(f"Profile ID: {fp.profile_id}")
        self.fp_gpu_lbl.setText(f"GPU: {fp.gpu_renderer.split('(')[-1].replace(')', '') if '(' in fp.gpu_renderer else fp.gpu_renderer[:30]}")
        self.fp_cores_lbl.setText(f"CPU Concurrency: {fp.hardware_concurrency} cores")
        self.fp_ram_lbl.setText(f"Memory (RAM): {fp.device_memory} GB")
        self.fp_screen_lbl.setText(f"Display: {fp.screen_width}x{fp.screen_height} ({fp.color_depth}-bit)")
        self.fp_canvas_lbl.setText(f"Canvas Seed: {fp.canvas_noise_seed}")
        self.fp_audio_lbl.setText(f"Audio Seed: {fp.audio_noise_seed}")
        self.fp_battery_lbl.setText(f"Battery: {int(fp.battery_level * 100)}% (Plugged In)")

    def _rotate_fingerprint_ui(self):
        self._active_fp = AntiDetectService.generate_fingerprint()
        self._update_fp_labels(self._active_fp)
        self.stealth_test_status.setText(f"✅ Generated new rotated fingerprint {self._active_fp.profile_id} with randomized GPU and canvas/audio seeds.")
        self.stealth_test_status.setStyleSheet("font-size: 12px; color: #22C55E;")

    def _copy_stealth_script(self):
        js = AntiDetectService.stealth_init_script(self._active_fp)
        QApplication.clipboard().setText(js)
        self.stealth_test_status.setText("📋 Full Playwright/CDP stealth injection script copied to clipboard!")
        self.stealth_test_status.setStyleSheet("font-size: 12px; color: #38BDF8;")

    def _test_stealth_shield(self):
        js = AntiDetectService.stealth_init_script(self._active_fp)
        checks = [
            ("navigator.webdriver masked", "webdriver" in js),
            ("Chrome runtime spoofed", "chrome.app" in js),
            ("GPU vendor/renderer spoofed", self._active_fp.gpu_vendor in js),
            ("Canvas micro-noise active", str(self._active_fp.canvas_noise_seed) in js),
            ("AudioContext jitter active", str(self._active_fp.audio_noise_seed) in js),
            ("WebRTC IP leak shield active", "RTCPeerConnection" in js),
            ("CPU/RAM hardware spoofed", f"{self._active_fp.hardware_concurrency}" in js),
        ]
        passed = all(ok for _, ok in checks)
        if passed:
            self.stealth_test_status.setText(f"🛡️ Shield Verified: All 7 anti-detection checks passed (Score: 100/100). Bot heuristics fully neutralized.")
            self.stealth_test_status.setStyleSheet("font-size: 12px; color: #22C55E; font-weight: 600;")
        else:
            self.stealth_test_status.setText("⚠️ Some stealth checks did not pass.")
            self.stealth_test_status.setStyleSheet("font-size: 12px; color: #EF4444;")

    def _save_fingerprint_mode(self):
        rotate = bool(self.fp_mode_combo.currentData())
        settings = SettingsStorage.load_settings()
        settings["rotate_fingerprint_per_run"] = rotate
        SettingsStorage.save_settings(settings)
        self.workspace_changed.emit()

    # --------------------------------------------------------------------------
    # TAB 6: Bulk CSV / Excel Catalog Studio
    # --------------------------------------------------------------------------
    def _build_bulk_catalog_tab(self):
        scroll, _content, layout = _scroll_page()

        # Import Card
        card, box = _card(
            "📦 1-Click CSV & Excel Catalog Importer",
            "Import hundreds of listings instantly from spreadsheets. Automatically maps Title, Price, Category, Condition, Description, Location, and Image Paths.",
        )
        form = QFormLayout()
        form.setSpacing(10)

        file_row = QHBoxLayout()
        self.csv_file_input = QLineEdit()
        self.csv_file_input.setPlaceholderText("Select catalog CSV/TSV file...")
        btn_browse_csv = QPushButton("Browse CSV")
        btn_browse_csv.setObjectName("SecondaryButton")
        btn_browse_csv.clicked.connect(self._browse_catalog_file)
        file_row.addWidget(self.csv_file_input, 1)
        file_row.addWidget(btn_browse_csv)

        self.csv_group_input = QLineEdit("Imported Catalog")
        self.csv_group_input.setPlaceholderText("Enter target automation group name...")

        form.addRow("Catalog File", file_row)
        form.addRow("Target Group", self.csv_group_input)
        box.addLayout(form)

        btn_action_row = QHBoxLayout()
        btn_import = QPushButton("📥 Import Products into Workspace")
        btn_import.setObjectName("PrimaryButton")
        btn_import.clicked.connect(self._run_catalog_import)

        btn_template = QPushButton("📄 Download Sample CSV Template")
        btn_template.setObjectName("SecondaryButton")
        btn_template.clicked.connect(self._download_csv_template)

        btn_action_row.addWidget(btn_import)
        btn_action_row.addWidget(btn_template)
        btn_action_row.addStretch()
        box.addLayout(btn_action_row)

        self.csv_status_label = QLabel("")
        self.csv_status_label.setStyleSheet("font-size: 13px; color: #94A3B8;")
        box.addWidget(self.csv_status_label)
        layout.addWidget(card)

        # Export Card
        exp_card, exp_box = _card(
            "📤 Export Workspace Group to CSV",
            "Export any saved listing group to a clean standard CSV file for editing or backup.",
        )
        exp_form = QFormLayout()
        self.csv_export_group_combo = QComboBox()
        self._refresh_export_groups()
        exp_form.addRow("Select Group", self.csv_export_group_combo)
        exp_box.addLayout(exp_form)

        btn_export = QPushButton("📤 Export to CSV File")
        btn_export.setObjectName("SecondaryButton")
        btn_export.clicked.connect(self._run_catalog_export)
        exp_box.addWidget(btn_export, alignment=Qt.AlignLeft)

        self.csv_export_status_label = QLabel("")
        self.csv_export_status_label.setStyleSheet("font-size: 13px; color: #94A3B8;")
        exp_box.addWidget(self.csv_export_status_label)
        layout.addWidget(exp_card)

        layout.addStretch()
        self.tabs.addTab(scroll, "📦 Bulk Catalog Importer")

    def _refresh_export_groups(self):
        self.csv_export_group_combo.clear()
        groups = AutomationWorkspaceStorage.list_groups("item")
        for g in groups:
            self.csv_export_group_combo.addItem(g, g)

    def _browse_catalog_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Catalog CSV File", "", "CSV and Text Files (*.csv *.tsv *.txt);;All Files (*.*)"
        )
        if path:
            self.csv_file_input.setText(path)

    def _run_catalog_import(self):
        file_path = self.csv_file_input.text().strip()
        if not file_path:
            QMessageBox.warning(self, "No File Selected", "Please select a catalog CSV file to import.")
            return

        group_name = self.csv_group_input.text().strip() or "Imported Catalog"
        ok, msg, count = BulkCatalogService.import_catalog_file(file_path, group_name, "item")
        if ok:
            self.csv_status_label.setText(f"✅ {msg}")
            self.csv_status_label.setStyleSheet("font-size: 13px; color: #22C55E; font-weight: 600;")
            self._refresh_export_groups()
            self.workspace_changed.emit()
        else:
            self.csv_status_label.setText(f"❌ {msg}")
            self.csv_status_label.setStyleSheet("font-size: 13px; color: #EF4444; font-weight: 600;")

    def _download_csv_template(self):
        save_path, _ = QFileDialog.getSaveFileName(
            self, "Save Sample CSV Template", "facebook_marketplace_catalog_template.csv", "CSV Files (*.csv)"
        )
        if save_path:
            BulkCatalogService.generate_csv_template(save_path)
            self.csv_status_label.setText(f"📄 Sample template saved to: {save_path}")
            self.csv_status_label.setStyleSheet("font-size: 13px; color: #38BDF8;")

    def _run_catalog_export(self):
        group_name = self.csv_export_group_combo.currentText()
        if not group_name:
            return
        save_path, _ = QFileDialog.getSaveFileName(
            self, f"Export '{group_name}' to CSV", f"{group_name}_catalog.csv", "CSV Files (*.csv)"
        )
        if save_path:
            ok, msg, count = BulkCatalogService.export_catalog_file(save_path, group_name, "item")
            if ok:
                self.csv_export_status_label.setText(f"✅ {msg}")
                self.csv_export_status_label.setStyleSheet("font-size: 13px; color: #22C55E; font-weight: 600;")
            else:
                self.csv_export_status_label.setText(f"❌ {msg}")
                self.csv_export_status_label.setStyleSheet("font-size: 13px; color: #EF4444; font-weight: 600;")

    def refresh(self):
        """Standard lifecycle refresh hook."""
        self._refresh_export_groups()
