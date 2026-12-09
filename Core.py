"""PySide6 application for numeric aerospace frame conversion.

One click on the EXISTING Convert button calculates the transformed vector,
updates the result spin boxes, and opens the numerical matrix dialog.
"""

import sys
from pathlib import Path

from PySide6.QtCore import QFile
from PySide6.QtUiTools import QUiLoader
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDoubleSpinBox, QPushButton, QMessageBox,
)

from CoordinateLib import (
    ANGLE_NAMES, FRAME_PARENTS, convert as _convert,
    convert_with_matrix, required_angles,
    Heliocentric, Inertial, Earth, Geographic, Body,
    WindAircraft, WindMissile, FlightPath,
)
from MatrixViewer import open_matrix_dialog, update_matrix_dialog

# Public names kept for compatibility with the rest of the project.
parents = FRAME_PARENTS
frames = {
    "H": Heliocentric, "I": Inertial, "E": Earth, "G": Geographic,
    "B": Body, "W": WindAircraft, "A": WindMissile, "V": FlightPath,
}
params = {name: 0.0 for name in ANGLE_NAMES}
params["epsilon"] = 23.44

PARAM_WIDGETS = {
    "epsilon": "epsilonSpinBox",
    "xi": "xiSpinBox",
    "longitude": "longitudeSpinBox",
    "latitude": "latitudeSpinBox",
    "yaw": "yawSpinBox",
    "pitch": "pitchSpinBox",
    "roll": "rollSpinBox",
    "alpha": "alphaSpinBox",
    "beta": "betaSpinBox",
    "alpha_total": "alphaTotalSpinBox",
    "aero_roll": "aeroRollSpinBox",
    "heading": "headingSpinBox",
    "flight_path": "flightPathSpinBox",
}


def convert(vector, source, target, parameters):
    return _convert(vector, source, target, parameters)


def _frame_code(combo):
    text = combo.currentText().strip()
    if "(" not in text or ")" not in text:
        raise ValueError(f"Invalid frame name in UI: {text}")
    return text.rsplit("(", 1)[-1].split(")", 1)[0].strip()


def main():
    app = QApplication.instance() or QApplication(sys.argv)

    ui_path = Path(__file__).resolve().parent / "MainWindow.ui"
    ui_file = QFile(str(ui_path))
    if not ui_file.open(QFile.OpenModeFlag.ReadOnly):
        raise FileNotFoundError(f"Cannot open {ui_path}")

    loader = QUiLoader()
    window = loader.load(ui_file)
    ui_file.close()
    if window is None:
        raise RuntimeError(f"Cannot load MainWindow.ui: {loader.errorString()}")

    def widget(name, widget_type):
        obj = window.findChild(widget_type, name)
        if obj is None:
            raise RuntimeError(f"MainWindow.ui is missing {name}")
        return obj

    source_box = widget("SourceFrameSelector", QComboBox)
    target_box = widget("TargetFrameSelector", QComboBox)

    vector_inputs = (
        widget("XInputSpinBox", QDoubleSpinBox),
        widget("YInputSpinBox", QDoubleSpinBox),
        widget("ZInputSpinBox", QDoubleSpinBox),
    )
    vector_outputs = (
        widget("newXSpinBox", QDoubleSpinBox),
        widget("newYSpinBox", QDoubleSpinBox),
        widget("newZSpinBox", QDoubleSpinBox),
    )
    convert_button = widget("convertButton", QPushButton)
    angle_inputs = {
        key: widget(name, QDoubleSpinBox)
        for key, name in PARAM_WIDGETS.items()
    }

    for output in vector_outputs:
        output.setReadOnly(True)
        output.setRange(-1e15, 1e15)
        output.setDecimals(4)  # Display four digits after the decimal point.

    def update_angles(*_args):
        try:
            selected = required_angles(_frame_code(source_box),
                                       _frame_code(target_box))
            for key, spinbox in angle_inputs.items():
                spinbox.setEnabled(key in selected)
        except ValueError:
            pass

    # Re-use the same dialog on later clicks instead of creating many windows.
    matrix_dialog = None

    def calculate():
        nonlocal matrix_dialog
        try:
            vector = [spinbox.value() for spinbox in vector_inputs]
            source = _frame_code(source_box)
            target = _frame_code(target_box)

            # Read every spinbox; disabled parameters don't affect this route.
            current_params = {key: spinbox.value()
                              for key, spinbox in angle_inputs.items()}
            params.update(current_params)

            result, numerical_matrix = convert_with_matrix(
                vector, source, target, current_params
            )

            for output, value in zip(vector_outputs, result):
                output.setValue(value)

            if matrix_dialog is None:
                matrix_dialog = open_matrix_dialog(window, numerical_matrix)
            else:
                update_matrix_dialog(matrix_dialog, numerical_matrix)

        except Exception as exc:
            QMessageBox.warning(window, "Conversion Error", str(exc))

    convert_button.clicked.connect(calculate)
    source_box.currentIndexChanged.connect(update_angles)
    target_box.currentIndexChanged.connect(update_angles)
    update_angles()

    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
