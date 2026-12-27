"""Ultra AI Image Variation & De-duplication Engine.

Provides:
1. EXIF metadata stripping (zero camera/GPS traces)
2. Perceptual hash mutation & unique variant generation (subtle micro-crop, RGB jitter, brightness/contrast shift, micro-rotation)
3. Cryptographic and perceptual (dHash) image fingerprinting
4. Batch 1-to-N image uniqueness generator
5. Duplicate image detector
"""

from __future__ import annotations

import hashlib
import io
import math
import os
import random
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

try:
    from PIL import Image, ImageEnhance, ImageFilter, ImageOps
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


class ImageVariationService:
    """Enterprise image uniqueness and de-duplication engine for Marketplace listings."""

    SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

    @staticmethod
    def is_pil_available() -> bool:
        return PIL_AVAILABLE

    @classmethod
    def strip_exif(cls, input_path: Union[str, Path], output_path: Optional[Union[str, Path]] = None) -> Path:
        """Strip all EXIF, GPS, camera serials, and metadata from an image."""
        if not PIL_AVAILABLE:
            return Path(input_path)

        in_p = Path(input_path)
        out_p = Path(output_path) if output_path else in_p

        ext = out_p.suffix.lower()
        with Image.open(in_p) as img:
            mode = "RGB" if ext in {".jpg", ".jpeg"} and img.mode in ("RGBA", "P") else img.mode
            clean_img = Image.new(mode, img.size)
            clean_img.paste(img.convert(mode))

            out_p.parent.mkdir(parents=True, exist_ok=True)
            clean_img.save(out_p, quality=95, optimize=True)

        return out_p

    @classmethod
    def calculate_dhash(cls, image_path: Union[str, Path], hash_size: int = 8) -> str:
        """Calculate difference hash (dHash) for visual similarity comparison."""
        if not PIL_AVAILABLE:
            with open(image_path, "rb") as f:
                return hashlib.sha256(f.read()).hexdigest()[:16]

        with Image.open(image_path) as img:
            # Convert to grayscale and resize to (hash_size + 1, hash_size)
            resized = img.convert("L").resize(
                (hash_size + 1, hash_size),
                Image.Resampling.LANCZOS if hasattr(Image, "Resampling") else Image.LANCZOS
            )
            pixels = list(resized.tobytes())
            diff = []
            for row in range(hash_size):
                for col in range(hash_size):
                    idx = row * (hash_size + 1) + col
                    diff.append(pixels[idx] > pixels[idx + 1])

            decimal_value = 0
            for index, value in enumerate(diff):
                if value:
                    decimal_value += 1 << index
            return f"{decimal_value:016x}"

    @classmethod
    def hamming_distance(cls, hash1: str, hash2: str) -> int:
        """Calculate Hamming distance between two hex hashes (0 = identical)."""
        try:
            val1 = int(hash1, 16)
            val2 = int(hash2, 16)
            return bin(val1 ^ val2).count("1")
        except Exception:
            return 999

    @classmethod
    def are_images_duplicate(cls, path1: Union[str, Path], path2: Union[str, Path], threshold: int = 6) -> bool:
        """Check if two images are perceptual duplicates (Hamming distance <= threshold)."""
        h1 = cls.calculate_dhash(path1)
        h2 = cls.calculate_dhash(path2)
        return cls.hamming_distance(h1, h2) <= threshold

    @classmethod
    def generate_unique_variation(
        cls,
        input_path: Union[str, Path],
        output_path: Union[str, Path],
        *,
        seed: Optional[int] = None,
        flip_horizontal: bool = False,
        crop_percent: float = 0.015,
        rgb_jitter: float = 0.02,
        brightness_jitter: float = 0.03,
        contrast_jitter: float = 0.03,
    ) -> Path:
        """Generate a single visually identical yet computationally distinct image variation."""
        if not PIL_AVAILABLE:
            import shutil
            shutil.copy(input_path, output_path)
            return Path(output_path)

        rng = random.Random(seed) if seed is not None else random.Random()
        in_p = Path(input_path)
        out_p = Path(output_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)

        with Image.open(in_p) as img:
            if flip_horizontal:
                img = ImageOps.mirror(img)

            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")
            elif img.mode != "RGB":
                img = img.convert("RGB")

            width, height = img.size

            actual_crop_x = int(width * rng.uniform(0.005, max(0.006, crop_percent)))
            actual_crop_y = int(height * rng.uniform(0.005, max(0.006, crop_percent)))
            left = rng.randint(0, actual_crop_x)
            top = rng.randint(0, actual_crop_y)
            right = width - (actual_crop_x - left)
            bottom = height - (actual_crop_y - top)

            if right > left + 10 and bottom > top + 10:
                img = img.crop((left, top, right, bottom))

            b_factor = 1.0 + rng.uniform(-brightness_jitter, brightness_jitter)
            img = ImageEnhance.Brightness(img).enhance(b_factor)

            c_factor = 1.0 + rng.uniform(-contrast_jitter, contrast_jitter)
            img = ImageEnhance.Contrast(img).enhance(c_factor)

            s_factor = 1.0 + rng.uniform(-rgb_jitter, rgb_jitter)
            img = ImageEnhance.Color(img).enhance(s_factor)

            pixels = img.load()
            for corner_x, corner_y in [(0, 0), (img.width - 1, 0), (0, img.height - 1), (img.width - 1, img.height - 1)]:
                try:
                    r, g, b = pixels[corner_x, corner_y][:3]
                    delta = rng.choice([-3, -2, -1, 1, 2, 3])
                    pixels[corner_x, corner_y] = (
                        max(0, min(255, r + delta)),
                        max(0, min(255, b + delta)),
                        max(0, min(255, b + delta)),
                    )
                except Exception:
                    pass

            quality = rng.randint(92, 97)
            img.save(out_p, quality=quality, optimize=True)

        return out_p

    @classmethod
    def generate_batch_variations(
        cls,
        input_image: Union[str, Path],
        output_dir: Union[str, Path],
        count: int = 10,
        prefix: str = "variant",
    ) -> List[Path]:
        """Generate N unique variations of a single image and save them to output_dir."""
        in_p = Path(input_image)
        out_dir = Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        ext = in_p.suffix.lower() if in_p.suffix.lower() in cls.SUPPORTED_EXTENSIONS else ".jpg"
        results: List[Path] = []

        for i in range(1, count + 1):
            out_file = out_dir / f"{prefix}_{i:03d}{ext}"
            flip = (i % 2 == 0) and (count > 4)
            cls.generate_unique_variation(
                input_path=in_p,
                output_path=out_file,
                flip_horizontal=flip,
                crop_percent=0.02,
                rgb_jitter=0.03,
            )
            results.append(out_file)

        return results

    @classmethod
    def scan_for_duplicates(
        cls,
        image_paths: List[Union[str, Path]],
        threshold: int = 6,
    ) -> Dict[str, List[str]]:
        """Scan a list of image paths and group them into duplicate clusters."""
        clusters: Dict[str, List[str]] = {}
        hashes: List[Tuple[str, str]] = []

        for p in image_paths:
            path_obj = Path(p)
            if path_obj.is_file() and path_obj.suffix.lower() in cls.SUPPORTED_EXTENSIONS:
                try:
                    dh = cls.calculate_dhash(path_obj)
                    hashes.append((str(path_obj), dh))
                except Exception:
                    continue

        visited = set()
        for i, (path1, hash1) in enumerate(hashes):
            if path1 in visited:
                continue
            group = [path1]
            for j in range(i + 1, len(hashes)):
                path2, hash2 = hashes[j]
                if path2 not in visited and cls.hamming_distance(hash1, hash2) <= threshold:
                    group.append(path2)
                    visited.add(path2)
            if len(group) > 1:
                clusters[path1] = group
                visited.add(path1)

        return clusters
