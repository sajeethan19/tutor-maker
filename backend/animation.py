import json
import os
import textwrap

from manim import (
    DOWN, UP, FadeIn, RoundedRectangle, Scene, Text, VGroup, config,
)

config.frame_width = 9
config.frame_height = 16
config.background_color = "#11121b"

TOPIC_CONTENT = {
    "choices": ("How many outfits?", ["3 shirts", "2 pairs of trousers"], "Choose one of each"),
    "multiply": ("Multiply the choices", ["3 shirts × 2 trousers", "= 6 possible outfits"], "Counting principle"),
    "factorials": ("Arrange four books", ["4 × 3 × 2 × 1 = 24", "4! = 24", "0! = 1"], "Factorials"),
}


def fitted(text: str, size: int, color: str, width: float = 7.2):
    label = Text(text, font_size=size, color=color, line_spacing=1.2)
    if label.width > width:
        label.scale_to_fit_width(width)
    return label


class LessonScene(Scene):
    def construct(self):
        scene = json.loads(os.environ["TUTOR_SCENE"])
        total = scene["frames"]
        if scene["topic"] in TOPIC_CONTENT:
            title, rows, footer = TOPIC_CONTENT[scene["topic"]]
        else:
            title, rows, footer = scene["title"], textwrap.wrap(scene["text"], width=40)[:9], "Lesson narration"

        accent = "#b4a0ff"
        header = fitted("TUTOR MAKER   /   LESSON 01", 26, accent).move_to(UP * 6.6)
        heading = fitted(title, 58, "#ffffff").move_to(UP * 4.5)
        subtitle = fitted(footer, 31, "#b7b4c8").move_to(DOWN * 6.3)
        cards = VGroup()
        for row in rows:
            color = accent if scene["topic"] != "custom" else "#f0ecff"
            label = fitted(row, 52 if scene["topic"] != "custom" else 32, color, 7)
            box = RoundedRectangle(
                width=7.7, height=1.42 if scene["topic"] != "custom" else 0.72,
                corner_radius=0.17, stroke_color="#454057", stroke_width=2,
                fill_color="#201c32", fill_opacity=1,
            )
            cards.add(VGroup(box, label))
        cards.arrange(DOWN, buff=0.22)
        self.add(header, heading, subtitle)
        remaining = total
        for index, card in enumerate(cards):
            slot = total * (index + 1) // len(cards) - total * index // len(cards)
            fade = min(18, slot // 2)
            if fade:
                self.play(FadeIn(card, shift=UP * 0.15), run_time=fade / 30)
            else:
                self.add(card)
            if slot > fade:
                self.wait((slot - fade) / 30)
            remaining -= slot
        if remaining > 0:
            self.wait(remaining / 30)
