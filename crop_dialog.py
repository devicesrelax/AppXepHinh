from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QImage,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QTransform,
    QWheelEvent,
)
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)


def center_crop_to_aspect(image: QImage, cols: int, rows: int, target_tile_px: int = 220) -> QImage:
    """Crops the largest centered rectangle with aspect `cols : rows` and scales cleanly."""
    if image.isNull() or cols <= 0 or rows <= 0:
        return image
    target_ratio = cols / rows
    iw, ih = image.width(), image.height()
    cur_ratio = iw / ih

    if cur_ratio > target_ratio:
        crop_h = ih
        crop_w = int(round(ih * target_ratio))
        x0 = (iw - crop_w) // 2
        y0 = 0
    else:
        crop_w = iw
        crop_h = int(round(iw / target_ratio))
        x0 = 0
        y0 = (ih - crop_h) // 2

    cropped = image.copy(x0, y0, max(1, crop_w), max(1, crop_h))
    out_w = cols * target_tile_px
    out_h = rows * target_tile_px
    return cropped.scaled(
        out_w,
        out_h,
        Qt.AspectRatioMode.IgnoreAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )


class _CropCanvas(QWidget):
    """Interactive crop preview locked to `cols : rows` aspect ratio with tile grid overlay."""

    def __init__(self, image: QImage, cols: int, rows: int, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(420, 460)
        self._cols = cols
        self._rows = rows
        self._image = image
        self._scale_pct = 100  # 30..100 (% of maximum fitting crop box)
        self._center_norm = QPointF(0.5, 0.5)  # normalized center in image coords
        self._drag_last: Optional[QPointF] = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def set_image(self, image: QImage) -> None:
        self._image = image
        self._center_norm = QPointF(0.5, 0.5)
        self._clamp_crop()
        self.update()

    def image(self) -> QImage:
        return self._image

    def set_scale_percent(self, pct: int) -> None:
        self._scale_pct = max(25, min(100, pct))
        self._clamp_crop()
        self.update()

    def reset_full_center(self) -> None:
        self._scale_pct = 100
        self._center_norm = QPointF(0.5, 0.5)
        self.update()

    def _max_crop_size_in_image(self) -> tuple[float, float]:
        iw, ih = float(self._image.width()), float(self._image.height())
        ratio = self._cols / self._rows
        if iw / ih > ratio:
            return ih * ratio, ih
        return iw, iw / ratio

    def current_crop_rect_in_image(self) -> QRectF:
        iw, ih = float(self._image.width()), float(self._image.height())
        max_w, max_h = self._max_crop_size_in_image()
        factor = self._scale_pct / 100.0
        cw = max(16.0, max_w * factor)
        ch = max(16.0, max_h * factor)

        cx = self._center_norm.x() * iw
        cy = self._center_norm.y() * ih
        cx = max(cw / 2.0, min(iw - cw / 2.0, cx))
        cy = max(ch / 2.0, min(ih - ch / 2.0, cy))
        return QRectF(cx - cw / 2.0, cy - ch / 2.0, cw, ch)

    def _clamp_crop(self) -> None:
        if self._image.isNull():
            return
        r = self.current_crop_rect_in_image()
        self._center_norm = QPointF(
            r.center().x() / self._image.width(),
            r.center().y() / self._image.height(),
        )

    def _image_display_rect(self) -> QRectF:
        margin = 16.0
        avail_w = max(50.0, self.width() - 2 * margin)
        avail_h = max(50.0, self.height() - 2 * margin)
        iw, ih = float(self._image.width()), float(self._image.height())
        scale = min(avail_w / iw, avail_h / ih)
        dw, dh = iw * scale, ih * scale
        return QRectF((self.width() - dw) / 2.0, (self.height() - dh) / 2.0, dw, dh)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        p.fillRect(self.rect(), QColor("#1E222B"))

        if self._image.isNull():
            return

        disp = self._image_display_rect()
        p.drawImage(disp, self._image)

        crop_img = self.current_crop_rect_in_image()
        sx = disp.width() / self._image.width()
        sy = disp.height() / self._image.height()
        crop_ui = QRectF(
            disp.left() + crop_img.left() * sx,
            disp.top() + crop_img.top() * sy,
            crop_img.width() * sx,
            crop_img.height() * sy,
        )

        # Darken area outside crop rectangle
        overlay = QPainterPath()
        overlay.addRect(disp)
        inner = QPainterPath()
        inner.addRect(crop_ui)
        p.fillPath(overlay.subtracted(inner), QColor(0, 0, 0, 155))

        # Draw subtle tile grid inside crop rectangle
        p.setPen(QPen(QColor(255, 255, 255, 110), 1, Qt.PenStyle.DashLine))
        for c in range(1, self._cols):
            x = crop_ui.left() + crop_ui.width() * c / self._cols
            p.drawLine(QPointF(x, crop_ui.top()), QPointF(x, crop_ui.bottom()))
        for r in range(1, self._rows):
            y = crop_ui.top() + crop_ui.height() * r / self._rows
            p.drawLine(QPointF(crop_ui.left(), y), QPointF(crop_ui.right(), y))

        # Crisp crop border
        p.setPen(QPen(QColor("#FFD54F"), 2.2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(crop_ui)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_last = event.position()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_last is None or self._image.isNull():
            return
        disp = self._image_display_rect()
        if disp.width() <= 0 or disp.height() <= 0:
            return
        delta = event.position() - self._drag_last
        self._drag_last = event.position()

        # Dragging moves the crop box directly with the mouse
        self._center_norm = QPointF(
            self._center_norm.x() + delta.x() / disp.width(),
            self._center_norm.y() + delta.y() / disp.height(),
        )
        self._clamp_crop()
        self.update()

    def mouseReleaseEvent(self, _event: QMouseEvent) -> None:
        self._drag_last = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def wheelEvent(self, event: QWheelEvent) -> None:
        delta = event.angleDelta().y()
        if delta != 0:
            step = -4 if delta > 0 else 4
            new_pct = max(25, min(100, self._scale_pct + step))
            self.set_scale_percent(new_pct)
            parent = self.parentWidget()
            if isinstance(parent, AspectCropDialog):
                parent.sync_slider(new_pct)


class AspectCropDialog(QDialog):
    """Dialog allowing user to pan, zoom, and rotate custom images to fit `cols x rows`."""

    def __init__(
        self,
        source_image: QImage,
        cols: int,
        rows: int,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Căn chỉnh vùng ảnh ({cols}×{rows})")
        self.resize(520, 620)
        self._cols = cols
        self._rows = rows
        self._canvas = _CropCanvas(source_image, cols, rows, self)

        hint = QLabel(
            "Kéo chuột trên ảnh để chọn vùng muốn ghép • Lăn chuột hoặc kéo thanh trượt để phóng to/thu nhỏ."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #455A64; font-size: 12px; padding: 2px 0;")

        zoom_row = QHBoxLayout()
        zoom_lbl = QLabel("Kích thước vùng lấy:")
        self._slider = QSlider(Qt.Orientation.Horizontal)
        self._slider.setRange(25, 100)
        self._slider.setValue(100)
        self._slider.valueChanged.connect(self._canvas.set_scale_percent)

        btn_rotate = QPushButton("↻ Xoay 90°")
        btn_rotate.clicked.connect(self._rotate_90)

        btn_reset = QPushButton("Lấy trọn giữa")
        btn_reset.clicked.connect(self._reset_crop)

        zoom_row.addWidget(zoom_lbl)
        zoom_row.addWidget(self._slider, 1)
        zoom_row.addWidget(btn_rotate)
        zoom_row.addWidget(btn_reset)

        action_row = QHBoxLayout()
        action_row.addStretch(1)
        btn_cancel = QPushButton("Hủy")
        btn_cancel.clicked.connect(self.reject)
        btn_ok = QPushButton("Áp dụng ảnh này")
        btn_ok.setDefault(True)
        btn_ok.setStyleSheet(
            "QPushButton { background-color: #1976D2; color: white; font-weight: bold; "
            "padding: 7px 18px; border-radius: 5px; }"
            "QPushButton:hover { background-color: #1565C0; }"
        )
        btn_ok.clicked.connect(self.accept)
        action_row.addWidget(btn_cancel)
        action_row.addWidget(btn_ok)

        root = QVBoxLayout(self)
        root.setSpacing(10)
        root.addWidget(hint)
        root.addWidget(self._canvas, 1)
        root.addLayout(zoom_row)
        root.addLayout(action_row)

    def sync_slider(self, pct: int) -> None:
        self._slider.blockSignals(True)
        self._slider.setValue(pct)
        self._slider.blockSignals(False)

    def _rotate_90(self) -> None:
        xf = QTransform().rotate(90.0)
        rotated = self._canvas.image().transformed(xf, Qt.TransformationMode.SmoothTransformation)
        self._canvas.set_image(rotated)
        self.sync_slider(100)
        self._canvas.reset_full_center()

    def _reset_crop(self) -> None:
        self.sync_slider(100)
        self._canvas.reset_full_center()

    def cropped_result(self, target_tile_px: int = 220) -> QImage:
        src = self._canvas.image()
        r = self._canvas.current_crop_rect_in_image().toRect()
        sub = src.copy(r)
        return sub.scaled(
            self._cols * target_tile_px,
            self._rows * target_tile_px,
            Qt.AspectRatioMode.IgnoreAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

    def raw_transformed_image(self) -> QImage:
        return self._canvas.image()
