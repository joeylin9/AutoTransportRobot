from pathlib import Path

from ultralytics import YOLO


ROOT = Path(__file__).resolve().parent
IMAGES_DIR = ROOT / "images"
RESULTS_DIR = ROOT / "results"
MODEL_PATH = ROOT / "models" / "yolo11n-seg.pt"


def main() -> None:
    image_files = sorted(
        path
        for path in IMAGES_DIR.iterdir()
        if path.is_file() and path.suffix.lower() in {".jpg", ".jpeg", ".png"}
    )
    if not image_files:
        raise SystemExit(f"No images found in {IMAGES_DIR}")

    # Ultralytics downloads the pretrained weights when they are not present.
    model = YOLO(str(MODEL_PATH))
    results = model.predict(
        source=[str(path) for path in image_files],
        conf=0.5,
        save=True,
        project=str(RESULTS_DIR),
        name="segmentation",
        exist_ok=True,
    )

    for result in results:
        print(result.path)
        if result.boxes is None:
            continue
        for box in result.boxes:
            class_id = int(box.cls.item())
            confidence = float(box.conf.item())
            print(f"  {result.names[class_id]}: {confidence:.3f}")


if __name__ == "__main__":
    main()
