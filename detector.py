import cv2
import os
from datetime import datetime
from ultralytics import YOLO
from database import save_memory, create_database
# Load pretrained YOLO model
model = YOLO("yolov8n.pt")

# Create image storage folder
os.makedirs("memory/captures", exist_ok=True)


def get_location(x, width):
    if x < width / 3:
        return "Left side of desk"
    elif x < 2 * width / 3:
        return "Centre of desk"
    else:
        return "Right side of desk"


def start_camera():

    camera = cv2.VideoCapture(0)

    if not camera.isOpened():
        print("Could not access webcam!")
        return

    last_saved = {}

    print("Camera started! Press Q to quit.")

    while True:

        success, frame = camera.read()

        if not success:
            break

        height, width, _ = frame.shape

        # Detect objects using YOLO
        results = model(frame, verbose=False)

        for result in results:

            for box in result.boxes:

                class_id = int(box.cls[0])
                object_name = model.names[class_id]

                confidence = float(box.conf[0])

                if confidence < 0.45:
                    continue

                x1, y1, x2, y2 = map(int, box.xyxy[0])

                center_x = (x1 + x2) // 2

                location = get_location(center_x, width)

                # Draw detection box
                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    (0, 255, 0),
                    2
                )

                cv2.putText(
                    frame,
                    object_name,
                    (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 0),
                    2
                )

                # Save each object only once every 10 seconds
                now = datetime.now().timestamp()

                if object_name not in last_saved or now - last_saved[object_name] > 10:

                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

                    image_path = f"memory/captures/{object_name}_{timestamp}.jpg"

                    cv2.imwrite(image_path, frame)

                    save_memory(
                        object_name,
                        location,
                        image_path
                    )

                    last_saved[object_name] = now

                    print(f"Remembered: {object_name} - {location}")

        cv2.imshow("Where Did I Keep It? - AI Camera", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    camera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    start_camera()