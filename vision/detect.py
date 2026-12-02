"""كشف الأخطار من صورة. يستخدم YOLOv8 إذا توفرت أوزان مدرّبة، وإلا وضع تجريبي."""
import json, sys
from pathlib import Path

WEIGHTS = Path(__file__).with_name("best.pt")  # ضعي هنا أوزان نموذج الحفر من Roboflow
CLASS_MAP = {"pothole": "pothole", "water": "water", "puddle": "water",
             "flood": "water", "construction": "construction", "cone": "construction"}


def detect(image_path: str) -> list[dict]:
    if WEIGHTS.exists():
        from ultralytics import YOLO
        res = YOLO(str(WEIGHTS))(image_path, verbose=False)[0]
        out = []
        for b in res.boxes:
            name = res.names[int(b.cls)].lower()
            out.append({"type": CLASS_MAP.get(name, name), "confidence": round(float(b.conf), 2)})
        return out
    n = Path(image_path).name.lower()
    for key, t in (("pothole", "pothole"), ("hole", "pothole"), ("water", "water"),
                   ("flood", "water"), ("construction", "construction")):
        if key in n:
            return [{"type": t, "confidence": 0.9, "demo": True}]
    return []


if __name__ == "__main__":
    print(json.dumps(detect(sys.argv[1]), ensure_ascii=False, indent=2))
