import os
import math
from typing import Tuple

import numpy as np
from PIL import Image, ImageDraw
import imageio


WIDTH, HEIGHT = 720, 720
FPS = 30
DURATION_SECONDS = 2.4
TOTAL_FRAMES = int(FPS * DURATION_SECONDS)
OUTPUT_PATH = "/workspace/gorilla_jump.mp4"

BG_COLOR = (210, 235, 255)  # light sky
GROUND_COLOR = (90, 160, 95)  # green ground
GORILLA_COLOR = (40, 40, 40)  # dark silhouette
SHADOW_COLOR = (0, 0, 0, 70)  # translucent shadow


def clamp(x: float, a: float, b: float) -> float:
    return max(a, min(b, x))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def draw_ellipse_centered(draw: ImageDraw.ImageDraw, center: Tuple[float, float], size: Tuple[float, float], fill):
    cx, cy = center
    w, h = size
    bbox = [cx - w / 2.0, cy - h / 2.0, cx + w / 2.0, cy + h / 2.0]
    draw.ellipse(bbox, fill=fill)


def make_frame(u: float) -> Image.Image:
    # u in [0, 1]
    img = Image.new("RGBA", (WIDTH, HEIGHT), BG_COLOR + (255,))
    draw = ImageDraw.Draw(img, "RGBA")

    # Ground
    ground_y = int(HEIGHT * 0.82)
    draw.rectangle([0, ground_y, WIDTH, HEIGHT], fill=GROUND_COLOR + (255,))

    # Jump parabola: peak mid-air
    jump_height = HEIGHT * 0.24
    jump_parabola = -4.0 * (u - 0.5) ** 2 + 1.0  # 0 at ends, 1 at middle
    y_air_offset = -jump_height * max(0.0, jump_parabola)

    # Squash/stretch factors
    center_strength = math.sin(math.pi * u)  # 0 at ends, 1 at middle
    edge_strength = 1.0 - center_strength

    scale_y = 1.0 + 0.20 * edge_strength - 0.12 * center_strength
    scale_x = 1.0 - 0.10 * edge_strength + 0.08 * center_strength

    # Shadow (smaller and fainter when in air)
    shadow_scale = lerp(0.55, 1.0, edge_strength)
    shadow_alpha = int(lerp(40, 110, edge_strength))

    # Base pose
    cx = WIDTH * 0.5
    base_y = ground_y - HEIGHT * 0.06
    cy = base_y + y_air_offset

    # Draw shadow
    shadow_width = 260 * shadow_scale
    shadow_height = 28 * shadow_scale
    shadow_img = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow_img, "RGBA")
    draw_ellipse_centered(
        shadow_draw,
        (cx, ground_y - 8),
        (shadow_width, shadow_height),
        (0, 0, 0, shadow_alpha),
    )
    img = Image.alpha_composite(img, shadow_img)
    draw = ImageDraw.Draw(img, "RGBA")

    # Gorilla silhouette pieces (all move/scale together)
    body_width, body_height = 220 * scale_x, 260 * scale_y
    head_radius = 60 * ((scale_x + scale_y) * 0.5)

    # Body
    draw_ellipse_centered(draw, (cx, cy), (body_width, body_height), GORILLA_COLOR + (255,))

    # Head above body
    head_cy = cy - body_height * 0.58
    draw_ellipse_centered(draw, (cx, head_cy), (head_radius * 2, head_radius * 2), GORILLA_COLOR + (255,))

    # Arms rise a bit mid-air
    arm_rise = lerp(0.0, 46.0, center_strength)
    arm_radius = 44 * ((scale_x + scale_y) * 0.5)
    arm_offset_x = body_width * 0.64
    arm_y = cy - body_height * 0.08 - arm_rise

    draw_ellipse_centered(draw, (cx - arm_offset_x, arm_y), (arm_radius * 2, arm_radius * 2), GORILLA_COLOR + (255,))
    draw_ellipse_centered(draw, (cx + arm_offset_x, arm_y), (arm_radius * 2, arm_radius * 2), GORILLA_COLOR + (255,))

    # Legs
    leg_radius = 54 * ((scale_x + scale_y) * 0.5)
    leg_offset_x = body_width * 0.35
    leg_y = cy + body_height * 0.52
    draw_ellipse_centered(draw, (cx - leg_offset_x, leg_y), (leg_radius * 2.0, leg_radius * 1.6), GORILLA_COLOR + (255,))
    draw_ellipse_centered(draw, (cx + leg_offset_x, leg_y), (leg_radius * 2.0, leg_radius * 1.6), GORILLA_COLOR + (255,))

    return img.convert("RGB")


def main():
    frames = []
    for i in range(TOTAL_FRAMES):
        u = i / (TOTAL_FRAMES - 1)
        frame = make_frame(u)
        frames.append(np.array(frame))

    # Ensure output directory exists
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)

    writer = imageio.get_writer(
        OUTPUT_PATH,
        fps=FPS,
        codec="libx264",
        quality=8,
        format="FFMPEG",
        macro_block_size=None,
        ffmpeg_params=["-pix_fmt", "yuv420p"],
    )

    for frame in frames:
        writer.append_data(frame)
    writer.close()

    print(f"Wrote: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()