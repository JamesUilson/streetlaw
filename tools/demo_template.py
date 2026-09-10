# -*- coding: utf-8 -*-
"""Namunaviy sertifikat shabloni yaratadi (test uchun): data/templates/demo.png"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageDraw  # noqa: E402
from config import TEMPLATES_DIR  # noqa: E402
from render import load_font  # noqa: E402

W, H = 2000, 1414


def build():
    img = Image.new("RGB", (W, H), "#FBFAF7")
    d = ImageDraw.Draw(img)
    for i in range(260):
        t = i / 260
        d.line([(0, i), (W, i)], fill=(int(20 + 20 * t), int(45 + 40 * t), int(90 + 40 * t)))
    d.rectangle([50, 50, W - 50, H - 50], outline="#C8A44D", width=8)
    d.rectangle([72, 72, W - 72, H - 72], outline="#C8A44D", width=2)
    d.text((W // 2, 150), "ANTI-NARKO YOSHLAR FRONT OFISI",
           font=load_font("DejaVuSans-Bold.ttf", 46), fill="#FFFFFF", anchor="mm")
    d.text((W // 2, 380), "SERTIFIKAT", font=load_font("DejaVuSerif-Bold.ttf", 130),
           fill="#12305A", anchor="mm")
    d.text((W // 2, 470), "ushbu sertifikat quyidagi shaxsga berildi",
           font=load_font("DejaVuSans.ttf", 40), fill="#6B7280", anchor="mm")
    d.line([(W * 0.22, 830), (W * 0.78, 830)], fill="#C8A44D", width=3)
    d.text((W // 2, 900), "dasturda faol ishtirok etgani uchun",
           font=load_font("DejaVuSans.ttf", 38), fill="#6B7280", anchor="mm")
    d.line([(W * 0.10, 1180), (W * 0.34, 1180)], fill="#9CA3AF", width=2)
    d.text((W * 0.22, 1215), "Imzo", font=load_font("DejaVuSans.ttf", 30),
           fill="#9CA3AF", anchor="mm")
    path = os.path.join(TEMPLATES_DIR, "demo.png")
    img.save(path)
    print(path, img.size)
    return path


if __name__ == "__main__":
    build()
