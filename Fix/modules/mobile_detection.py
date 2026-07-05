from ultralytics import YOLO

model = YOLO("models/yolov8n.pt")

PHONE_CLASS_ID = 67

def detect_phone(frame):

    results = model.predict(
        frame,
        imgsz=320,
        conf=0.45,
        verbose=False
    )

    for result in results:

        for box in result.boxes:

            cls = int(box.cls[0])

            if cls == PHONE_CLASS_ID:

                x1, y1, x2, y2 = map(
                    int,
                    box.xyxy[0]
                )

                return True, (x1, y1, x2, y2)

    return False, None