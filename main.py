from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import (
    QAction,
    QDragEnterEvent,
    QDropEvent,
    QGuiApplication,
    QIcon,
    QImage,
    QKeyEvent,
    QKeySequence,
    QPainter,
    QPixmap,
    QColor,
)
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from board_widget import THEMES, RetroBoardWidget
from crop_dialog import AspectCropDialog, center_crop_to_aspect
from default_art import get_builtin_presets
from puzzle_logic import SlidingPuzzleWithSlot
from sound_fx import SoundFX

GRID_OPTIONS: List[Tuple[str, int, int]] = [
    ("3×5 (Chuẩn)", 5, 3),
    ("3×3 (Dễ)", 3, 3),
    ("3×4 (Vừa)", 4, 3),
    ("4×5 (Khó)", 5, 4),
    ("4×6 (Siêu khó)", 6, 4),
]

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".gif"}


def _settings_path() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home())
    folder = Path(base) / "AppXepHinh"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "settings.json"


def _make_app_icon(artwork: QImage) -> QIcon:
    pix = QPixmap(64, 64)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setBrush(QColor("#EAE3CE"))
    p.setPen(QColor("#8D8468"))
    p.drawRoundedRect(4, 4, 56, 56, 10, 10)
    if not artwork.isNull():
        p.drawImage(10, 10, artwork.scaled(44, 44, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation).copy(0, 0, 44, 44))
    p.end()
    return QIcon(pix)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Xếp Hình Trượt Tuổi Thơ")
        self.resize(560, 820)
        self.setAcceptDrops(True)

        self._config = self._load_config()
        self._sfx = SoundFX(enabled=self._config.get("sound", True))

        # Load built-in presets
        self._presets: List[Tuple[str, QImage]] = get_builtin_presets()
        self._raw_source_image: QImage = self._presets[0][1]
        self._current_title: str = self._presets[0][0]

        rows = int(self._config.get("rows", 5))
        cols = int(self._config.get("cols", 3))
        self._puzzle = SlidingPuzzleWithSlot(rows=rows, cols=cols)
        cropped = center_crop_to_aspect(self._raw_source_image, cols, rows)

        self.setWindowIcon(_make_app_icon(cropped))

        # Timer state
        self._elapsed_sec = 0
        self._timer_running = False
        self._game_timer = QTimer(self)
        self._game_timer.setInterval(1000)
        self._game_timer.timeout.connect(self._on_second_tick)

        # Build UI
        central = QWidget(self)
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        toolbar_frame = self._build_control_bar()
        root.addWidget(toolbar_frame)

        self._board = RetroBoardWidget(self._puzzle, cropped, self._current_title, self)
        self._board.set_theme(self._config.get("theme", "Kem Cổ Điển"))
        self._board.movePerformed.connect(self._on_move_performed)
        self._board.puzzleSolved.connect(self._on_puzzle_solved)
        root.addWidget(self._board, 1)

        footer = self._build_footer_bar()
        root.addWidget(footer)

        self._setup_shortcuts()
        self._start_new_shuffled_game()

    def _build_control_bar(self) -> QFrame:
        bar = QFrame(self)
        bar.setStyleSheet(
            """
            QFrame {
                background-color: #F8FAFC;
                border-bottom: 1px solid #CBD5E1;
            }
            QPushButton {
                background-color: #FFFFFF;
                border: 1px solid #CBD5E1;
                border-radius: 6px;
                padding: 5px 10px;
                font-size: 12px;
                font-weight: 600;
                color: #1E293B;
            }
            QPushButton:hover {
                background-color: #EFF6FF;
                border-color: #60A5FA;
            }
            QPushButton:checked {
                background-color: #DBEAFE;
                border-color: #2563EB;
                color: #1D4ED8;
            }
            QComboBox {
                background-color: #FFFFFF;
                border: 1px solid #CBD5E1;
                border-radius: 6px;
                padding: 4px 8px;
                font-size: 12px;
                color: #1E293B;
            }
            """
        )
        vbox = QVBoxLayout(bar)
        vbox.setContentsMargins(10, 8, 10, 8)
        vbox.setSpacing(6)

        # Row 1: Image & Game Actions
        row1 = QHBoxLayout()
        row1.setSpacing(6)

        btn_open = QPushButton("📂 Chọn ảnh...")
        btn_open.setToolTip("Chọn ảnh bất kỳ từ máy tính (Ctrl+O)")
        btn_open.clicked.connect(self.open_custom_image_dialog)

        btn_crop = QPushButton("✂️ Cắt ảnh")
        btn_crop.setToolTip("Căn chỉnh vùng cắt hoặc xoay bức ảnh hiện tại")
        btn_crop.clicked.connect(self.recrop_current_image)

        self._preset_combo = QComboBox()
        self._preset_combo.setMinimumWidth(145)
        self._refresh_preset_combo()
        self._preset_combo.activated.connect(self._on_preset_selected)

        btn_shuffle = QPushButton("🔀 Xáo mới")
        btn_shuffle.setToolTip("Xáo trộn ván mới (F2)")
        btn_shuffle.clicked.connect(self._start_new_shuffled_game)

        btn_undo = QPushButton("↩️")
        btn_undo.setToolTip("Hoàn tác bước vừa đi (Ctrl+Z)")
        btn_undo.clicked.connect(self._undo_last_move)

        row1.addWidget(btn_open)
        row1.addWidget(btn_crop)
        row1.addWidget(self._preset_combo, 1)
        row1.addWidget(btn_shuffle)
        row1.addWidget(btn_undo)

        # Row 2: Grid Difficulty, Theme, Hints, Sound
        row2 = QHBoxLayout()
        row2.setSpacing(6)

        lbl_grid = QLabel("Lưới:")
        lbl_grid.setStyleSheet("font-size: 12px; color: #475569; border: none;")
        self._grid_combo = QComboBox()
        cur_rows = self._puzzle.rows
        cur_cols = self._puzzle.cols
        selected_grid_idx = 0
        for idx, (label, r, c) in enumerate(GRID_OPTIONS):
            self._grid_combo.addItem(label, (r, c))
            if r == cur_rows and c == cur_cols:
                selected_grid_idx = idx
        self._grid_combo.setCurrentIndex(selected_grid_idx)
        self._grid_combo.currentIndexChanged.connect(self._on_grid_changed)

        lbl_theme = QLabel("Khung:")
        lbl_theme.setStyleSheet("font-size: 12px; color: #475569; border: none;")
        self._theme_combo = QComboBox()
        for tname in THEMES:
            self._theme_combo.addItem(tname)
        saved_theme = self._config.get("theme", "Kem Cổ Điển")
        if saved_theme in THEMES:
            self._theme_combo.setCurrentText(saved_theme)
        self._theme_combo.currentTextChanged.connect(self._on_theme_changed)

        self._btn_numbers = QPushButton("123 Số")
        self._btn_numbers.setCheckable(True)
        self._btn_numbers.setToolTip("Hiện/ẩn số thứ tự gợi ý trên mảnh ghép (Phím H)")
        self._btn_numbers.toggled.connect(self._on_toggle_numbers)

        self._btn_sound = QPushButton("🔊" if self._sfx.enabled else "🔇")
        self._btn_sound.setCheckable(True)
        self._btn_sound.setChecked(self._sfx.enabled)
        self._btn_sound.setToolTip("Bật/tắt âm thanh nhựa trượt (Phím M)")
        self._btn_sound.toggled.connect(self._on_toggle_sound)

        row2.addWidget(lbl_grid)
        row2.addWidget(self._grid_combo)
        row2.addWidget(lbl_theme)
        row2.addWidget(self._theme_combo)
        row2.addStretch(1)
        row2.addWidget(self._btn_numbers)
        row2.addWidget(self._btn_sound)

        vbox.addLayout(row1)
        vbox.addLayout(row2)
        return bar

    def _build_footer_bar(self) -> QFrame:
        footer = QFrame(self)
        footer.setStyleSheet(
            "QFrame { background-color: #0F172A; border-top: 1px solid #1E293B; }"
            "QLabel { color: #CBD5E1; font-size: 11px; padding: 4px 10px; }"
        )
        lay = QHBoxLayout(footer)
        lay.setContentsMargins(4, 2, 4, 2)

        hint_lbl = QLabel("💡 Kéo-thả ảnh hoặc Ctrl+V để đổi ảnh • Giữ Space/ảnh mẫu để soi hình gốc")
        self._record_lbl = QLabel("")
        self._record_lbl.setStyleSheet("color: #FDE047; font-weight: bold; font-size: 11px;")

        lay.addWidget(hint_lbl, 1)
        lay.addWidget(self._record_lbl)
        self._update_record_label()
        return footer

    def _setup_shortcuts(self) -> None:
        act_open = QAction(self)
        act_open.setShortcut(QKeySequence.StandardKey.Open)
        act_open.triggered.connect(self.open_custom_image_dialog)
        self.addAction(act_open)

        act_paste = QAction(self)
        act_paste.setShortcut(QKeySequence.StandardKey.Paste)
        act_paste.triggered.connect(self._paste_image_from_clipboard)
        self.addAction(act_paste)

        act_undo = QAction(self)
        act_undo.setShortcut(QKeySequence.StandardKey.Undo)
        act_undo.triggered.connect(self._undo_last_move)
        self.addAction(act_undo)

        act_shuffle = QAction(self)
        act_shuffle.setShortcut(QKeySequence("F2"))
        act_shuffle.triggered.connect(self._start_new_shuffled_game)
        self.addAction(act_shuffle)

    # --- Presets & Custom Image Management ---
    def _refresh_preset_combo(self) -> None:
        self._preset_combo.blockSignals(True)
        self._preset_combo.clear()
        for title, _img in self._presets:
            self._preset_combo.addItem(f"🖼️ {title}", ("builtin", title))

        recents: List[str] = self._config.get("recent_files", [])
        valid_recents = [p for p in recents if os.path.isfile(p)]
        if valid_recents:
            self._preset_combo.insertSeparator(self._preset_combo.count())
            for fpath in valid_recents[:6]:
                name = Path(fpath).stem
                self._preset_combo.addItem(f"📁 {name}", ("file", fpath))
        self._preset_combo.blockSignals(False)

    def _on_preset_selected(self, index: int) -> None:
        data = self._preset_combo.itemData(index)
        if not data:
            return
        kind, val = data
        if kind == "builtin":
            for title, img in self._presets:
                if title == val:
                    self._apply_new_source_image(img, title, ask_crop=False)
                    break
        elif kind == "file":
            img = QImage(val)
            if not img.isNull():
                self._apply_new_source_image(img, Path(val).stem, ask_crop=False)

    def open_custom_image_dialog(self) -> None:
        start_dir = self._config.get("last_dir", str(Path.home() / "Pictures"))
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Chọn ảnh để xếp hình",
            start_dir,
            "Tệp hình ảnh (*.png *.jpg *.jpeg *.webp *.bmp *.gif);;Tất cả tệp (*.*)",
        )
        if not file_path:
            return
        self._load_image_from_path(file_path, open_cropper=True)

    def _load_image_from_path(self, file_path: str, open_cropper: bool = True) -> None:
        img = QImage(file_path)
        if img.isNull():
            QMessageBox.warning(self, "Lỗi đọc ảnh", "Không thể mở tệp ảnh này. Vui lòng thử ảnh khác.")
            return

        p = Path(file_path)
        self._config["last_dir"] = str(p.parent)
        recents: List[str] = [x for x in self._config.get("recent_files", []) if x != file_path]
        recents.insert(0, file_path)
        self._config["recent_files"] = recents[:8]
        self._save_config()
        self._refresh_preset_combo()

        self._apply_new_source_image(img, p.stem[:18], ask_crop=open_cropper)

    def _paste_image_from_clipboard(self) -> None:
        cb = QGuiApplication.clipboard()
        img = cb.image()
        if img.isNull():
            mime = cb.mimeData()
            if mime and mime.hasUrls():
                for url in mime.urls():
                    if url.isLocalFile() and Path(url.toLocalFile()).suffix.lower() in IMAGE_EXTS:
                        self._load_image_from_path(url.toLocalFile(), open_cropper=True)
                        return
            QMessageBox.information(
                self,
                "Bộ nhớ tạm trống",
                "Chưa có hình ảnh nào trong Clipboard. Bạn có thể Copy ảnh bất kỳ rồi nhấn Ctrl+V!",
            )
            return
        self._apply_new_source_image(img, "Ảnh dán", ask_crop=True)

    def _apply_new_source_image(self, img: QImage, title: str, ask_crop: bool) -> None:
        cols, rows = self._puzzle.cols, self._puzzle.rows
        if ask_crop:
            dlg = AspectCropDialog(img, cols, rows, self)
            if dlg.exec() != AspectCropDialog.DialogCode.Accepted:
                return
            self._raw_source_image = dlg.raw_transformed_image()
            cropped = dlg.cropped_result()
        else:
            self._raw_source_image = img
            cropped = center_crop_to_aspect(img, cols, rows)

        self._current_title = title
        self._board.set_artwork(cropped, self._current_title)
        self._start_new_shuffled_game()

    def recrop_current_image(self) -> None:
        if self._raw_source_image.isNull():
            return
        dlg = AspectCropDialog(self._raw_source_image, self._puzzle.cols, self._puzzle.rows, self)
        if dlg.exec() == AspectCropDialog.DialogCode.Accepted:
            self._raw_source_image = dlg.raw_transformed_image()
            cropped = dlg.cropped_result()
            self._board.set_artwork(cropped, self._current_title)

    # --- Game Lifecycle & Controls ---
    def _start_new_shuffled_game(self) -> None:
        self._game_timer.stop()
        self._timer_running = False
        self._elapsed_sec = 0
        self._puzzle.shuffle()
        self._board.set_elapsed_seconds(0)
        self._board.update()
        self._board.setFocus()

    def _undo_last_move(self) -> None:
        move = self._puzzle.undo()
        if move is not None:
            self._sfx.play_slide()
            self._board.trigger_move_animation(move, check_win=False)

    def _on_move_performed(self, total_moves: int) -> None:
        self._sfx.play_slide()
        if total_moves > 0 and not self._timer_running and not self._puzzle.is_solved():
            self._timer_running = True
            self._game_timer.start()

    def _on_second_tick(self) -> None:
        self._elapsed_sec += 1
        self._board.set_elapsed_seconds(self._elapsed_sec)

    def _on_puzzle_solved(self, moves: int) -> None:
        self._game_timer.stop()
        self._timer_running = False
        self._sfx.play_win()

        key = f"{self._puzzle.cols}x{self._puzzle.rows}"
        records: Dict[str, Dict[str, int]] = self._config.setdefault("records", {})
        prev = records.get(key)
        is_new_record = False
        if prev is None or moves < prev.get("moves", 999999):
            records[key] = {"moves": moves, "seconds": self._elapsed_sec}
            is_new_record = True
            self._save_config()
            self._update_record_label()

        mm, ss = divmod(self._elapsed_sec, 60)
        badge = "\n🏆 Kỷ lục mới về số bước đi!" if is_new_record else ""
        QTimer.singleShot(
            220,
            lambda: self._show_victory_box(moves, mm, ss, badge),
        )

    def _show_victory_box(self, moves: int, mm: int, ss: int, badge: str) -> None:
        msg = QMessageBox(self)
        msg.setWindowTitle("Hoàn thành bức tranh!")
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setText(
            f"🎉 Chúc mừng bạn đã ghép hoàn chỉnh bức tranh \"{self._current_title}\"!\n\n"
            f"• Số bước di chuyển: {moves} bước\n"
            f"• Thời gian hoàn thành: {mm:02d}:{ss:02d}"
            f"{badge}"
        )
        btn_again = msg.addButton("🔀 Chơi ván mới", QMessageBox.ButtonRole.AcceptRole)
        msg.addButton("Ngắm tranh tiếp", QMessageBox.ButtonRole.RejectRole)
        msg.exec()
        if msg.clickedButton() == btn_again:
            self._start_new_shuffled_game()

    def _on_grid_changed(self, index: int) -> None:
        data = self._grid_combo.itemData(index)
        if not data:
            return
        rows, cols = data
        self._config["rows"] = rows
        self._config["cols"] = cols
        self._save_config()

        self._puzzle = SlidingPuzzleWithSlot(rows=rows, cols=cols)
        cropped = center_crop_to_aspect(self._raw_source_image, cols, rows)
        self._board.set_puzzle(self._puzzle, cropped, self._current_title)
        self._update_record_label()
        self._start_new_shuffled_game()

    def _on_theme_changed(self, theme_name: str) -> None:
        self._board.set_theme(theme_name)
        self._config["theme"] = theme_name
        self._save_config()

    def _on_toggle_numbers(self, checked: bool) -> None:
        self._board.set_show_numbers(checked)

    def _on_toggle_sound(self, checked: bool) -> None:
        self._sfx.enabled = checked
        self._btn_sound.setText("🔊" if checked else "🔇")
        self._config["sound"] = checked
        self._save_config()

    def _update_record_label(self) -> None:
        key = f"{self._puzzle.cols}x{self._puzzle.rows}"
        rec = self._config.get("records", {}).get(key)
        if rec:
            mm, ss = divmod(int(rec.get("seconds", 0)), 60)
            self._record_lbl.setText(f"🏆 Kỷ lục ({key}): {rec['moves']} bước ({mm:02d}:{ss:02d})")
        else:
            self._record_lbl.setText(f"🏆 Kỷ lục ({key}): --")

    # --- Keyboard & Drag-and-Drop ---
    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.isAutoRepeat() and event.key() == Qt.Key.Key_Space:
            return

        key = event.key()
        dir_map = {
            Qt.Key.Key_Up: (-1, 0),
            Qt.Key.Key_W: (-1, 0),
            Qt.Key.Key_Down: (1, 0),
            Qt.Key.Key_S: (1, 0),
            Qt.Key.Key_Left: (0, -1),
            Qt.Key.Key_A: (0, -1),
            Qt.Key.Key_Right: (0, 1),
            Qt.Key.Key_D: (0, 1),
        }
        if key in dir_map:
            dr, dc = dir_map[key]
            move = self._puzzle.slide_direction(dr, dc)
            if move is not None:
                self._board.trigger_move_animation(move)
            event.accept()
            return

        if key == Qt.Key.Key_H:
            self._btn_numbers.toggle()
            event.accept()
            return

        if key == Qt.Key.Key_M:
            self._btn_sound.toggle()
            event.accept()
            return

        if key == Qt.Key.Key_Space:
            self._board.set_peek_full(True)
            event.accept()
            return

        super().keyPressEvent(event)

    def keyReleaseEvent(self, event: QKeyEvent) -> None:
        if not event.isAutoRepeat() and event.key() == Qt.Key.Key_Space:
            self._board.set_peek_full(False)
            event.accept()
            return
        super().keyReleaseEvent(event)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        mime = event.mimeData()
        if mime.hasImage():
            event.acceptProposedAction()
            return
        if mime.hasUrls():
            for url in mime.urls():
                if url.isLocalFile() and Path(url.toLocalFile()).suffix.lower() in IMAGE_EXTS:
                    event.acceptProposedAction()
                    return

    def dropEvent(self, event: QDropEvent) -> None:
        mime = event.mimeData()
        if mime.hasUrls():
            for url in mime.urls():
                if url.isLocalFile() and Path(url.toLocalFile()).suffix.lower() in IMAGE_EXTS:
                    self._load_image_from_path(url.toLocalFile(), open_cropper=True)
                    event.acceptProposedAction()
                    return
        if mime.hasImage():
            img = QImage(mime.imageData())
            if not img.isNull():
                self._apply_new_source_image(img, "Ảnh kéo thả", ask_crop=True)
                event.acceptProposedAction()

    # --- Persistence ---
    @staticmethod
    def _load_config() -> dict:
        path = _settings_path()
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                return {}
        return {}

    def _save_config(self) -> None:
        try:
            _settings_path().write_text(
                json.dumps(self._config, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError:
            pass


def main() -> None:
    app = QApplication(sys.argv)
    app.setApplicationName("XepHinhTuoiTho")
    app.setStyle("Fusion")
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
