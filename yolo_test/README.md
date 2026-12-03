# Local YOLO segmentation test

This test is separate from the ROS 2 navigation program in `delivery.py`.

## Install in the active virtual environment

From the repository root in PowerShell:

```powershell
python -m pip install --upgrade pip
python -m pip install ultralytics
```

If PyTorch is not installed or pip reports a PyTorch compatibility problem,
stop and check the PyTorch installation command for your CPU/GPU configuration
before continuing.

## Run

Copy one or more `.jpg`, `.jpeg`, or `.png` files into `yolo_test/images/`,
then run:

```powershell
python yolo_test/test.py
```

The first run downloads `yolo11n-seg.pt` into `yolo_test/models/` when needed.
Annotated images are written to `yolo_test/results/segmentation/`.
