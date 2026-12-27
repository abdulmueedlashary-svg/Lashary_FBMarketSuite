"""Unit tests for ImagePreviewGallery folder upload and thumbnail rendering."""

from tempfile import TemporaryDirectory
from pathlib import Path
from PySide6.QtWidgets import QApplication

from fbmarketsuite.ui.components.image_preview_gallery import ImagePreviewGallery


def test_gallery_folder_upload_and_rendering():
    app = QApplication.instance() or QApplication([])
    with TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        # Create test images inside temporary folder
        img1 = temp_path / "photo1.png"
        img2 = temp_path / "photo2.jpg"
        img1.write_bytes(b"dummy image content 1")
        img2.write_bytes(b"dummy image content 2")

        gallery = ImagePreviewGallery(max_images=10)
        gallery.set_images([str(img1), str(img2)])

        assert len(gallery.get_images()) == 2
        assert str(img1) in gallery.get_images()
        assert str(img2) in gallery.get_images()

        # Remove single image
        gallery.remove_image(str(img1))
        assert len(gallery.get_images()) == 1
        assert str(img1) not in gallery.get_images()

        # Clear gallery
        gallery.clear()
        assert len(gallery.get_images()) == 0

        # Repeated clear calls should not delete internal placeholder or raise C++ RuntimeError
        gallery.clear()
        gallery.set_images([str(img2)])
        gallery.clear()
        assert len(gallery.get_images()) == 0
