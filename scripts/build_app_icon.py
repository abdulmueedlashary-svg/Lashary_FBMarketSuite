"""Build the canonical multi-resolution Windows icon from an approved PNG."""

from __future__ import annotations

import argparse
import shutil
import struct
from pathlib import Path

from PySide6.QtCore import QByteArray, QBuffer, QIODevice, Qt
from PySide6.QtGui import QColor, QImage, QPainter


ICON_SIZES = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)


def _png_frame(source: QImage, size: int) -> bytes:
    frame = QImage(size, size, QImage.Format_ARGB32)
    frame.fill(QColor(0, 0, 0, 0))
    scaled = source.scaled(
        size,
        size,
        Qt.KeepAspectRatio,
        Qt.SmoothTransformation,
    )
    painter = QPainter(frame)
    painter.drawImage((size - scaled.width()) // 2, (size - scaled.height()) // 2, scaled)
    painter.end()

    payload = QByteArray()
    buffer = QBuffer(payload)
    buffer.open(QIODevice.WriteOnly)
    if not frame.save(buffer, "PNG"):
        raise RuntimeError(f"Could not encode the {size}px icon frame.")
    buffer.close()
    return bytes(payload)


def build_icon(source_path: Path, png_path: Path, ico_path: Path) -> None:
    source = QImage(str(source_path))
    if source.isNull():
        raise RuntimeError(f"Could not read approved icon: {source_path}")
    if source.width() != source.height():
        raise RuntimeError("The approved application icon must use a square canvas.")

    png_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_path, png_path)

    frames = [_png_frame(source, size) for size in ICON_SIZES]
    header_size = 6 + (16 * len(frames))
    offset = header_size
    entries = []
    for size, payload in zip(ICON_SIZES, frames, strict=True):
        dimension = 0 if size == 256 else size
        entries.append(
            struct.pack(
                "<BBBBHHII",
                dimension,
                dimension,
                0,
                0,
                1,
                32,
                len(payload),
                offset,
            )
        )
        offset += len(payload)

    ico_path.write_bytes(
        struct.pack("<HHH", 0, 1, len(frames))
        + b"".join(entries)
        + b"".join(frames)
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("png", type=Path)
    parser.add_argument("ico", type=Path)
    args = parser.parse_args()
    build_icon(args.source.resolve(), args.png.resolve(), args.ico.resolve())


if __name__ == "__main__":
    main()
