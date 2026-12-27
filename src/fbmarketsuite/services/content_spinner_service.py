"""Ultra AI Content Spinner, Spintax Parser, Fancy Font & Listing Quality Engine.

Provides:
1. Nested Spintax parsing and variation generation
2. Fancy Unicode font conversion for high-converting Marketplace titles
3. Automated hashtag and keyword generation
4. Listing quality and policy ban-risk scoring
"""

from __future__ import annotations

import random
import re
from typing import Any, Dict, List, Optional, Set


class ContentSpinnerService:
    """Spintax text spinning, fancy font formatting, and listing quality analysis."""

    # Unicode font mapping tables
    FONT_STYLES = {
        "bold": {
            "a": "𝗮", "b": "𝗯", "c": "𝗰", "d": "𝗱", "e": "𝗲", "f": "𝗳", "g": "𝗴", "h": "𝗵",
            "i": "𝗶", "j": "𝗷", "k": "𝗸", "l": "𝗹", "m": "𝗺", "n": "𝗻", "o": "𝗼", "p": "𝗽",
            "q": "𝗾", "r": "𝗿", "s": "𝘀", "t": "𝘁", "u": "𝘂", "v": "𝘃", "w": "𝘄", "x": "𝘅",
            "y": "𝘆", "z": "𝘇",
            "A": "𝗔", "B": "𝗕", "C": "𝗖", "D": "𝗗", "E": "𝗘", "F": "𝗙", "G": "𝗚", "H": "𝗛",
            "I": "𝗜", "J": "𝗝", "K": "𝗞", "L": "𝗟", "M": "𝗠", "N": "𝗡", "O": "𝗢", "P": "𝗣",
            "Q": "𝗤", "R": "𝗥", "S": "𝗦", "T": "𝗧", "U": "𝗨", "V": "𝗩", "W": "𝗪", "X": "𝗫",
            "Y": "𝗬", "Z": "𝗭",
            "0": "𝟬", "1": "𝟭", "2": "𝟮", "3": "𝟯", "4": "𝟰", "5": "𝟱", "6": "𝟲", "7": "𝟳",
            "8": "𝟴", "9": "𝟵",
        },
        "italic": {
            "a": "𝘢", "b": "𝘣", "c": "𝘤", "d": "𝘥", "e": "𝘦", "f": "𝘧", "g": "𝘨", "h": "𝘩",
            "i": "𝘪", "j": "𝘫", "k": "𝘬", "l": "𝘭", "m": "𝘮", "n": "𝘯", "o": "𝘰", "p": "𝘱",
            "q": "𝘲", "r": "𝘳", "s": "𝘴", "t": "𝘵", "u": "𝘶", "v": "𝘷", "w": "𝘸", "x": "𝘹",
            "y": "𝘺", "z": "𝘻",
            "A": "𝘈", "B": "𝘉", "C": "𝘊", "D": "𝘋", "E": "𝘌", "F": "𝘍", "G": "𝘎", "H": "𝘏",
            "I": "𝘐", "J": "𝘑", "K": "𝘒", "L": "𝘓", "M": "𝘔", "N": "𝘕", "O": "𝘖", "P": "𝘗",
            "Q": "𝘘", "R": "𝘙", "S": "𝘚", "T": "𝘛", "U": "𝘜", "V": "𝘝", "W": "𝘞", "X": "𝘟",
            "Y": "𝘠", "Z": "𝘡",
        },
        "monospace": {
            "a": "𝚊", "b": "𝚋", "c": "𝚌", "d": "𝚍", "e": "𝚎", "f": "𝚏", "g": "𝚐", "h": "𝚑",
            "i": "𝚒", "j": "𝚓", "k": "𝚔", "l": "𝚕", "m": "𝚖", "n": "𝚗", "o": "𝚘", "p": "𝚙",
            "q": "𝚚", "r": "𝚛", "s": "𝚜", "t": "𝚝", "u": "𝚞", "v": "𝚟", "w": "𝚠", "x": "𝚡",
            "y": "𝚢", "z": "𝚣",
            "A": "𝙰", "B": "𝙱", "C": "𝙲", "D": "𝙳", "E": "𝙴", "F": "𝙵", "G": "𝙶", "H": "𝙷",
            "I": "𝙸", "J": "𝙹", "K": "𝙺", "L": "𝙻", "M": "𝙼", "N": "𝙽", "O": "𝙾", "P": "𝙿",
            "Q": "𝚀", "R": "𝚁", "S": "𝚂", "T": "𝚃", "U": "𝚄", "V": "𝚅", "W": "𝚆", "X": "𝚇",
            "Y": "𝚈", "Z": "𝚉",
            "0": "𝟶", "1": "𝟷", "2": "𝟸", "3": "𝟹", "4": "𝟺", "5": "𝟻", "6": "𝟼", "7": "𝟽",
            "8": "𝟾", "9": "𝟿",
        },
    }

    POLICY_FLAGGED_WORDS = {
        "replica", "counterfeit", "fake", "copy", "first copy", "1st copy",
        "gun", "weapon", "ammo", "cbd", "tobacco", "vape", "nicotine",
        "prescription", "medical", "cashapp", "venmo", "wire transfer",
        "western union", "gift card", "crypto", "bitcoin",
    }

    @classmethod
    def spin(cls, spintax_text: str, rng: Optional[random.Random] = None) -> str:
        """Recursively resolves innermost Spintax patterns `{A|B|C}`."""
        r = rng or random.Random()
        pattern = re.compile(r"\{([^{}]+)\}")

        current = str(spintax_text or "")
        iterations = 0
        while "{" in current and "}" in current and iterations < 20:
            def _replace_match(match: re.Match) -> str:
                choices = match.group(1).split("|")
                return r.choice(choices)

            new_text = pattern.sub(_replace_match, current)
            if new_text == current:
                break
            current = new_text
            iterations += 1

        return current

    @classmethod
    def generate_variations(cls, spintax_text: str, count: int = 10) -> List[str]:
        """Generate N unique spun variations from a Spintax template."""
        results: Set[str] = set()
        max_attempts = count * 6
        attempts = 0

        while len(results) < count and attempts < max_attempts:
            spun = cls.spin(spintax_text).strip()
            if spun:
                results.add(spun)
            attempts += 1

        return sorted(results)

    @classmethod
    def available_font_styles(cls) -> List[str]:
        """Return list of available fancy font styles."""
        return list(cls.FONT_STYLES.keys())

    @classmethod
    def to_fancy_font(cls, text: str, style: str = "bold") -> str:
        """Convert standard text into fancy Unicode stylized characters."""
        mapping = cls.FONT_STYLES.get(style.lower(), cls.FONT_STYLES["bold"])
        return "".join(mapping.get(ch, ch) for ch in text)

    @classmethod
    def generate_hashtags(cls, title: str, category: str = "", limit: int = 10) -> List[str]:
        """Generate relevant Marketplace hashtags from title and category."""
        words = re.findall(r"\b[A-Za-z0-9]{3,}\b", f"{title} {category}")
        common_stops = {"the", "and", "for", "with", "this", "that", "sale", "new", "item"}
        keywords = [w.capitalize() for w in words if w.lower() not in common_stops]

        tags: List[str] = []
        # Add primary keywords as tags
        for kw in keywords:
            tag = f"#{kw}"
            if tag not in tags:
                tags.append(tag)

        # Add category generic tags
        cat_clean = re.sub(r"[^A-Za-z0-9]", "", category.title())
        if cat_clean and f"#{cat_clean}" not in tags:
            tags.append(f"#{cat_clean}")

        # General Marketplace viral tags
        general_tags = ["#MarketplaceFinds", "#FacebookMarketplace", "#BestDeals", "#ShopLocal"]
        for gt in general_tags:
            if gt not in tags and len(tags) < limit:
                tags.append(gt)

        return tags[:limit]

    @classmethod
    def analyze_listing_quality(cls, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate title, description, price, tags against Facebook Marketplace best practices."""
        score = 100
        flags: List[str] = []
        suggestions: List[str] = []

        title = str(payload.get("title") or "").strip()
        description = str(payload.get("description") or "").strip()
        price = str(payload.get("price") or "").strip()
        images = payload.get("images") or []

        # 1. Title checks
        if not title:
            score -= 40
            flags.append("Missing listing title.")
        elif len(title) < 10:
            score -= 15
            suggestions.append("Title is very short. Aim for 25-60 characters with clear product attributes.")
        elif len(title) > 95:
            score -= 10
            suggestions.append("Title is excessively long and may be truncated on mobile devices.")

        if title.isupper() and len(title) > 15:
            score -= 10
            suggestions.append("Avoid ALL CAPS titles as Facebook algorithms demote them as spammy.")

        # 2. Price checks
        if not price or price in ("0", "1", "123", "1234"):
            score -= 15
            suggestions.append("Prices like $0 or $123 trigger buyer distrust and Facebook spam filters.")

        # 3. Description checks
        if not description:
            score -= 30
            flags.append("Missing listing description.")
        elif len(description) < 40:
            score -= 15
            suggestions.append("Description is sparse. Include dimensions, condition, pickup/delivery details.")

        # 4. Images check
        if not images:
            score -= 35
            flags.append("No images attached.")
        elif len(images) == 1:
            score -= 5
            suggestions.append("Listings with 2-4 photos convert 45% better than single-photo listings.")

        # 5. Policy flagged terms
        full_text = f"{title} {description}".casefold()
        found_policy_flags = [word for word in cls.POLICY_FLAGGED_WORDS if word in full_text]
        if found_policy_flags:
            score -= 30
            flags.append(f"Potentially prohibited or high-risk terms detected: {', '.join(found_policy_flags)}")

        score = max(0, min(100, score))
        status = "Excellent" if score >= 85 else ("Good" if score >= 70 else ("Needs Improvement" if score >= 50 else "High Risk"))

        return {
            "score": score,
            "status": status,
            "flags": flags,
            "suggestions": suggestions,
        }
