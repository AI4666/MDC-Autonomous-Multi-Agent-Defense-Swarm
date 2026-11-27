import os
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

def create_synthetic_images(base_dir="data/vision/objects", n_per_class=50, img_size=(48, 48), seed=42):
    random.seed(seed)
    np.random.seed(seed)
    os.makedirs(base_dir, exist_ok=True)

    # 1. Generate Packages (boxes, shipping cartons with tape/labels)
    for i in range(n_per_class):
        img = Image.new("L", img_size, color=random.randint(235, 255))
        draw = ImageDraw.Draw(img)

        # Box dimensions and placement
        w = random.randint(22, 34)
        h = random.randint(18, 30)
        x0 = random.randint(4, img_size[0] - w - 4)
        y0 = random.randint(img_size[1] - h - 10, img_size[1] - h - 3)
        x1 = x0 + w
        y1 = y0 + h

        # Box body fill and outline
        box_shade = random.randint(130, 180)
        border_shade = random.randint(30, 70)
        draw.rectangle([x0, y0, x1, y1], fill=box_shade, outline=border_shade, width=2)

        # Cardboard tape or center seam
        tape_shade = random.randint(80, 120)
        tape_w = random.randint(2, 4)
        cx = (x0 + x1) // 2
        draw.rectangle([cx - tape_w//2, y0, cx + tape_w//2, y1], fill=tape_shade)

        # Horizontal tape or shipping label
        if random.random() > 0.3:
            cy = (y0 + y1) // 2
            draw.rectangle([x0, cy - 1, x1, cy + 1], fill=tape_shade)
        # Shipping label sticker
        lx = random.randint(x0 + 3, x1 - 10)
        ly = random.randint(y0 + 3, y1 - 8)
        draw.rectangle([lx, ly, lx + 6, ly + 5], fill=random.randint(240, 255), outline=border_shade)

        # Subtle noise
        arr = np.array(img, dtype=np.int16)
        noise = np.random.normal(0, 4, arr.shape).astype(np.int16)
        arr = np.clip(arr + noise, 0, 255).astype(np.uint8)
        final_img = Image.fromarray(arr)

        filename = os.path.join(base_dir, f"package_{i:02d}.png")
        final_img.save(filename)

    # 2. Generate People (pedestrians, standing/walking silhouette)
    for i in range(n_per_class):
        img = Image.new("L", img_size, color=random.randint(235, 255))
        draw = ImageDraw.Draw(img)

        cx = random.randint(img_size[0]//2 - 6, img_size[0]//2 + 6)
        person_h = random.randint(32, 42)
        bottom_y = random.randint(img_size[1] - 5, img_size[1] - 2)
        top_y = bottom_y - person_h

        shade = random.randint(20, 60)

        # Head (circle)
        head_r = random.randint(3, 5)
        head_cy = top_y + head_r + 1
        draw.ellipse([cx - head_r, head_cy - head_r, cx + head_r, head_cy + head_r], fill=shade)

        # Torso (trapezoid / rectangle)
        torso_top = head_cy + head_r + 1
        torso_len = random.randint(12, 16)
        torso_bottom = torso_top + torso_len
        torso_half_w = random.randint(4, 6)
        draw.rectangle([cx - torso_half_w, torso_top, cx + torso_half_w, torso_bottom], fill=shade)

        # Arms
        arm_w = random.randint(2, 3)
        draw.rectangle([cx - torso_half_w - arm_w, torso_top + 2, cx - torso_half_w, torso_bottom], fill=shade)
        draw.rectangle([cx + torso_half_w, torso_top + 2, cx + torso_half_w + arm_w, torso_bottom], fill=shade)

        # Legs (two legs standing or walking)
        leg_w = random.randint(2, 3)
        leg_bottom = bottom_y
        stride = random.randint(1, 5)
        # Left leg
        draw.rectangle([cx - stride - leg_w, torso_bottom, cx - stride, leg_bottom], fill=shade)
        # Right leg
        draw.rectangle([cx + stride, torso_bottom, cx + stride + leg_w, leg_bottom], fill=shade)

        # Subtle sensor noise
        arr = np.array(img, dtype=np.int16)
        noise = np.random.normal(0, 4, arr.shape).astype(np.int16)
        arr = np.clip(arr + noise, 0, 255).astype(np.uint8)
        final_img = Image.fromarray(arr)

        filename = os.path.join(base_dir, f"person_{i:02d}.png")
        final_img.save(filename)

    # 3. Generate Doors (tall rectangular doorway, doorframe, doorknob)
    for i in range(n_per_class):
        img = Image.new("L", img_size, color=random.randint(235, 255))
        draw = ImageDraw.Draw(img)

        # Door frame dimensions (tall and vertical)
        w = random.randint(18, 26)
        h = random.randint(34, 42)
        x0 = random.randint(img_size[0]//2 - w//2 - 4, img_size[0]//2 - w//2 + 4)
        y0 = random.randint(img_size[1] - h - 4, img_size[1] - h - 1)
        x1 = x0 + w
        y1 = y0 + h

        frame_shade = random.randint(30, 60)
        panel_shade = random.randint(150, 200)

        # Outer door frame
        draw.rectangle([x0, y0, x1, y1], fill=frame_shade)

        # Inner door panel
        fw = random.randint(2, 3)
        draw.rectangle([x0 + fw, y0 + fw, x1 - fw, y1], fill=panel_shade)

        # Upper and lower recessed panel decorations
        if random.random() > 0.3:
            p_gap = 2
            panel_mid = (y0 + y1) // 2
            draw.rectangle([x0 + fw + 2, y0 + fw + 2, x1 - fw - 2, panel_mid - 2], outline=frame_shade, width=1)
            draw.rectangle([x0 + fw + 2, panel_mid + 2, x1 - fw - 2, y1 - 2], outline=frame_shade, width=1)

        # Doorknob / handle (small dark circle/ellipse on left or right)
        side_left = random.choice([True, False])
        knob_r = random.randint(1, 2)
        knob_y = (y0 + y1) // 2 + random.randint(0, 4)
        if side_left:
            knob_x = x0 + fw + random.randint(2, 3)
        else:
            knob_x = x1 - fw - random.randint(2, 3)
        draw.ellipse([knob_x - knob_r, knob_y - knob_r, knob_x + knob_r, knob_y + knob_r], fill=random.randint(10, 40))

        # Ground threshold
        draw.line([x0 - 4, y1, x1 + 4, y1], fill=frame_shade, width=2)

        # Subtle sensor noise
        arr = np.array(img, dtype=np.int16)
        noise = np.random.normal(0, 4, arr.shape).astype(np.int16)
        arr = np.clip(arr + noise, 0, 255).astype(np.uint8)
        final_img = Image.fromarray(arr)

        filename = os.path.join(base_dir, f"door_{i:02d}.png")
        final_img.save(filename)

    print(f"Generated {n_per_class * 3} synthetic images in {base_dir}")

if __name__ == "__main__":
    create_synthetic_images()
