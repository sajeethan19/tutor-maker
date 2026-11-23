"""Portrait Manim lesson for the matching four-paragraph narration."""
import json
import os

from manim import DOWN, UP, FadeIn, RoundedRectangle, Scene, Text, VGroup

ACCENT = "#C0A9FF"
MINT = "#82E8C2"
RED = "#FF9AA8"
WHITE = "#F5F3FF"

SCENES = {
    1: ("Two laptops, one ID", [
        (0.08, "Laptop A    Note ID: 42", WHITE),
        (0.32, "Laptop B    Note ID: 42", WHITE),
        (0.62, "Sync conflict: same ID", RED),
    ]),
    2: ("Read a UUID", [
        (0.08, "Universally unique identifier", MINT),
        (0.34, "550e8400-e29b-41d4-\na716-446655440000", WHITE),
        (0.62, "32 hex digits = 128 bits", WHITE),
        (0.79, "4 in 41d4 = version 4", ACCENT),
    ]),
    3: ("How rare is a match?", [
        (0.06, "122 random bits", MINT),
        (0.27, "5.3 x 10^36 possible IDs", WHITE),
        (0.56, "After 1 billion random IDs", WHITE),
        (0.76, "About 1 in 10 quintillion", ACCENT),
    ]),
    4: ("Sync without a counter", [
        (0.05, "Laptop A: 550e8400...", MINT),
        (0.17, "Laptop B: 11ee83ad...", MINT),
        (0.38, "Enforce uniqueness in the database", WHITE),
        (0.65, "UUIDv7 starts with a timestamp", ACCENT),
    ]),
}


def fitted_text(value, size, width, color, **options):
    label = Text(value, font_size=size, color=color, **options)
    if label.width > width:
        label.scale_to_fit_width(width)
    return label


class LessonScene(Scene):
    def construct(self):
        scene = json.loads(os.environ["TUTOR_SCENE"])
        title, cues = SCENES[scene["id"]]
        duration = scene["frames"] / 30
        width = self.camera.frame_width
        height = self.camera.frame_height
        self.camera.background_color = "#11121B"

        header = fitted_text("UUIDs  /  " + str(scene["id"]), 25, width * 0.75, ACCENT)
        heading = fitted_text(title, 52, width * 0.88, WHITE)
        self.add(header.move_to(UP * height * 0.41), heading.move_to(UP * height * 0.29))

        cards = VGroup()
        for _, value, color in cues:
            options = {"t2c": {"[14:15]": ACCENT}} if value.startswith("550e8400-") else {}
            label = fitted_text(value, 38, width * 0.76, color, **options)
            card = RoundedRectangle(
                width=width * 0.87,
                height=max(height * 0.086, label.height + 0.35),
                corner_radius=0.16,
                stroke_color="#504463",
                fill_color="#211B31",
                fill_opacity=1,
            )
            cards.add(VGroup(card, label))
        cards.arrange(DOWN, buff=height * 0.023).move_to(DOWN * height * 0.055)

        elapsed = 0.0
        for (fraction, _, _), card in zip(cues, cards, strict=True):
            target = duration * fraction
            if target - elapsed >= 1 / 30:
                self.wait(target - elapsed)
                elapsed = target
            fade = min(0.35, duration * 0.06)
            if fade >= 1 / 30:
                self.play(FadeIn(card, shift=UP * 0.12), run_time=fade)
                elapsed += fade
            else:
                self.add(card)
        if duration - elapsed >= 1 / 30:
            self.wait(duration - elapsed)
