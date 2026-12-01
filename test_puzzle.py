from __future__ import annotations

import os
import random

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

from crop_dialog import AspectCropDialog, center_crop_to_aspect
from main import MainWindow
from puzzle_logic import EMPTY, PARKING_POS, SlidingPuzzleWithSlot


def _inversion_count(seq: list[int]) -> int:
    inv = 0
    for i in range(len(seq)):
        for j in range(i + 1, len(seq)):
            if seq[i] > seq[j]:
                inv += 1
    return inv


def test_shuffle_solvability_invariant_all_sizes() -> None:
    rng = random.Random(42)
    for rows, cols in [(3, 3), (4, 3), (5, 3), (5, 4), (6, 4)]:
        p = SlidingPuzzleWithSlot(rows=rows, cols=cols)
        for _ in range(25):
            p.shuffle(rng)
            assert p.empty_pos == PARKING_POS
            assert p.board[PARKING_POS] == EMPTY
            # Tile 0 must be at (0, 0) when parking slot is empty
            assert p.board[(0, 0)] == 0
            assert not p.is_solved()

            # Push tile 0 into parking slot (-1, 0); now blank is at (0, 0)
            p.slide_at((0, 0), record_history=False)
            tiles_row_major = [
                p.board[(r, c)]
                for r in range(rows)
                for c in range(cols)
                if (r, c) != (0, 0)
            ]
            # Since blank is at (0, 0) both now and right before final move in solved state,
            # permutation of remaining tiles MUST be even!
            assert _inversion_count(tiles_row_major) % 2 == 0


def test_multi_slide_and_undo() -> None:
    p = SlidingPuzzleWithSlot(rows=5, cols=3)
    # Slide whole column 0 up by clicking (3, 0): moves 4 tiles!
    mv = p.slide_at((3, 0))
    assert mv is not None
    assert len(mv.tiles_moved) == 4
    assert p.move_count == 4
    assert p.empty_pos == (3, 0)
    assert p.board[PARKING_POS] == 0

    # Undo restores solved state immediately
    undone = p.undo()
    assert undone is not None
    assert p.is_solved()
    assert p.move_count == 0


def test_gui_render_and_controls() -> None:
    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    win.resize(560, 820)
    win.show()
    app.processEvents()

    # Toggle numbers & themes
    win._btn_numbers.setChecked(True)
    for theme in ("Kem Cổ Điển", "Xanh Tuổi Thơ", "Hồng Kỷ Niệm", "Tối Hiện Đại"):
        win._on_theme_changed(theme)
    win._on_theme_changed("Kem Cổ Điển")
    win._btn_numbers.setChecked(False)
    app.processEvents()

    # Save rendered screenshot to scratch for visual inspection
    shot = win.grab()
    assert shot.width() > 0 and shot.height() > 0
    shot.save(
        r"C:\Users\dongnd\.gemini\antigravity\brain\64f64645-64da-4c27-ac32-ddf209f16543\scratch\ui_preview.png"
    )

    # Test crop dialog helper
    test_img = QImage(800, 600, QImage.Format.Format_ARGB32_Premultiplied)
    cropped = center_crop_to_aspect(test_img, 3, 5)
    assert cropped.width() * 5 == cropped.height() * 3

    dlg = AspectCropDialog(test_img, 3, 5)
    out = dlg.cropped_result()
    assert out.width() * 5 == out.height() * 3
    win.close()
