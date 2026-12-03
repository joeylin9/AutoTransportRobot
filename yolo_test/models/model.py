import argparse
import json
import os
from pathlib import Path

from inference_sdk import InferenceHTTPClient, InferenceConfiguration
from PIL import Image, ImageDraw

WORKSPACE_NAME = "joeys-workspace-bcwtv"
WORKFLOW_ID = (
    "wallet-u2wtf-2-rfdetr-nas-pecoret-t1-a5e262-vwallet-u2wtf-2-rfdetr-nas-pecoret-t1-a5e262-logic"
)
RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"


def find_predictions(value: object) -> list[dict]:
    """Find a Roboflow-style predictions list anywhere in a workflow response."""
    if isinstance(value, dict):
        predictions = value.get("predictions")
        if isinstance(predictions, list) and all(isinstance(item, dict) for item in predictions):
            return predictions
        for child in value.values():
            found = find_predictions(child)
            if found:
                return found
    elif isinstance(value, list):
        for child in value:
            found = find_predictions(child)
            if found:
                return found
    return []


def save_annotated_image(image_path: Path, predictions: list[dict]) -> Path:
    image = Image.open(image_path).convert("RGB")
    draw = ImageDraw.Draw(image)
    for prediction in predictions:
        try:
            x = float(prediction["x"])
            y = float(prediction["y"])
            width = float(prediction["width"])
            height = float(prediction["height"])
        except (KeyError, TypeError, ValueError):
            continue

        left, top = x - width / 2, y - height / 2
        right, bottom = x + width / 2, y + height / 2
        confidence = prediction.get("confidence")
        label = str(prediction.get("class", "wallet"))
        if isinstance(confidence, (int, float)):
            label += f" {confidence:.1%}"
        draw.rectangle((left, top, right, bottom), outline="red", width=5)
        draw.text((left + 4, max(0, top - 20)), label, fill="red")

    output_path = RESULTS_DIR / f"annotated_{image_path.stem}.png"
    image.save(output_path)
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Test the Roboflow wallet workflow.")
    parser.add_argument("image", type=Path, help="Path to the image to analyze")
    args = parser.parse_args()

    api_key = os.environ.get("ROBOFLOW_API_KEY")
    if not api_key:
        raise SystemExit("Set ROBOFLOW_API_KEY before running this script.")
    if not args.image.is_file():
        raise SystemExit(f"Image not found: {args.image}")

    client = InferenceHTTPClient(
        api_url="https://serverless.roboflow.com",
        api_key=api_key,
    ).configure(InferenceConfiguration(api_key_transport="header"))

    result = client.run_workflow(
        workspace_name=WORKSPACE_NAME,
        workflow_id=WORKFLOW_ID,
        images={"image": str(args.image)},
        use_cache=True,
    )

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    json_path = RESULTS_DIR / f"prediction_{args.image.stem}.json"
    with json_path.open("w", encoding="utf-8") as output_file:
        json.dump(result, output_file, indent=2, ensure_ascii=False, default=str)

    predictions = find_predictions(result)
    annotated_path = save_annotated_image(args.image, predictions)
    print(f"Predictions saved to: {json_path}")
    print(f"Annotated image saved to: {annotated_path}")
    print(f"Detections found: {len(predictions)}")
    for prediction in predictions:
        label = prediction.get("class", "wallet")
        confidence = prediction.get("confidence")
        if isinstance(confidence, (int, float)):
            print(f"  {label}: {confidence:.1%}")
        else:
            print(f"  {label}")


if __name__ == "__main__":
    main()
