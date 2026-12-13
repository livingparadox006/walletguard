#!/usr/bin/env python3
"""
Create simple, clean images for the WalletGuard presentation.
"""
from PIL import Image, ImageDraw
import os

img_dir = "/home/living_paradox/walletguard/assets"
os.makedirs(img_dir, exist_ok=True)

# ── Color palette ──
DARK = (11, 15, 28)
PANEL = (22, 33, 54)
ACCENT = (124, 58, 237)
ACCENT2 = (236, 72, 153)
GREEN = (74, 222, 128)
RED = (248, 113, 113)
AMBER = (245, 158, 11)
WHITE = (255, 255, 255)

# ── 1. WalletGuard Logo ──
img = Image.new("RGBA", (600, 600), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
# Shield shape
d.polygon([(300, 60), (540, 180), (540, 420), (300, 540), (60, 420), (60, 180)], fill=ACCENT)
# Inner shield
d.polygon([(300, 120), (480, 220), (480, 380), (300, 480), (120, 380), (120, 220)], fill=PANEL)
# Lock icon in center
d.rectangle([220, 220, 380, 380], fill=GREEN)
d.rectangle([260, 180, 340, 220], fill=GREEN)  # shackle top
d.arc([260, 160, 340, 240], start=180, end=360, fill=GREEN, width=12)
d.rectangle([280, 300, 320, 340], fill=WHITE)  # keyhole
img.save(f"{img_dir}/logo.png")

# ── 2. Small accent square ──
img = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rectangle([20, 20, 180, 180], fill=ACCENT)
d.rectangle([40, 40, 160, 160], fill=DARK)
img.save(f"{img_dir}/accent.png")

# ── 3. Green success circle ──
img = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.ellipse([20, 20, 180, 180], fill=GREEN)
d.ellipse([60, 60, 140, 140], fill=WHITE)
img.save(f"{img_dir}/success.png")

# ── 4. Red alert circle ──
img = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.ellipse([20, 20, 180, 180], fill=RED)
d.ellipse([60, 60, 140, 140], fill=WHITE)
img.save(f"{img_dir}/alert.png")

# ── 5. Amber warning circle ──
img = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.ellipse([20, 20, 180, 180], fill=AMBER)
d.ellipse([60, 60, 140, 140], fill=WHITE)
img.save(f"{img_dir}/warning.png")

# ── 6. Dark background texture ──
img = Image.new("RGB", (1920, 1080), DARK)
d = ImageDraw.Draw(img)
# Subtle gradient
for i in range(1080):
    val = max(0, 28 - i // 40)
    d.line([(0, i), (1920, i)], fill=(11, 15, val))
img.save(f"{img_dir}/bg.png")

print("Images created in", img_dir)
for f in os.listdir(img_dir):
    print(f"  {f}")