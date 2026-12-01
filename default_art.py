from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import List, Tuple

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
    QRadialGradient,
)


def resource_path(relative: str) -> Path:
    """Returns path to bundled resource (supports both dev mode and PyInstaller .exe)."""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return Path(base) / relative
    return Path(__file__).resolve().parent / relative


def get_builtin_presets() -> List[Tuple[str, QImage]]:
    """Returns built-in nostalgic artworks (title, high-res 600x1000 QImage)."""
    presets: List[Tuple[str, QImage]] = []

    retro_photo = resource_path("assets/ngoc_rong_goc.png")
    if retro_photo.exists():
        img = QImage(str(retro_photo))
        if not img.isNull():
            presets.append(("七龙珠 (7) - Ảnh Gốc", img))

    presets.append(("Ngọc Rồng Tuổi Thơ", _draw_dragon_ball_hd()))
    presets.append(("Hoàng Hôn Trên Biển", _draw_sunset_sailboat()))
    presets.append(("Du Hành Vũ Trụ", _draw_space_cat()))
    return presets


def _draw_dragon_ball_hd(w: int = 600, h: int = 1000) -> QImage:
    """Crisp vector-style homage to the 7-star Dragon Ball card."""
    img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    # Vibrant sunburst background
    bg = QLinearGradient(0, 0, 0, h)
    bg.setColorAt(0.0, QColor("#FF6B1A"))
    bg.setColorAt(0.48, QColor("#FFD426"))
    bg.setColorAt(1.0, QColor("#FFF066"))
    p.fillRect(0, 0, w, h, bg)

    # Comic burst rays around top half
    cx, cy = w * 0.5, h * 0.34
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(255, 255, 190, 120))
    for i in range(16):
        ang1 = (i * 22.5) * math.pi / 180.0
        ang2 = (i * 22.5 + 10.0) * math.pi / 180.0
        poly = QPolygonF(
            [
                QPointF(cx, cy),
                QPointF(cx + math.cos(ang1) * 700, cy + math.sin(ang1) * 700),
                QPointF(cx + math.cos(ang2) * 700, cy + math.sin(ang2) * 700),
            ]
        )
        p.drawPolygon(poly)

    # Fluffy golden Nimbus clouds
    p.setBrush(QColor("#FFF9C4"))
    p.setPen(QPen(QColor("#E68A00"), 4))
    for ox, oy, rw, rh in [(110, 520, 170, 70), (470, 490, 180, 75), (140, 880, 210, 80)]:
        p.drawEllipse(QPointF(ox, oy), rw * 0.5, rh * 0.5)
        p.drawEllipse(QPointF(ox - 45, oy + 10), rw * 0.35, rh * 0.38)
        p.drawEllipse(QPointF(ox + 50, oy + 8), rw * 0.35, rh * 0.38)

    # Giant glowing 7-Star Crystal Sphere at bottom center
    bx, by, br = w * 0.50, h * 0.70, 195
    ball_grad = QRadialGradient(QPointF(bx - 55, by - 65), br * 1.35)
    ball_grad.setColorAt(0.0, QColor("#FFF59D"))
    ball_grad.setColorAt(0.28, QColor("#FFB300"))
    ball_grad.setColorAt(0.78, QColor("#F57C00"))
    ball_grad.setColorAt(1.0, QColor("#BF360C"))
    p.setBrush(ball_grad)
    p.setPen(QPen(QColor("#5D1900"), 7))
    p.drawEllipse(QPointF(bx, by), br, br)

    # 7 Red Stars inside the Dragon Ball
    star_offsets = [
        (0, 0),
        (0, -95),
        (82, -47),
        (82, 47),
        (0, 95),
        (-82, 47),
        (-82, -47),
    ]
    p.setBrush(QColor("#D50000"))
    p.setPen(QPen(QColor("#7F0000"), 2.5))
    for sx, sy in star_offsets:
        _draw_star(p, bx + sx, by + sy, 26, 11)

    # Gloss highlight on sphere
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(255, 255, 255, 140))
    p.save()
    p.translate(bx - 75, by - 85)
    p.rotate(-32)
    p.drawEllipse(QRectF(-55, -26, 110, 52))
    p.restore()

    # Hero martial artist silhouette & spiky hair at top
    # Spiky black hair
    hair = QPainterPath()
    hx, hy = w * 0.50, h * 0.25
    spikes = [
        (-40, 20), (-155, -15), (-85, -35), (-170, -95), (-65, -75),
        (-95, -155), (-15, -95), (25, -165), (55, -85), (150, -120),
        (85, -50), (165, -25), (70, 15),
    ]
    hair.moveTo(hx + spikes[0][0], hy + spikes[0][1])
    for sx, sy in spikes[1:]:
        hair.lineTo(hx + sx, hy + sy)
    hair.closeSubpath()
    p.setBrush(QColor("#1A1A1A"))
    p.setPen(QPen(QColor("#000000"), 5))
    p.drawPath(hair)

    # Cheerful cartoon face & martial arts gi
    p.setBrush(QColor("#FFCC99"))
    p.setPen(QPen(QColor("#2D1606"), 5))
    p.drawRoundedRect(QRectF(hx - 72, hy - 35, 144, 128), 46, 46)

    # Eyes & grin
    p.setBrush(QColor("#111111"))
    p.drawEllipse(QPointF(hx - 28, hy + 18), 10, 14)
    p.drawEllipse(QPointF(hx + 28, hy + 18), 10, 14)
    p.setBrush(QColor("#FFFFFF"))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(QPointF(hx - 31, hy + 13), 4, 5)
    p.drawEllipse(QPointF(hx + 25, hy + 13), 4, 5)

    p.setBrush(QColor("#E53935"))
    p.setPen(QPen(QColor("#2D1606"), 4))
    p.drawPie(QRectF(hx - 26, hy + 36, 52, 38), 180 * 16, 180 * 16)

    # Martial arts tunic & blue sash
    p.setBrush(QColor("#FF5722"))
    p.setPen(QPen(QColor("#2D1606"), 5))
    p.drawRoundedRect(QRectF(hx - 95, hy + 88, 190, 130), 28, 28)
    p.setBrush(QColor("#1E88E5"))
    p.drawRect(QRectF(hx - 95, hy + 175, 190, 26))

    # Retro stamp badge in bottom-right corner
    p.setBrush(QColor("#FFF176"))
    p.setPen(QPen(QColor("#D32F2F"), 5))
    p.drawRoundedRect(QRectF(w - 130, h - 165, 100, 135), 10, 10)
    font = QFont("Segoe UI", 26, QFont.Weight.Bold)
    p.setFont(font)
    p.setPen(QColor("#D32F2F"))
    p.drawText(QRectF(w - 130, h - 165, 100, 135), Qt.AlignmentFlag.AlignCenter, "7★\n七星")

    p.end()
    return img


