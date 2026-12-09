# Aerospace Coordinate Converter

A desktop application for numerical vector transformations between aerospace coordinate frames. It provides a graphical interface for selecting source and target frames, entering a 3D vector and the required angles, and viewing both the transformed vector and the resulting numerical 3x3 transformation matrix.

## Features

- Converts 3D vectors between eight coordinate frames.
- Computes the complete numerical rotation matrix for the selected transformation path.
- Enables only the angular parameters required by the selected source/target pair.
- Displays the transformed vector in the main window and the numerical matrix in a separate dialog.
- Uses degrees for all angular inputs.
- The coordinate-transformation library uses Python's standard `math` module; it does not require NumPy or SymPy.

## Coordinate frames

| Code | Frame |
|---|---|
| `H` | Heliocentric |
| `I` | Inertial |
| `E` | Earth |
| `G` | Geographic |
| `B` | Body |
| `W` | Wind Aircraft |
| `A` | Wind Missile |
| `V` | Flight Path |

## Project structure

```text
Aerospace-Coordinate-Converter/
├── CoordinateLib.py   # Coordinate-frame definitions and numerical transformations
├── Core.py            # Main PySide6 application and conversion workflow
├── MatrixViewer.py    # Numerical 3x3 matrix preview dialog
├── MainWindow.ui      # Main Qt Designer interface
├── MatrixWindow.ui    # Transformation-matrix dialog interface
├── requirements.txt   # Python package dependencies
├── run.bat            # Windows launch helper
├── .gitignore
├── .gitattributes
└── README.md
```

## Requirements

- Python 3
- PySide6
- Matplotlib

## Installation and launch

1. Clone or download this repository.
2. Open a terminal in the project directory.
3. Install the dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

4. Start the application:

   ```bash
   python Core.py
   ```

   On Windows, you can also double-click `run.bat`.

Keep the two `.ui` files in the same directory as the Python files; the application loads them at runtime.

## Notes

The prebuilt Windows executable (`CoordinateConverter.exe`) is not stored in the source repository. To distribute that binary, attach it to a GitHub Release instead of committing it alongside the source files.
