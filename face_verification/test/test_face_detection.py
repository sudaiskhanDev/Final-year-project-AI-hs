
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort


# --------------------------------------------------
# 1. Project Paths
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]

MODEL_PATH = BASE_DIR / "models" / "buffalo_l" / "det_10g.onnx"

IMAGE_DIR = BASE_DIR / "test_images"

OUTPUT_DIR = BASE_DIR / "test" / "results"

TEST_IMAGES = [
    "same1.jpg",
    "same2.jpg",
]


# --------------------------------------------------
# 2. SCRFD Configuration
# --------------------------------------------------

INPUT_SIZE = (640, 640)

CONFIDENCE_THRESHOLD = 0.5
NMS_THRESHOLD = 0.4

STRIDES = [8, 16, 32]


# --------------------------------------------------
# 3. Load Detection Model
# --------------------------------------------------

def load_model():

    print("\nLoading SCRFD model...")

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Model not found: {MODEL_PATH}"
        )

    session = ort.InferenceSession(
        str(MODEL_PATH),
        providers=["CPUExecutionProvider"]
    )

    print("[SUCCESS] SCRFD loaded successfully!")

    return session


# --------------------------------------------------
# 4. Generate Anchor Centers
# --------------------------------------------------

def generate_anchor_centers(height, width, stride):

    feature_height = height // stride
    feature_width = width // stride

    centers = np.stack(
        np.mgrid[
            :feature_height,
            :feature_width
        ][::-1],
        axis=-1
    ).astype(np.float32)

    centers = (centers * stride).reshape(-1, 2)

    # SCRFD uses two anchors per location
    centers = np.repeat(centers, 2, axis=0)

    return centers


# --------------------------------------------------
# 5. Non-Maximum Suppression
# --------------------------------------------------

def non_max_suppression(boxes, scores):

    if len(boxes) == 0:
        return []

    boxes_xywh = []

    for x1, y1, x2, y2 in boxes:

        boxes_xywh.append([
            float(x1),
            float(y1),
            float(x2 - x1),
            float(y2 - y1)
        ])

    indices = cv2.dnn.NMSBoxes(
        boxes_xywh,
        scores.tolist(),
        CONFIDENCE_THRESHOLD,
        NMS_THRESHOLD
    )

    if len(indices) == 0:
        return []

    return np.array(indices).reshape(-1)


# --------------------------------------------------
# 6. Detect Faces
# --------------------------------------------------

def detect_faces(session, image):

    original_height, original_width = image.shape[:2]

    input_height, input_width = INPUT_SIZE

    scale = min(
        input_width / original_width,
        input_height / original_height
    )

    resized_width = int(original_width * scale)
    resized_height = int(original_height * scale)

    resized = cv2.resize(
        image,
        (resized_width, resized_height)
    )

    # Padding to 640 x 640
    padded = np.zeros(
        (input_height, input_width, 3),
        dtype=np.uint8
    )

    padded[:resized_height, :resized_width] = resized

    # BGR to RGB
    padded = cv2.cvtColor(
        padded,
        cv2.COLOR_BGR2RGB
    )

    # Normalize and convert to NCHW
    blob = padded.astype(np.float32)

    blob = (blob - 127.5) / 128.0

    blob = blob.transpose(2, 0, 1)

    blob = np.expand_dims(blob, axis=0)

    input_name = session.get_inputs()[0].name

    outputs = session.run(
        None,
        {input_name: blob}
    )

    boxes_all = []
    scores_all = []
    landmarks_all = []

    for index, stride in enumerate(STRIDES):

        scores = outputs[index].reshape(-1)

        boxes = outputs[index + 3].reshape(-1, 4)

        landmarks = outputs[index + 6].reshape(-1, 5, 2)

        centers = generate_anchor_centers(
            input_height,
            input_width,
            stride
        )

        valid = scores >= CONFIDENCE_THRESHOLD

        if not np.any(valid):
            continue

        scores = scores[valid]

        boxes = boxes[valid]

        landmarks = landmarks[valid]

        centers = centers[valid]

        # Decode bounding boxes
        boxes = boxes * stride

        boxes[:, 0] = centers[:, 0] - boxes[:, 0]
        boxes[:, 1] = centers[:, 1] - boxes[:, 1]
        boxes[:, 2] = centers[:, 0] + boxes[:, 2]
        boxes[:, 3] = centers[:, 1] + boxes[:, 3]

        # Decode facial landmarks
        landmarks = landmarks * stride

        landmarks = landmarks + centers[:, None, :]

        boxes_all.extend(boxes.tolist())

        scores_all.extend(scores.tolist())

        landmarks_all.extend(landmarks.tolist())

    if not boxes_all:
        return []

    boxes_all = np.array(boxes_all, dtype=np.float32)

    scores_all = np.array(scores_all, dtype=np.float32)

    landmarks_all = np.array(
        landmarks_all,
        dtype=np.float32
    )

    keep = non_max_suppression(
        boxes_all,
        scores_all
    )

    results = []

    for index in keep:

        box = boxes_all[index] / scale

        landmarks = landmarks_all[index] / scale

        results.append({
            "box": box,
            "score": float(scores_all[index]),
            "landmarks": landmarks
        })

    return results


# --------------------------------------------------
# 7. Draw Detection Results
# --------------------------------------------------

def draw_results(image, faces):

    output = image.copy()

    for face in faces:

        x1, y1, x2, y2 = face["box"].astype(int)

        confidence = face["score"]

        cv2.rectangle(
            output,
            (x1, y1),
            (x2, y2),
            (0, 255, 0),
            2
        )

        label = f"Face: {confidence:.2f}"

        cv2.putText(
            output,
            label,
            (x1, max(y1 - 10, 20)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        for point in face["landmarks"]:

            px, py = point.astype(int)

            cv2.circle(
                output,
                (px, py),
                3,
                (0, 0, 255),
                -1
            )

    return output


# --------------------------------------------------
# 8. Process Test Images
# --------------------------------------------------

def process_images(session):

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print("\nStarting face detection tests...\n")

    for image_name in TEST_IMAGES:

        image_path = IMAGE_DIR / image_name

        print("-" * 45)

        print(f"Processing: {image_name}")

        if not image_path.exists():

            print(f"[ERROR] Image not found: {image_path}")

            continue

        image = cv2.imread(str(image_path))

        if image is None:

            print("[ERROR] Could not read image.")

            continue

        faces = detect_faces(
            session,
            image
        )

        print(f"Faces detected: {len(faces)}")

        for index, face in enumerate(faces, start=1):

            print(
                f"Face {index} confidence: "
                f"{face['score']:.4f}"
            )

        result_image = draw_results(
            image,
            faces
        )

        output_path = OUTPUT_DIR / image_name

        cv2.imwrite(
            str(output_path),
            result_image
        )

        print(f"Result saved: {output_path}")

        if len(faces) == 0:

            print("[WARNING] No face detected.")

        elif len(faces) > 1:

            print("[WARNING] Multiple faces detected.")

        else:

            print("[SUCCESS] One face detected.")


# --------------------------------------------------
# 9. Main
# --------------------------------------------------

def main():

    print("=" * 55)
    print("JOBNEST - SCRFD FACE DETECTION TEST")
    print("=" * 55)

    try:

        session = load_model()

        process_images(session)

        print("\n" + "=" * 55)

        print("FACE DETECTION TEST COMPLETED!")

        print(f"Check results in: {OUTPUT_DIR}")

        print("=" * 55)

    except Exception as error:

        print("\nTEST FAILED!")

        print(f"Error: {error}")

        raise


if __name__ == "__main__":
    main()
