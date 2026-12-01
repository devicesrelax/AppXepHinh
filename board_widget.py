from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from PySide6.QtCore import (
    QEasingCurve,
    QPointF,
    QRectF,
    Qt,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QImage,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import QSizePolicy, QWidget

from puzzle_logic import EMPTY, PARKING_POS, Pos, SlideMove, SlidingPuzzleWithSlot


@dataclass(frozen=True)
class BoardTheme:
    name: str
    tabletop_top: str
    tabletop_bottom: str
    plastic_main: str
    plastic_light: str
    plastic_dark: str
    recess_well: str
    ink_primary: str
    ink_secondary: str


THEMES: Dict[str, BoardTheme] = {
    "Kem Cổ Điển": BoardTheme(
        name="Kem Cổ Điển",
        tabletop_top="#0D5BD9",
        tabletop_bottom="#083B96",
        plastic_main="#EAE3CE",
        plastic_light="#FAF6EB",
        plastic_dark="#B8AF96",
        recess_well="#0942A6",
        ink_primary="#22201C",
        ink_secondary="#5A5345",
    ),
    "Xanh Tuổi Thơ": BoardTheme(
        name="Xanh Tuổi Thơ",
        tabletop_top="#1E293B",
        tabletop_bottom="#0F172A",
        plastic_main="#BFE6F7",
        plastic_light="#E3F5FE",
        plastic_dark="#7FB3CC",
        recess_well="#152033",
        ink_primary="#102A43",
        ink_secondary="#334E68",
    ),
    "Hồng Kỷ Niệm": BoardTheme(
        name="Hồng Kỷ Niệm",
        tabletop_top="#2D1B3D",
        tabletop_bottom="#1A1026",
        plastic_main="#FAD4DF",
        plastic_light="#FFF0F5",
        plastic_dark="#C996A5",
        recess_well="#231430",
        ink_primary="#3B1222",
        ink_secondary="#6E344B",
    ),
    "Tối Hiện Đại": BoardTheme(
        name="Tối Hiện Đại",
        tabletop_top="#111318",
        tabletop_bottom="#090A0D",
        plastic_main="#2B303B",
        plastic_light="#3E4554",
        plastic_dark="#181B22",
        recess_well="#0D0F14",
        ink_primary="#F1F5F9",
        ink_secondary="#94A3B8",
    ),
}


class RetroBoardWidget(QWidget):
    """
    Renders the retro plastic sliding puzzle frame:
    - Top-left title, move/time stats, and recessed 1x1 parking slot `(-1, 0)`.
    - Top-right reference sticker image (click/hold to peek full image overlay).
    - Main `rows x cols` recessed puzzle tray with beveled tiles & 60fps slide animation.
    """

    movePerformed = Signal(int)  # total move count
    puzzleSolved = Signal(int)   # total move count on completion

    def __init__(
        self,
        puzzle: SlidingPuzzleWithSlot,
        artwork: QImage,
        title: str = "七龙珠",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(390, 580)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self.puzzle = puzzle
        self._artwork = artwork
        self._title = title
        self._elapsed_sec = 0
        self._show_numbers = False
        self._peek_full = False
        self._theme: BoardTheme = THEMES["Kem Cổ Điển"]
        self._hover_pos: Optional[Pos] = None
        self._ref_rect = QRectF()

        # Sliced pixmap cache regenerated when artwork or grid changes
        self._tile_slices: Dict[int, QPixmap] = {}
        self._rebuild_slices()

        # Animation state: tile_id -> (from_pos, to_pos) with progress 0.0..1.0
        self._anim_map: Dict[int, Tuple[Pos, Pos]] = {}
        self._anim_progress: float = 1.0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(110)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim_tick)
        self._anim.finished.connect(self._on_anim_done)

    def set_theme(self, theme_name: str) -> None:
        if theme_name in THEMES:
            self._theme = THEMES[theme_name]
            self.update()

    def set_artwork(self, artwork: QImage, title: str) -> None:
        self._artwork = artwork
        self._title = title
        self._rebuild_slices()
        self.update()

    def set_puzzle(self, puzzle: SlidingPuzzleWithSlot, artwork: QImage, title: str) -> None:
        self._anim.stop()
        self._anim_map.clear()
        self._anim_progress = 1.0
        self.puzzle = puzzle
        self._artwork = artwork
        self._title = title
        self._rebuild_slices()
        self.update()

    def set_elapsed_seconds(self, seconds: int) -> None:
        self._elapsed_sec = seconds
        self.update()

    def set_show_numbers(self, show: bool) -> None:
        self._show_numbers = show
        self.update()

    def show_numbers(self) -> bool:
        return self._show_numbers

    def set_peek_full(self, peek: bool) -> None:
        self._peek_full = peek
        self.update()

    def _rebuild_slices(self) -> None:
        self._tile_slices.clear()
        if self._artwork.isNull():
            return
        rows, cols = self.puzzle.rows, self.puzzle.cols
        sw = self._artwork.width() / cols
        sh = self._artwork.height() / rows
        for r in range(rows):
            for c in range(cols):
                tid = r * cols + c
                sub = self._artwork.copy(
                    int(round(c * sw)),
                    int(round(r * sh)),
                    max(1, int(round(sw))),
                    max(1, int(round(sh))),
                )
                self._tile_slices[tid] = QPixmap.fromImage(sub)

    def trigger_move_animation(self, move: SlideMove, check_win: bool = True) -> None:
        self._anim.stop()
        self._anim_map = {tid: (fpos, tpos) for tid, fpos, tpos in move.tiles_moved}
        self._anim_progress = 0.0
        self._anim.start()
        self.movePerformed.emit(self.puzzle.move_count)
        if check_win and self.puzzle.is_solved():
            self.puzzleSolved.emit(self.puzzle.move_count)
        self.update()

    def _on_anim_tick(self, value: float) -> None:
        self._anim_progress = float(value)
        self.update()

    def _on_anim_done(self) -> None:
        self._anim_map.clear()
        self._anim_progress = 1.0
        self.update()

    # --- Layout Geometry ---
    def _compute_board_geometry(self) -> Tuple[QRectF, QPointF, float]:
        """
        Computes `(plastic_frame_rect, grid_origin_top_left, tile_size)`.
        Total vertical span inside the plastic frame = header_top (1.45 tiles) + parking row (1.0 tile)
        + main grid (`rows` tiles) + bottom border.
        """
        rows, cols = self.puzzle.rows, self.puzzle.cols
        margin_outer = 18.0
        avail_w = max(200.0, self.width() - 2 * margin_outer)
        avail_h = max(300.0, self.height() - 2 * margin_outer)

        # Express frame dimensions in multiples of `tile_size`:
        # Width  = side_pad * 2 + cols * tile_size  => (cols + 0.92) * tile_size
        # Height = top_title_band (1.35) + parking_row (1.08) + rows + bottom_pad (0.48)
        w_units = cols + 0.92
        h_units = rows + 2.91

        tile_size = min(avail_w / w_units, avail_h / h_units)
        frame_w = w_units * tile_size
        frame_h = h_units * tile_size

        fx = (self.width() - frame_w) / 2.0
        fy = (self.height() - frame_h) / 2.0
        frame_rect = QRectF(fx, fy, frame_w, frame_h)

        grid_x = fx + 0.46 * tile_size
        grid_y = fy + 2.43 * tile_size
        return frame_rect, QPointF(grid_x, grid_y), tile_size

    def _cell_rect(self, pos: Pos, grid_origin: QPointF, tile_size: float) -> QRectF:
        r, c = pos
        if r == -1 and c == 0:
            # Slightly separated above row 0 by plastic lip (0.06 * tile_size)
            return QRectF(
                grid_origin.x(),
                grid_origin.y() - tile_size * 1.05,
                tile_size,
                tile_size,
            )
        return QRectF(
            grid_origin.x() + c * tile_size,
            grid_origin.y() + r * tile_size,
            tile_size,
            tile_size,
        )

    def _pos_at_point(self, pt: QPointF) -> Optional[Pos]:
        _frame, origin, tsize = self._compute_board_geometry()
        for pos in self.puzzle.all_positions():
            if self._cell_rect(pos, origin, tsize).contains(pt):
                return pos
        return None

    # --- Painting ---
    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        # 1. Tabletop background gradient
        bg = QLinearGradient(0, 0, 0, self.height())
        bg.setColorAt(0.0, QColor(self._theme.tabletop_top))
        bg.setColorAt(1.0, QColor(self._theme.tabletop_bottom))
        p.fillRect(self.rect(), bg)

        frame_rect, origin, tsize = self._compute_board_geometry()
        rows, cols = self.puzzle.rows, self.puzzle.cols
        solved = self.puzzle.is_solved()

        # 2. Cast shadow beneath plastic frame
        shadow_rect = frame_rect.translated(-5.0, 8.0)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 95))
        p.drawRoundedRect(shadow_rect, 14.0, 14.0)

        # 3. Plastic body with subtle vertical sheen & 3D beveled rim
        body_grad = QLinearGradient(frame_rect.topLeft(), frame_rect.bottomRight())
        body_grad.setColorAt(0.0, QColor(self._theme.plastic_light))
        body_grad.setColorAt(0.25, QColor(self._theme.plastic_main))
        body_grad.setColorAt(1.0, QColor(self._theme.plastic_main).darker(106))
        p.setBrush(body_grad)
        p.setPen(QPen(QColor(self._theme.plastic_dark), 2.2))
        p.drawRoundedRect(frame_rect, 12.0, 12.0)

        # Inner highlight rim
        inner_rim = frame_rect.adjusted(2.5, 2.5, -2.5, -2.5)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 115), 1.4))
        p.drawRoundedRect(inner_rim, 10.0, 10.0)

        # 4. Top-Right Reference Picture Sticker (spans above cols 1..cols-1)
        ref_h = tsize * 2.02
        ref_w = ref_h * (cols / rows)
        max_ref_w = (cols - 0.92) * tsize
        if ref_w > max_ref_w:
            ref_w = max_ref_w
            ref_h = ref_w * (rows / cols)

        ref_right = origin.x() + cols * tsize
        ref_top = frame_rect.top() + tsize * 0.25
        self._ref_rect = QRectF(ref_right - ref_w, ref_top, ref_w, ref_h)

        # Recessed sticker frame
        p.setPen(QPen(QColor(self._theme.plastic_dark), 1.6))
        p.setBrush(QColor("#FFFFFF"))
        p.drawRect(self._ref_rect.adjusted(-2, -2, 2, 2))
        if not self._artwork.isNull():
            p.drawImage(self._ref_rect, self._artwork)

        # Subtle "Giữ để xem" badge when hovered over reference thumbnail
        # 5. Top-Left Printed Title & Stats (above the parking slot)
        left_zone_x = frame_rect.left() + tsize * 0.14
        left_zone_w = max(80.0, self._ref_rect.left() - left_zone_x - 8.0)
        title_rect = QRectF(left_zone_x, frame_rect.top() + tsize * 0.22, left_zone_w, tsize * 0.52)
        sub_rect = QRectF(left_zone_x, frame_rect.top() + tsize * 0.72, left_zone_w, tsize * 0.34)
        stat_rect = QRectF(left_zone_x, frame_rect.top() + tsize * 1.04, left_zone_w, tsize * 0.28)

        title_font = QFont("Segoe UI", max(10, int(tsize * 0.23)), QFont.Weight.Bold)
        p.setFont(title_font)
        p.setPen(QColor(self._theme.ink_primary))
        elided_title = p.fontMetrics().elidedText(
            self._title, Qt.TextElideMode.ElideRight, int(left_zone_w)
        )
        p.drawText(title_rect, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter, elided_title)

        sub_font = QFont("Segoe UI", max(8, int(tsize * 0.15)), QFont.Weight.DemiBold)
        p.setFont(sub_font)
        p.setPen(QColor(self._theme.ink_secondary))
        p.drawText(
            sub_rect,
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter,
            f"( {cols} × {rows} )",
        )

        mm, ss = divmod(self._elapsed_sec, 60)
        stat_font = QFont("Consolas", max(8, int(tsize * 0.13)), QFont.Weight.Bold)
        p.setFont(stat_font)
        p.drawText(
            stat_rect,
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter,
            f"Bước:{self.puzzle.move_count:3d} • {mm:02d}:{ss:02d}",
        )

        # 6. Recessed Cutout Wells (Parking Slot + Main Grid Tray)
        parking_rect = self._cell_rect(PARKING_POS, origin, tsize)
        tray_rect = QRectF(origin.x(), origin.y(), cols * tsize, rows * tsize)

        self._draw_recessed_well(p, parking_rect)
        self._draw_recessed_well(p, tray_rect)

        # Bridge channel connecting parking slot (-1, 0) and (0, 0) when tile slides through
        channel_rect = QRectF(
            origin.x() + 1.5,
            parking_rect.bottom() - 2.0,
            tsize - 3.0,
            origin.y() - parking_rect.bottom() + 4.0,
        )
        p.fillRect(channel_rect, QColor(self._theme.recess_well))

        # 7. Draw Tiles (static + animated)
        gap = 0.0 if (solved and not self._anim_map) else max(1.2, tsize * 0.016)
        for pos in self.puzzle.all_positions():
            tid = self.puzzle.board.get(pos, EMPTY)
            if tid == EMPTY:
                continue

            if tid in self._anim_map and self._anim_progress < 1.0:
                fpos, tpos = self._anim_map[tid]
                r1 = self._cell_rect(fpos, origin, tsize)
                r2 = self._cell_rect(tpos, origin, tsize)
                t = self._anim_progress
                cur_rect = QRectF(
                    r1.x() + (r2.x() - r1.x()) * t,
                    r1.y() + (r2.y() - r1.y()) * t,
                    tsize,
                    tsize,
                )
            else:
                cur_rect = self._cell_rect(pos, origin, tsize)

            self._draw_tile(p, tid, pos, cur_rect, gap, solved and not self._anim_map)

        # 8. Optional Peek Full Artwork Overlay (when holding click on reference thumbnail)
        if self._peek_full and not self._artwork.isNull():
            p.fillRect(tray_rect, QColor(0, 0, 0, 50))
            p.drawImage(tray_rect, self._artwork)
            p.setPen(QPen(QColor("#FFD54F"), 3.0))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRect(tray_rect)

        # 9. Golden glow border around completed puzzle
        if solved and not self._anim_map:
            p.setPen(QPen(QColor("#FFD54F"), 3.2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRect(tray_rect.adjusted(-1.5, -1.5, 1.5, 1.5))

    def _draw_recessed_well(self, p: QPainter, rect: QRectF) -> None:
        outer = rect.adjusted(-2.0, -2.0, 2.0, 2.0)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self._theme.recess_well))
        p.drawRect(outer)

        # Inner top/left cast shadow inside plastic cutout (gives genuine 3D depth like the photo)
        top_shadow = QLinearGradient(outer.topLeft(), QPointF(outer.left(), outer.top() + 11.0))
        top_shadow.setColorAt(0.0, QColor(0, 0, 0, 130))
        top_shadow.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.fillRect(QRectF(outer.left(), outer.top(), outer.width(), min(11.0, outer.height())), top_shadow)

        left_shadow = QLinearGradient(outer.topLeft(), QPointF(outer.left() + 9.0, outer.top()))
        left_shadow.setColorAt(0.0, QColor(0, 0, 0, 105))
        left_shadow.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.fillRect(QRectF(outer.left(), outer.top(), min(9.0, outer.width()), outer.height()), left_shadow)

        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(self._theme.plastic_dark).darker(120), 1.5))
        p.drawRect(outer)

    def _draw_tile(
        self,
        p: QPainter,
        tile_id: int,
        logical_pos: Pos,
        cell_rect: QRectF,
        gap: float,
        seamless_solved: bool,
    ) -> None:
        draw_r = cell_rect.adjusted(gap, gap, -gap, -gap)
        pix = self._tile_slices.get(tile_id)
        if pix is not None:
            p.drawPixmap(draw_r.toRect(), pix)
        else:
            p.fillRect(draw_r, QColor("#FFF8E1"))

        if seamless_solved:
            return

        # Subtle 3D plastic tile bevel
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 135), 1.2))
        p.drawLine(draw_r.topLeft(), draw_r.topRight())
        p.drawLine(draw_r.topLeft(), draw_r.bottomLeft())

        p.setPen(QPen(QColor(0, 0, 0, 120), 1.2))
        p.drawLine(draw_r.bottomLeft(), draw_r.bottomRight())
        p.drawLine(draw_r.topRight(), draw_r.bottomRight())

        # Hover highlight on slideable tile
        if self._hover_pos == logical_pos and self.puzzle.can_slide(logical_pos):
            p.fillRect(draw_r, QColor(255, 255, 255, 38))
            p.setPen(QPen(QColor("#FFF59D"), 1.8))
            p.drawRect(draw_r.adjusted(1, 1, -1, -1))

        # Optional number badge (1..N)
        if self._show_numbers:
            badge_s = max(18.0, cell_rect.width() * 0.25)
            badge_r = QRectF(draw_r.left() + 4, draw_r.top() + 4, badge_s, badge_s * 0.85)
            path = QPainterPath()
            path.addRoundedRect(badge_r, 4.0, 4.0)
            p.fillPath(path, QColor(0, 0, 0, 165))
            p.setPen(QColor("#FFFFFF"))
            p.setFont(QFont("Segoe UI", max(8, int(badge_s * 0.46)), QFont.Weight.Bold))
            p.drawText(badge_r, Qt.AlignmentFlag.AlignCenter, str(tile_id + 1))

    # --- Mouse Interaction ---
    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        pt = event.position()
        if self._ref_rect.contains(pt):
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            self.setToolTip("Nhấn giữ ảnh mẫu để soi toàn bộ tranh gốc")
            if self._hover_pos is not None:
                self._hover_pos = None
                self.update()
            return

        self.setToolTip("")
        pos = self._pos_at_point(pt)
        if pos != self._hover_pos:
            self._hover_pos = pos
            self.update()

        if pos is not None and self.puzzle.can_slide(pos):
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)

    def leaveEvent(self, _event) -> None:
        self._hover_pos = None
        self._peek_full = False
        self.update()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return
        pt = event.position()
        if self._ref_rect.contains(pt):
            self.set_peek_full(True)
            return

        pos = self._pos_at_point(pt)
        if pos is not None and self.puzzle.can_slide(pos):
            move = self.puzzle.slide_at(pos, record_history=True)
            if move is not None:
                self.trigger_move_animation(move)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._peek_full:
            self.set_peek_full(False)