def _draw_sunset_sailboat(w: int = 600, h: int = 1000) -> QImage:
    img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    sky = QLinearGradient(0, 0, 0, h * 0.62)
    sky.setColorAt(0.0, QColor("#1A237E"))
    sky.setColorAt(0.45, QColor("#AD1457"))
    sky.setColorAt(0.80, QColor("#FF7043"))
    sky.setColorAt(1.0, QColor("#FFD54F"))
    p.fillRect(QRectF(0, 0, w, h * 0.62), sky)

    # Glowing sun
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#FFF59D"))
    p.drawEllipse(QPointF(w * 0.5, h * 0.46), 115, 115)

    # Layered islands
    for color, pts in [
        ("#4A148C", [(0, 620), (140, 490), (290, 575), (460, 470), (600, 590), (600, 620)]),
        ("#311B92", [(0, 620), (95, 540), (220, 620)]),
        ("#283593", [(360, 620), (495, 520), (600, 620)]),
    ]:
        p.setBrush(QColor(color))
        p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in pts]))

    # Ocean reflection
    sea = QLinearGradient(0, h * 0.62, 0, h)
    sea.setColorAt(0.0, QColor("#FF8A65"))
    sea.setColorAt(0.35, QColor("#283593"))
    sea.setColorAt(1.0, QColor("#0D1B2A"))
    p.fillRect(QRectF(0, h * 0.62, w, h * 0.38), sea)

    p.setBrush(QColor(255, 236, 179, 160))
    for i in range(9):
        ry = h * 0.65 + i * 36
        rw = 180 - i * 15
        p.drawRoundedRect(QRectF(w * 0.5 - rw / 2, ry, rw, 12), 6, 6)

    # Sailboat
    p.setBrush(QColor("#FFF8E1"))
    p.setPen(QPen(QColor("#3E2723"), 4))
    p.drawPolygon(QPolygonF([QPointF(285, 360), QPointF(285, 675), QPointF(155, 655)]))
    p.setBrush(QColor("#FFE082"))
    p.drawPolygon(QPolygonF([QPointF(298, 405), QPointF(298, 675), QPointF(425, 665)]))
    p.setBrush(QColor("#4E342E"))
    p.drawPolygon(QPolygonF([QPointF(135, 685), QPointF(445, 685), QPointF(395, 735), QPointF(185, 735)]))

    p.end()
    return img


