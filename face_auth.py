import cv2
import face_recognition
import os
import numpy as np

FACES_DIR = "faces"


def register_face(username):
    os.makedirs(FACES_DIR, exist_ok=True)

    safe_username = username.replace(" ", "_").lower()
    face_path = os.path.join(FACES_DIR, f"{safe_username}.jpg")

    cam = cv2.VideoCapture(0)

    if not cam.isOpened():
        print("Error: Could not open webcam")
        return None

    print("Press SPACE to capture face")
    print("Press ESC to cancel")

    while True:
        ret, frame = cam.read()
        if not ret:
            continue

        cv2.imshow("Register Face - Press SPACE", frame)
        key = cv2.waitKey(1)

        if key == 32:  # SPACE
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            rgb_frame = np.ascontiguousarray(rgb_frame, dtype=np.uint8)

            face_locations = face_recognition.face_locations(rgb_frame)

            if len(face_locations) == 0:
                print("No face detected. Try again.")
                continue

            if len(face_locations) > 1:
                print("Multiple faces detected. Only one face should be visible.")
                continue

            cv2.imwrite(face_path, frame)
            print(f"Face saved successfully: {face_path}")
            break

        elif key == 27:  # ESC
            face_path = None
            print("Face registration cancelled")
            break

    cam.release()
    cv2.destroyAllWindows()
    return face_path


def authenticate_face(face_path):
    if not face_path or not os.path.exists(face_path):
        print("Stored face image not found")
        return False

    known_image = face_recognition.load_image_file(face_path)
    known_image = np.ascontiguousarray(known_image, dtype=np.uint8)

    known_encodings = face_recognition.face_encodings(known_image)

    if len(known_encodings) == 0:
        print("No face found in stored image")
        return False

    known_encoding = known_encodings[0]

    cam = cv2.VideoCapture(0)

    if not cam.isOpened():
        print("Error: Could not open webcam")
        return False

    print("Face authentication started")
    print("Press ESC to cancel")

    success = False

    while True:
        ret, frame = cam.read()
        if not ret:
            continue

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb_frame = np.ascontiguousarray(rgb_frame, dtype=np.uint8)

        face_locations = face_recognition.face_locations(rgb_frame)

        for (top, right, bottom, left) in face_locations:
            cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)

        if face_locations:
            face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

            for face_encoding in face_encodings:
                matches = face_recognition.compare_faces(
                    [known_encoding],
                    face_encoding,
                    tolerance=0.5
                )

                if True in matches:
                    success = True
                    break

        if success:
            cv2.putText(
                frame,
                "Face Matched",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 0),
                2
            )
            cv2.imshow("Face Login", frame)
            cv2.waitKey(1500)
            break

        cv2.putText(
            frame,
            "Show your face to camera",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (255, 255, 0),
            2
        )

        cv2.imshow("Face Login - Press ESC to Exit", frame)
        key = cv2.waitKey(1)

        if key == 27:  # ESC
            break

    cam.release()
    cv2.destroyAllWindows()
    return success