import os
from collections import deque
from datetime import datetime

import cv2
from ultralytics import YOLO

from database import create_database, save_memory

CONFIDENCE_THRESHOLD = 0.60
ANALYSIS_FPS = 3
CONFIRMATION_FRAMES = 3
CONFIRMATION_WINDOW_FRAMES = 4
VIDEO_SAVE_COOLDOWN_SECONDS = 3
CAMERA_SAVE_COOLDOWN_SECONDS = 10
JPEG_QUALITY = 95

model = YOLO("yolov8s.pt")

os.makedirs("memory/captures", exist_ok=True)


def get_location(x, width):
    """Map horizontal center coordinate to a desk region label."""
    if x < width / 3:
        return "Left side of desk"
    elif x < 2 * width / 3:
        return "Centre of desk"
    else:
        return "Right side of desk"


def draw_detection_box(frame, x1, y1, x2, y2, object_name, confidence, confirmed=True):
    """Draw a bounding box and filled confidence label without clipping frame edges."""
    height, width = frame.shape[:2]
    scale = max(0.55, min(1.1, width / 1000.0))
    thickness = max(2, int(round(scale * 2.5)))
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_thickness = max(1, int(round(scale * 2)))

    box_color = (0, 200, 70) if confirmed else (0, 165, 255)
    text_color = (0, 0, 0)

    cv2.rectangle(frame, (x1, y1), (x2, y2), box_color, thickness, cv2.LINE_AA)

    label = f"{object_name} {confidence:.0%}"
    (text_w, text_h), baseline = cv2.getTextSize(label, font, scale, font_thickness)

    pad_x = 6
    pad_y = 6
    label_w = text_w + pad_x * 2
    label_h = text_h + baseline + pad_y * 2

    box_x1 = max(0, min(x1, width - label_w))
    box_x2 = min(width, box_x1 + label_w)

    if y1 - label_h >= 0:
        box_y1 = y1 - label_h
        box_y2 = y1
    else:
        box_y1 = min(y1, max(0, height - label_h))
        box_y2 = min(height, box_y1 + label_h)

    cv2.rectangle(frame, (box_x1, box_y1), (box_x2, box_y2), box_color, cv2.FILLED)
    text_org = (box_x1 + pad_x, box_y2 - baseline - pad_y)
    cv2.putText(
        frame,
        label,
        text_org,
        font,
        scale,
        text_color,
        font_thickness,
        cv2.LINE_AA,
    )


def extract_frame_detections(frame, conf_threshold=CONFIDENCE_THRESHOLD):
    """Run YOLO on a frame and return best detection per class above threshold."""
    height, width = frame.shape[:2]
    results = model(frame, conf=conf_threshold, verbose=False)
    best_by_object = {}

    for result in results:
        for box in result.boxes:
            confidence = float(box.conf[0])
            if confidence < conf_threshold:
                continue

            class_id = int(box.cls[0])
            object_name = model.names[class_id]
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            center_x = (x1 + x2) // 2
            location = get_location(center_x, width)

            existing = best_by_object.get(object_name)
            if existing is None or confidence > existing["confidence"]:
                best_by_object[object_name] = {
                    "object_name": object_name,
                    "confidence": confidence,
                    "bbox": (x1, y1, x2, y2),
                    "location": location,
                }

    return best_by_object


def update_confirmations(
    history,
    detected_names,
    step_index,
    window_size=CONFIRMATION_WINDOW_FRAMES,
    min_confirmations=CONFIRMATION_FRAMES,
):
    """Track detections over recent analysed frames and return confirmed object names."""
    cutoff = step_index - window_size + 1

    for name in detected_names:
        if name not in history:
            history[name] = deque()
        history[name].append(step_index)

    confirmed = set()
    for name in list(history.keys()):
        dq = history[name]
        while dq and dq[0] < cutoff:
            dq.popleft()
        if not dq:
            del history[name]
            continue
        if name in detected_names and len(dq) >= min_confirmations:
            confirmed.add(name)

    return confirmed


def render_annotated_frame(frame, detections_by_object, confirmed_names, show_unconfirmed=False):
    """Return a copy of frame with bounding boxes drawn cleanly."""
    annotated = frame.copy()
    for name, det in detections_by_object.items():
        is_confirmed = name in confirmed_names
        if not is_confirmed and not show_unconfirmed:
            continue
        x1, y1, x2, y2 = det["bbox"]
        draw_detection_box(
            annotated,
            x1,
            y1,
            x2,
            y2,
            name,
            det["confidence"],
            confirmed=is_confirmed,
        )
    return annotated


