"""
Generate the 4th Part 5 vision class, `obstacle` (traffic cones and A-frame barriers), in the same
48x48 grayscale style as Part 2's generate_dataset.py (light background, dark shapes, mild sensor noise).
Owner: Jaime Florez (Part 2)

Usage (from the repo root):
    python data/vision/generate_obstacles.py
Writes data/vision/objects/obstacle_00.png ... obstacle_49.png (fixed seed, reproducible).
"""
import os
import random

import numpy as np
from PIL import Image, ImageDraw


def draw_cone(draw: ImageDraw.ImageDraw, size: tuple) -> None:
    w, h = size
    base_y = random.randint(h - 6, h - 3)
    cx = random.randint(w // 2 - 6, w // 2 + 6)
    cone_h = random.randint(26, 36)
    half_base = random.randint(9, 13)
    shade = random.randint(40, 90)
    # Base plate
    draw.rectangle([cx - half_base - 3, base_y - 2, cx + half_base + 3, base_y + 1], fill=shade - 20)
    # Cone body (triangle)
    draw.polygon([(cx, base_y - cone_h), (cx - half_base, base_y - 2), (cx + half_base, base_y - 2)], fill=shade)
    # Reflective stripes
    for frac in (0.35, 0.65):
        y = int(base_y - cone_h * frac)
        half = int(half_base * frac) + 1
        draw.rectangle([cx - half, y - 1, cx + half, y + 1], fill=random.randint(215, 245))


def draw_barrier(draw: ImageDraw.ImageDraw, size: tuple) -> None:
    w, h = size
    x0 = random.randint(3, 8)
    x1 = random.randint(w - 9, w - 4)
    top = random.randint(14, 22)
    bar_h = random.randint(6, 9)
    leg_bottom = random.randint(h - 4, h - 2)
    shade = random.randint(30, 70)
    # Legs (A-frame)
    for lx in (x0 + 3, x1 - 3):
        draw.line([(lx, top), (lx - 4, leg_bottom)], fill=shade, width=2)
        draw.line([(lx, top), (lx + 4, leg_bottom)], fill=shade, width=2)
    # Striped warning bar
    draw.rectangle([x0, top, x1, top + bar_h], fill=shade)
    stripe_w = random.randint(4, 6)
    for sx in range(x0 + 2, x1 - 2, stripe_w * 2):
        draw.polygon([(sx, top + bar_h), (sx + stripe_w, top), (sx + 2 * stripe_w, top), (sx + stripe_w, top + bar_h)],
                     fill=random.randint(200, 240))


def create_obstacle_images(base_dir: str = "data/vision/objects", n: int = 50, img_size=(48, 48), seed: int = 4505) -> None:
    random.seed(seed)
    np.random.seed(seed)
    os.makedirs(base_dir, exist_ok=True)
    for i in range(n):
        img = Image.new("L", img_size, color=random.randint(235, 255))
        draw = ImageDraw.Draw(img)
        (draw_cone if i % 2 == 0 else draw_barrier)(draw, img_size)
        arr = np.array(img, dtype=np.int16)
        arr = np.clip(arr + np.random.normal(0, 4, arr.shape).astype(np.int16), 0, 255).astype(np.uint8)
        Image.fromarray(arr).save(os.path.join(base_dir, f"obstacle_{i:02d}.png"))


if __name__ == "__main__":
    create_obstacle_images()
    print("Wrote 50 obstacle images to data/vision/objects/")
