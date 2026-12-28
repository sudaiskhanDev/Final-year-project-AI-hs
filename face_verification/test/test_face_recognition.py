
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort

from test_face_detection import load_model as load_detection_model
from test_face_detection import detect_faces


# --------------------------------------------------
# 1. Project Paths
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]

MODEL_DIR = BASE_DIR / "models" / "buffalo_l"

RECOGNITION_MODEL = MODEL_DIR / "w600k_r50.onnx"

IMAGE_DIR = BASE_DIR / "test_images"

OUTPUT_DIR = BASE_DIR / "test" / "recognition_results"

IMAGE_NAMES = [
    "same1.jpg",
    "same2.jpg",
]


# --------------------------------------------------
# 2. ArcFace Configuration
# --------------------------------------------------

FACE_SIZE = (112, 112)

# Standard ArcFace 5-point reference landmarks
REFERENCE_LANDMARKS = np.array([
    [38.2946, 51.6963],
    [73.5318, 51.5014],
    [56.0252, 71.7366],
    [41.5493, 92.3655],
    [70.7299, 92.2041]
], dtype=np.float32)


# --------------------------------------------------
# 3. Load ArcFace Model
# --------------------------------------------------

def load_recognition_model():

    print("\nLoading ArcFace model...")

    if not RECOGNITION_MODEL.exists():
        raise FileNotFoundError(
            f"ArcFace model not found: {RECOGNITION_MODEL}"
        )

    session = ort.InferenceSession(
        str(RECOGNITION_MODEL),
        providers=["CPUExecutionProvider"]
    )

    print("[SUCCESS] ArcFace model loaded!")

    return session


# --------------------------------------------------
# 4. Align Face
# --------------------------------------------------

def align_face(image, landmarks):

    source_landmarks = np.asarray(
        landmarks,
        dtype=np.float32
    )

    # Estimate transformation from detected landmarks
    # to the standard ArcFace reference landmarks
    transform, inliers = cv2.estimateAffinePartial2D(
        source_landmarks,
        REFERENCE_LANDMARKS,
        method=cv2.LMEDS
    )

    if transform is None:
        raise RuntimeError(
            "Face alignment failed."
        )

    aligned_face = cv2.warpAffine(
        image,
        transform,
        FACE_SIZE,
        borderValue=0.0
    )

    return aligned_face


# --------------------------------------------------
# 5. Generate Face Embedding
# --------------------------------------------------

def generate_embedding(session, aligned_face):

    # Convert BGR image into normalized RGB NCHW input
    blob = cv2.dnn.blobFromImage(
        aligned_face,
        scalefactor=1.0 / 127.5,
        size=FACE_SIZE,
        mean=(127.5, 127.5, 127.5),
        swapRB=True
    )

    input_name = session.get_inputs()[0].name

    outputs = session.run(
        None,
        {input_name: blob}
    )

    embedding = outputs[0][0]

    # L2 normalization
    norm = np.linalg.norm(embedding)

    if norm == 0:
        raise RuntimeError(
            "Invalid face embedding generated."
        )

    embedding = embedding / norm

    return embedding


# --------------------------------------------------
# 6. Calculate Cosine Similarity
# --------------------------------------------------

def calculate_similarity(embedding1, embedding2):

    similarity = np.dot(
        embedding1,
        embedding2
    )

    return float(similarity)


# --------------------------------------------------
# 7. Process Single Image
# --------------------------------------------------

def process_image(
    image_name,
    detection_session,
    recognition_session
):

    print("\n" + "-" * 50)

    print(f"Processing: {image_name}")

    image_path = IMAGE_DIR / image_name

    if not image_path.exists():
        raise FileNotFoundError(
            f"Image not found: {image_path}"
        )

    image = cv2.imread(str(image_path))

    if image is None:
        raise ValueError(
            f"Could not read image: {image_path}"
        )

    # Detect face
    faces = detect_faces(
        detection_session,
        image
    )

    print(f"Faces detected: {len(faces)}")

    if len(faces) != 1:
        raise ValueError(
            f"Expected exactly one face in {image_name}, "
            f"but detected {len(faces)}."
        )

    face = faces[0]

    # Align detected face using 5 landmarks
    aligned_face = align_face(
        image,
        face["landmarks"]
    )

    # Generate 512-dimensional embedding
    embedding = generate_embedding(
        recognition_session,
        aligned_face
    )

    # Save aligned face
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    aligned_path = OUTPUT_DIR / (
        Path(image_name).stem + "_aligned.jpg"
    )

    cv2.imwrite(
        str(aligned_path),
        aligned_face
    )

    # Save embedding
    embedding_path = OUTPUT_DIR / (
        Path(image_name).stem + "_embedding.npy"
    )

    np.save(
        embedding_path,
        embedding
    )

    print("[SUCCESS] Face aligned successfully.")

    print(f"Embedding dimensions: {embedding.shape[0]}")

    print(f"Embedding saved: {embedding_path}")

    print(f"Aligned face saved: {aligned_path}")

    return embedding


# --------------------------------------------------
# 8. Main Recognition Test
# --------------------------------------------------

def main():

    print("=" * 55)

    print("JOBNEST - ARCFACE RECOGNITION TEST")

    print("=" * 55)

    try:

        # Load SCRFD
        detection_session = load_detection_model()

        # Load ArcFace
        recognition_session = load_recognition_model()

        # Process first image
        embedding1 = process_image(
            IMAGE_NAMES[0],
            detection_session,
            recognition_session
        )

        # Process second image
        embedding2 = process_image(
            IMAGE_NAMES[1],
            detection_session,
            recognition_session
        )

        # Compare embeddings
        similarity = calculate_similarity(
            embedding1,
            embedding2
        )

        print("\n" + "=" * 55)

        print("FACE RECOGNITION COMPARISON")

        print("=" * 55)

        print(f"Image 1: {IMAGE_NAMES[0]}")

        print(f"Image 2: {IMAGE_NAMES[1]}")

        print(f"\nCosine Similarity: {similarity:.6f}")

        print("\nEmbedding dimensions: 512")

        print("=" * 55)

        print("TEST COMPLETED SUCCESSFULLY!")

        print("=" * 55)

        print(
            "\nNote: Similarity is a raw mathematical score. "
            "No verification threshold has been calibrated yet."
        )

    except Exception as error:

        print("\nFACE RECOGNITION TEST FAILED!")

        print(f"Error: {error}")

        raise


if __name__ == "__main__":
    main()