def process_video(video_path):
    create_database()

    video = cv2.VideoCapture(video_path)
    if not video.isOpened():
        return "Could not open the uploaded video."

    fps = video.get(cv2.CAP_PROP_FPS)
    if not fps or fps <= 0:
        fps = 25.0

    total_frames = int(video.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_frames / fps

    # Analyse approximately 3 frames per second
    frame_interval = max(1, round(fps / ANALYSIS_FPS))

    frame_number = 0
    analysis_step = 0
    confirmation_history = {}
    last_saved = {}
    detected_objects = set()

    while True:
        success, frame = video.read()
        if not success:
            break

        if frame_number % frame_interval == 0:
            detections = extract_frame_detections(frame, CONFIDENCE_THRESHOLD)
            confirmed_names = update_confirmations(
                confirmation_history,
                detections.keys(),
                analysis_step,
            )
            analysis_step += 1

            if confirmed_names:
                video_seconds = frame_number / fps
                to_save = [
                    name
                    for name in confirmed_names
                    if name not in last_saved
                    or video_seconds - last_saved[name] >= VIDEO_SAVE_COOLDOWN_SECONDS
                ]

                if to_save:
                    annotated_frame = render_annotated_frame(
                        frame, detections, confirmed_names, show_unconfirmed=False
                    )
                    minutes = int(video_seconds // 60)
                    seconds = int(video_seconds % 60)
                    video_timestamp = f"Video time: {minutes:02d}:{seconds:02d}"

                    for object_name in to_save:
                        det = detections[object_name]
                        image_path = f"memory/captures/{object_name}_{frame_number}.jpg"
                        cv2.imwrite(
                            image_path,
                            annotated_frame,
                            [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY],
                        )
                        save_memory(
                            object_name,
                            det["location"],
                            image_path,
                            video_timestamp,
                            confidence=det["confidence"],
                        )
                        last_saved[object_name] = video_seconds
                        detected_objects.add(object_name)

        frame_number += 1

    video.release()

    return {
        "duration": round(duration, 2),
        "objects": sorted(detected_objects),
    }


def start_camera():
    """Run live webcam detection with ~3 FPS analysis and multi-frame confirmation."""
    create_database()

    camera = cv2.VideoCapture(0)
    if not camera.isOpened():
        print("Could not access webcam!")
        return

    analysis_interval = 1.0 / ANALYSIS_FPS
    last_analysis_time = 0.0
    analysis_step = 0
    confirmation_history = {}
    last_saved = {}
    latest_detections = {}
    latest_confirmed = set()

    print("Camera started! Press Q to quit.")

    while True:
        success, frame = camera.read()
        if not success:
            break

        now = datetime.now().timestamp()

        if now - last_analysis_time >= analysis_interval:
            last_analysis_time = now
            latest_detections = extract_frame_detections(frame, CONFIDENCE_THRESHOLD)
            latest_confirmed = update_confirmations(
                confirmation_history,
                latest_detections.keys(),
                analysis_step,
            )
            analysis_step += 1

            to_save = [
                name
                for name in latest_confirmed
                if name not in last_saved
                or now - last_saved[name] > CAMERA_SAVE_COOLDOWN_SECONDS
            ]

            if to_save:
                annotated_for_save = render_annotated_frame(
                    frame,
                    latest_detections,
                    latest_confirmed,
                    show_unconfirmed=False,
                )
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

                for object_name in to_save:
                    det = latest_detections[object_name]
                    image_path = f"memory/captures/{object_name}_{timestamp}.jpg"
                    cv2.imwrite(
                        image_path,
                        annotated_for_save,
                        [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY],
                    )
                    save_memory(
                        object_name,
                        det["location"],
                        image_path,
                        confidence=det["confidence"],
                    )
                    last_saved[object_name] = now
                    print(
                        f"Remembered: {object_name} ({det['confidence']:.0%}) - {det['location']}"
                    )

        display_frame = render_annotated_frame(
            frame,
            latest_detections,
            latest_confirmed,
            show_unconfirmed=True,
        )
        cv2.imshow("Where Did I Keep It? - AI Camera", display_frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    camera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    start_camera()
