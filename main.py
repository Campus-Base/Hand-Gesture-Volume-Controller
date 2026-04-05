import math
import time
from ctypes import POINTER, cast

import cv2
import mediapipe as mp
import numpy as np
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

CAMERA_INDEX = 0
MIN_HAND_DISTANCE = 25
MAX_HAND_DISTANCE = 220
SMOOTHING_ALPHA = 0.25
SET_DB_THRESHOLD = 0.3


def get_volume_controller():
    devices = AudioUtilities.GetSpeakers()
    interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    volume = cast(interface, POINTER(IAudioEndpointVolume))

    min_db, max_db, _ = volume.GetVolumeRange()
    current_db = volume.GetMasterVolumeLevel()
    current_percent = float(np.interp(current_db, [min_db, max_db], [0, 100]))
    return volume, min_db, max_db, current_percent


def to_pixel(landmark, width, height):
    return int(landmark.x * width), int(landmark.y * height)


def hand_distance(point_a, point_b):
    return math.hypot(point_b[0] - point_a[0], point_b[1] - point_a[1])


def open_camera(index=CAMERA_INDEX):
    cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
    if cap.isOpened():
        return cap

    cap.release()
    cap = cv2.VideoCapture(index)
    return cap


def main():
    volume, min_db, max_db, volume_percent = get_volume_controller()
    filtered_percent = volume_percent
    last_set_db = None

    cap = open_camera()
    if not cap.isOpened():
        raise RuntimeError("Unable to access webcam.")

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    mp_hands = mp.solutions.hands
    mp_draw = mp.solutions.drawing_utils
    mp_styles = mp.solutions.drawing_styles

    prev_time = time.time()

    with mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.6,
    ) as hands:
        while True:
            success, frame = cap.read()
            if not success:
                break

            frame = cv2.flip(frame, 1)
            height, width, _ = frame.shape

            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(rgb_frame)

            hand_visible = False
            gesture_distance = None

            if results.multi_hand_landmarks:
                hand_visible = True
                hand_landmarks = results.multi_hand_landmarks[0]

                mp_draw.draw_landmarks(
                    frame,
                    hand_landmarks,
                    mp_hands.HAND_CONNECTIONS,
                    mp_styles.get_default_hand_landmarks_style(),
                    mp_styles.get_default_hand_connections_style(),
                )

                thumb_tip = to_pixel(hand_landmarks.landmark[4], width, height)
                index_tip = to_pixel(hand_landmarks.landmark[8], width, height)
                mid_point = (
                    (thumb_tip[0] + index_tip[0]) // 2,
                    (thumb_tip[1] + index_tip[1]) // 2,
                )

                gesture_distance = hand_distance(thumb_tip, index_tip)
                raw_percent = float(
                    np.interp(
                        gesture_distance,
                        [MIN_HAND_DISTANCE, MAX_HAND_DISTANCE],
                        [0, 100],
                    )
                )
                raw_percent = float(np.clip(raw_percent, 0, 100))

                filtered_percent = (
                    (1 - SMOOTHING_ALPHA) * filtered_percent
                    + SMOOTHING_ALPHA * raw_percent
                )
                target_db = float(np.interp(filtered_percent, [0, 100], [min_db, max_db]))

                if last_set_db is None or abs(target_db - last_set_db) >= SET_DB_THRESHOLD:
                    volume.SetMasterVolumeLevel(target_db, None)
                    last_set_db = target_db

                cv2.circle(frame, thumb_tip, 10, (255, 0, 255), cv2.FILLED)
                cv2.circle(frame, index_tip, 10, (255, 0, 255), cv2.FILLED)
                cv2.line(frame, thumb_tip, index_tip, (255, 255, 255), 3)
                cv2.circle(frame, mid_point, 8, (0, 255, 0), cv2.FILLED)
                cv2.putText(
                    frame,
                    f"Distance: {int(gesture_distance)} px",
                    (20, 55),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 255, 255),
                    2,
                )

            bar_top = 140
            bar_bottom = 420
            bar_left = 45
            bar_right = 85
            fill_top = int(np.interp(filtered_percent, [0, 100], [bar_bottom, bar_top]))

            cv2.rectangle(frame, (bar_left, bar_top), (bar_right, bar_bottom), (255, 255, 255), 2)
            cv2.rectangle(frame, (bar_left, fill_top), (bar_right, bar_bottom), (0, 200, 0), cv2.FILLED)
            cv2.putText(
                frame,
                f"{int(filtered_percent)}%",
                (30, 455),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 255, 0),
                2,
            )

            if not hand_visible:
                cv2.putText(
                    frame,
                    "Show one hand to control volume",
                    (20, 35),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 140, 255),
                    2,
                )

            current_time = time.time()
            fps = 1 / max(current_time - prev_time, 1e-6)
            prev_time = current_time

            cv2.putText(
                frame,
                f"FPS: {int(fps)}",
                (width - 140, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (255, 255, 0),
                2,
            )
            cv2.putText(
                frame,
                "Press Q or ESC to quit",
                (20, height - 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2,
            )

            cv2.imshow("Hand Gesture Volume Controller", frame)

            key = cv2.waitKey(1) & 0xFF
            if key in (27, ord("q"), ord("Q")):
                break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Error: {exc}")
