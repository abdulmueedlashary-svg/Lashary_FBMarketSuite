"""Style settings shared by the image prompt and video renderer."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CreativeStyle:
    prompt: str
    background: str
    accent: str
    ink: str
    saturation: float = 1.0
    contrast: float = 1.0
    sketch: bool = False


DEFAULT_STYLE = CreativeStyle("", "#101722", "#FFAE72", "#FBF8F3")
CREATIVE_STYLES = {
    "maximalism": CreativeStyle("Dense layered composition, saturated colors and graphic patterns.", "#351448", "#FFD230", "#FFF3FC", 1.45, 1.1),
    "luxurious-photography": CreativeStyle("Editorial product photography, sculpted studio light, polished materials and deep shadows.", "#191713", "#EAC791", "#FFF6E5", 0.85, 1.2),
    "conceptual-sketch": CreativeStyle("Graphite contour drawing on textured paper with sparse annotations.", "#EBE4D1", "#8A3D2E", "#2B221B", sketch=True),
    "ethereal": CreativeStyle("Diffuse pastel light, softly lit haze and airy negative space.", "#232B4F", "#E8BFF7", "#F8F0FF", 0.72, 0.88),
    "bohemian": CreativeStyle("Earth pigments, woven textures, natural light and informal staging.", "#3B241C", "#F1AE70", "#FFF1D7", 1.15, 0.95),
    "victorian": CreativeStyle("Victorian editorial illustration, botanical detail and dark jewel tones.", "#263329", "#E4C982", "#FFF2DB", 0.76, 1.14),
    "cyberpunk": CreativeStyle("High-contrast neon magenta and cyan lighting in an industrial setting.", "#151230", "#66FCE7", "#FFF0FF", 1.6, 1.28),
    "wabi-sabi": CreativeStyle("Restrained composition with natural imperfections, muted clay and diffuse daylight.", "#DDD1BD", "#754830", "#2B261F", 0.5, 0.92),
}


def creative_style(key: str) -> CreativeStyle:
    if key in ("", "default"):
        return DEFAULT_STYLE
    try:
        return CREATIVE_STYLES[key]
    except KeyError as exc:
        raise ValueError("Unknown visual style.") from exc
