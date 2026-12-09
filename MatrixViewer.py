"""Numerical-only 3x3 matrix preview; no symbolic math or SymPy."""

import sys
from pathlib import Path
from io import BytesIO

from PySide6.QtCore import QFile, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtUiTools import QUiLoader
from PySide6.QtWidgets import (
    QApplication, QDialog, QLabel, QVBoxLayout, QSizePolicy, QWidget,
)

from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg


# Preserve the LAST supplied numerical viewer's visual settings.
IMAGE_WIDTH = 950
IMAGE_HEIGHT = 470
DPI = 150

BACKGROUND = "#171b24"
TEXT_COLOR = "#ffffff"
BRACKET_COLOR = "#55b9ff"
NUMERICAL_FONT = 15

COLUMN_BOUNDS = [(50, 300), (350, 600), (650, 900)]
ROW_CENTERS = [100, 250, 400]


def _display_number(value):
    """Format displayed matrix entries to exactly four decimal places."""
    number = round(float(value), 4)
    if number == 0:
        number = 0.0  # Avoid displaying negative zero.
    return f"{number:.4f}"


class MatrixLabel(QLabel):
    """Keep existing responsive / aspect-ratio-preserving preview behavior."""

    def __init__(self, pixmap, parent=None):
        super().__init__(parent)
        self.original_pixmap = pixmap
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(0, 0)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_image()

    def update_image(self):
        if self.original_pixmap.isNull() or self.size().isEmpty():
            return
        self.setPixmap(self.original_pixmap.scaled(
            self.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        ))


def create_matrix_image(matrix, title="NUMERICAL MATRIX"):
    """Render all 9 numeric entries using the user's original 950x450 layout."""
    if len(matrix) != 3 or any(len(row) != 3 for row in matrix):
        raise ValueError("Expected a 3x3 numerical matrix")

    fig = Figure(figsize=(IMAGE_WIDTH / DPI, IMAGE_HEIGHT / DPI), dpi=DPI)
    fig.patch.set_facecolor(BACKGROUND)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_facecolor(BACKGROUND)
    ax.axis("off")
    ax.set_xlim(0, IMAGE_WIDTH)
    ax.set_ylim(IMAGE_HEIGHT, 0)

    ax.text(
        IMAGE_WIDTH / 2, 25, title,
        fontsize=13, color=TEXT_COLOR, ha="center", va="center",
    )

    for i in range(3):
        for j in range(3):
            left, right = COLUMN_BOUNDS[j]
            ax.text(
                (left + right) / 2, ROW_CENTERS[i],
                _display_number(matrix[i][j]),
                fontsize=NUMERICAL_FONT, color=TEXT_COLOR,
                ha="center", va="center",
            )

    # Unchanged numerical bracket coordinates.
    top, bottom = 50, 440
    ax.plot([38, 28, 28, 38], [top, top, bottom, bottom],
            color=BRACKET_COLOR, linewidth=2.2)
    ax.plot([902, 912, 912, 902], [top, top, bottom, bottom],
            color=BRACKET_COLOR, linewidth=2.2)

    canvas = FigureCanvasAgg(fig)
    buffer = BytesIO()
    try:
        canvas.print_png(buffer)
        pixmap = QPixmap()
        if not pixmap.loadFromData(buffer.getvalue(), "PNG"):
            raise RuntimeError("Could not render numerical matrix image")
        return pixmap
    finally:
        buffer.close()
        fig.clear()


def show_matrix(container, matrix, title="NUMERICAL MATRIX"):
    pixmap = create_matrix_image(matrix, title)
    layout = container.layout()
    if layout is None:
        layout = QVBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)

    # Replace an earlier rendered matrix, don't stack images on every Convert.
    old = container.findChild(MatrixLabel, "numericMatrixImage")
    if old is not None:
        layout.removeWidget(old)
        old.hide()
        old.deleteLater()

    label = MatrixLabel(pixmap, container)
    label.setObjectName("numericMatrixImage")
    layout.addWidget(label)
    label.update_image()
    return label


def _make_fallback_dialog(parent):
    """Allow usage even if MatrixWindow.ui has been removed with symbolic UI."""
    dialog = QDialog(parent)
    dialog.setWindowTitle("Transformation Matrix")
    dialog.resize(950, 510)
    dialog.setStyleSheet(f"background-color: {BACKGROUND}; color: {TEXT_COLOR};")
    layout = QVBoxLayout(dialog)
    container = QWidget(dialog)
    container.setObjectName("numericalContainer")
    layout.addWidget(container)
    return dialog, container


def _load_matrix_dialog(parent):
    ui_path = Path(__file__).resolve().parent / "MatrixWindow.ui"
    if not ui_path.is_file():
        return _make_fallback_dialog(parent)

    file = QFile(str(ui_path))
    if not file.open(QFile.OpenModeFlag.ReadOnly):
        raise FileNotFoundError(f"Cannot open {ui_path}")
    loader = QUiLoader()
    window = loader.load(file, parent)
    file.close()
    if window is None:
        raise RuntimeError(f"Cannot load MatrixWindow.ui: {loader.errorString()}")

    # Supports either the older two-matrix Designer UI or a numerical-only UI.
    container = (window.findChild(QWidget, "numericalContainer")
                 or window.findChild(QWidget, "matrixContainer"))
    if container is None:
        # An edited .ui file without the expected container must not break Convert.
        window.close()
        window.deleteLater()
        return _make_fallback_dialog(parent)

    # Hide any leftover symbolic section from the old Designer file.
    old_symbolic = window.findChild(QWidget, "symbolicContainer")
    if old_symbolic is not None:
        old_symbolic.hide()
    for label in window.findChildren(QLabel):
        if "SYMBOLIC" in label.text().upper():
            label.hide()

    return window, container


def update_matrix_dialog(window, numerical_matrix):
    container = (window.findChild(QWidget, "numericalContainer")
                 or window.findChild(QWidget, "matrixContainer"))
    if container is None:
        raise RuntimeError("Numerical matrix container is missing")
    show_matrix(container, numerical_matrix)
    window.show()
    window.raise_()
    window.activateWindow()
    return window


def open_matrix_dialog(parent, numerical_matrix):
    """Show the numeric matrix immediately after successful conversion."""
    window, container = _load_matrix_dialog(parent)
    show_matrix(container, numerical_matrix)
    window.show()
    window.raise_()
    window.activateWindow()
    return window


def main():
    """Optional standalone preview using a REAL numerical transformation."""
    from CoordinateLib import transformation_matrix
    app = QApplication.instance() or QApplication(sys.argv)
    params = {"epsilon": 23.44, "xi": 10, "longitude": 20,
              "latitude": 30, "yaw": 40, "pitch": 10, "roll": 15}
    matrix = transformation_matrix("H", "B", params)
    dialog = open_matrix_dialog(None, matrix)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
