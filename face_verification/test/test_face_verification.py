
import cv2
import numpy as np

from pathlib import Path

from test_face_detection import (
    load_model as load_detection_model,
    detect_faces
)

from test_face_recognition import (
    load_recognition_model,
    align_face,
    generate_embedding
)


# --------------------------------------------------
# 1. Configuration
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]

TEST_IMAGES_DIR = BASE_DIR / "test_images"

# Experimental threshold based on current test dataset.
# This is NOT a production threshold.
SIMILARITY_THRESHOLD = 0.35


# --------------------------------------------------
# 2. Load Models
# --------------------------------------------------

def load_models():

    print("\nLoading SCRFD model...")

    detection_model = load_detection_model()

    print("[SUCCESS] SCRFD loaded!")

    print("\nLoading ArcFace model...")

    recognition_model = load_recognition_model()

    print("[SUCCESS] ArcFace loaded!")

    return detection_model, recognition_model


# --------------------------------------------------
# 3. Generate Face Embedding
# --------------------------------------------------

def get_face_embedding(
    image_path,
    detection_model,
    recognition_model
):

    image_path = Path(image_path)

    image = cv2.imread(str(image_path))

    if image is None:
        raise ValueError(
            f"Could not read image: {image_path}"
        )

    # Detect faces
    faces = detect_faces(
        detection_model,
        image
    )

    if len(faces) == 0:
        return None, "No face detected."

    if len(faces) > 1:
        return None, "Multiple faces detected."

    # Get facial landmarks
    landmarks = faces[0]["landmarks"]

    # Align face
    aligned_face = align_face(
        image,
        landmarks
    )

    if aligned_face is None:
        return None, "Face alignment failed."

    # Generate ArcFace embedding
    embedding = generate_embedding(
        recognition_model,
        aligned_face
    )

    if embedding is None:
        return None, "Embedding generation failed."

    return embedding, None


# --------------------------------------------------
# 4. Calculate Cosine Similarity
# --------------------------------------------------

def calculate_cosine_similarity(
    embedding1,
    embedding2
):

    embedding1 = np.asarray(
        embedding1,
        dtype=np.float32
    ).flatten()

    embedding2 = np.asarray(
        embedding2,
        dtype=np.float32
    ).flatten()

    if embedding1.shape != embedding2.shape:
        raise ValueError(
            "Embedding dimensions do not match."
        )

    norm1 = np.linalg.norm(embedding1)
    norm2 = np.linalg.norm(embedding2)

    if norm1 == 0 or norm2 == 0:
        raise ValueError(
            "Invalid zero-norm embedding."
        )

    similarity = np.dot(
        embedding1,
        embedding2
    ) / (norm1 * norm2)

    return float(similarity)


# --------------------------------------------------
# 5. Complete Face Verification Function
# --------------------------------------------------

def verify_faces(
    reference_image,
    captured_image,
    detection_model,
    recognition_model,
    threshold=SIMILARITY_THRESHOLD
):

    print("\n" + "=" * 55)
    print("JOBNEST FACE VERIFICATION")
    print("=" * 55)

    # Process reference image
    print("\nProcessing reference image...")

    reference_embedding, error = get_face_embedding(
        reference_image,
        detection_model,
        recognition_model
    )

    if error:
        return {
            "status": "inconclusive",
            "message": f"Reference image: {error}",
            "similarity": None
        }

    print("[SUCCESS] Reference face processed.")

    # Process captured image
    print("\nProcessing captured image...")

    captured_embedding, error = get_face_embedding(
        captured_image,
        detection_model,
        recognition_model
    )

    if error:
        return {
            "status": "inconclusive",
            "message": f"Captured image: {error}",
            "similarity": None
        }

    print("[SUCCESS] Captured face processed.")

    # Calculate similarity
    similarity = calculate_cosine_similarity(
        reference_embedding,
        captured_embedding
    )

    # Compare against experimental threshold
    if similarity >= threshold:

        status = "same_person"

        message = (
            "Faces are similar according to "
            "the experimental threshold."
        )

    else:

        status = "different_person"

        message = (
            "Faces are below the experimental "
            "similarity threshold."
        )

    return {
        "status": status,
        "message": message,
        "similarity": similarity,
        "threshold": threshold
    }


# --------------------------------------------------
# 6. Display Verification Result
# --------------------------------------------------

def display_result(result):

    print("\n" + "=" * 55)
    print("VERIFICATION RESULT")
    print("=" * 55)

    print(
        f"Status: {result['status']}"
    )

    print(
        f"Message: {result['message']}"
    )

    if result["similarity"] is not None:

        print(
            f"Cosine Similarity: "
            f"{result['similarity']:.6f}"
        )

        print(
            f"Experimental Threshold: "
            f"{result['threshold']:.2f}"
        )

    print("=" * 55)


# --------------------------------------------------
# 7. Testing
# --------------------------------------------------

def main():

    print("=" * 55)
    print("JOBNEST - COMPLETE FACE VERIFICATION TEST")
    print("=" * 55)

    # Load models only once
    detection_model, recognition_model = load_models()

    # Test 1: Same person
    print("\n\nTEST 1: SAME PERSON")

    same_person_result = verify_faces(
        TEST_IMAGES_DIR / "person1_1.jpg",
        TEST_IMAGES_DIR / "person1_2.jpg",
        detection_model,
        recognition_model
    )

    display_result(same_person_result)

    # Test 2: Different persons
    print("\n\nTEST 2: DIFFERENT PERSONS")

    different_person_result = verify_faces(
        TEST_IMAGES_DIR / "person1_1.jpg",
        TEST_IMAGES_DIR / "person2_1.jpg",
        detection_model,
        recognition_model
    )

    display_result(different_person_result)

    print("\n\nALL VERIFICATION TESTS COMPLETED!")


# --------------------------------------------------
# 8. Run Program
# --------------------------------------------------

if __name__ == "__main__":

    main()