def _draw_space_cat(w: int = 600, h: int = 1000) -> QImage:
    img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    bg = QLinearGradient(0, 0, w, h)
    bg.setColorAt(0.0, QColor("#0B1026"))
    bg.setColorAt(0.5, QColor("#1B2A59"))
    bg.setColorAt(1.0, QColor("#3A1C71"))
    p.fillRect(0, 0, w, h, bg)

    # Stars & ringed planet
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#FFFFFF"))
    for i in range(45):
        sx = (i * 137) % w
        sy = (i * 251) % h
        r = 2 + (i % 4)
        p.drawEllipse(QPointF(sx, sy), r, r)

    # Ringed planet top-left
    p.save()
    p.translate(155, 205)
    p.rotate(-22)
    p.setPen(QPen(QColor("#80DEEA"), 12))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(QPointF(0, 0), 125, 36)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#26C6DA"))
    p.drawEllipse(QPointF(0, 0), 68, 68)
    p.restore()

    # Cute astronaut cat in center-bottom
    cx, cy = w * 0.52, h * 0.58
    # Helmet glass
    p.setBrush(QColor(224, 247, 250, 75))
    p.setPen(QPen(QColor("#B2EBF2"), 8))
    p.drawEllipse(QPointF(cx, cy - 30), 165, 165)

    # Cat ears & head
    p.setBrush(QColor("#FFB74D"))
    p.setPen(QPen(QColor("#4E342E"), 5))
    p.drawPolygon(QPolygonF([QPointF(cx - 105, cy - 85), QPointF(cx - 75, cy - 165), QPointF(cx - 20, cy - 115)]))
    p.drawPolygon(QPolygonF([QPointF(cx + 105, cy - 85), QPointF(cx + 75, cy - 165), QPointF(cx + 20, cy - 115)]))
    p.drawEllipse(QPointF(cx, cy - 25), 110, 98)

    # Big sparkly eyes
    p.setBrush(QColor("#212121"))
    p.drawEllipse(QPointF(cx - 42, cy - 30), 18, 20)
    p.drawEllipse(QPointF(cx + 42, cy - 30), 18, 20)
    p.setBrush(QColor("#FFFFFF"))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(QPointF(cx - 47, cy - 36), 6, 6)
    p.drawEllipse(QPointF(cx + 37, cy - 36), 6, 6)

    # Spacesuit
    p.setBrush(QColor("#ECEFF1"))
    p.setPen(QPen(QColor("#37474F"), 6))
    p.drawRoundedRect(QRectF(cx - 125, cy + 125, 250, 230), 45, 45)
    p.setBrush(QColor("#FF5252"))
    p.drawRoundedRect(QRectF(cx - 55, cy + 175, 110, 75), 14, 14)

    p.end()
    return img


def _draw_star(p: QPainter, cx: float, cy: float, r_outer: float, r_inner: float) -> None:
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        r = r_outer if i % 2 == 0 else r_inner
        pts.append(QPointF(cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    p.drawPolygon(QPolygonF(pts))
