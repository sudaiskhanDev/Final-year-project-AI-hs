
import cv2
import numpy as np

from pathlib import Path
from itertools import combinations, product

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
# 1. Project Paths
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]

TEST_IMAGES_DIR = BASE_DIR / "test_images"


# --------------------------------------------------
# 2. Images Grouped By Person
# --------------------------------------------------

PERSON_IMAGES = {
    "Person 1": [
        "person1_1.jpg",
        "person1_2.jpg",
        "person1_3.jpg"
    ],

    "Person 2": [
        "person2_1.jpg",
        "person2_2.jpg",
        "person2_3.jpg"
    ],

    "Person 3": [
        "person3_1.jpg",
        "person3_2.jpg",
        "person3_3.jpg"
    ]
}


# --------------------------------------------------
# 3. Load Face Models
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
# 4. Generate Embedding For One Image
# --------------------------------------------------

def process_image(
    image_name,
    detection_model,
    recognition_model
):

    image_path = TEST_IMAGES_DIR / image_name

    print(f"\nProcessing: {image_name}")

    # Read image
    image = cv2.imread(str(image_path))

    if image is None:
        raise FileNotFoundError(
            f"Could not read image: {image_path}"
        )

    # Detect faces
    faces = detect_faces(
        detection_model,
        image
    )

    if len(faces) == 0:
        raise RuntimeError(
            f"No face detected in {image_name}"
        )

    if len(faces) > 1:
        raise RuntimeError(
            f"Multiple faces detected in {image_name}. "
            "Please use an image containing only one face."
        )

    print("[SUCCESS] One face detected.")

    # Get facial landmarks
    landmarks = faces[0]["landmarks"]

    # Align face
    aligned_face = align_face(
        image,
        landmarks
    )

    print("[SUCCESS] Face aligned.")

    # Generate ArcFace embedding
    embedding = generate_embedding(
        recognition_model,
        aligned_face
    )

    print(
        f"[SUCCESS] Embedding generated: "
        f"{embedding.shape}"
    )

    return embedding


# --------------------------------------------------
# 5. Calculate Cosine Similarity
# --------------------------------------------------

def calculate_similarity(
    embedding1,
    embedding2
):

    similarity = np.dot(
        embedding1,
        embedding2
    )

    return float(similarity)


# --------------------------------------------------
# 6. Generate All Image Embeddings
# --------------------------------------------------

def generate_all_embeddings(
    detection_model,
    recognition_model
):

    embeddings = {}

    print("\n" + "=" * 60)
    print("GENERATING FACE EMBEDDINGS")
    print("=" * 60)

    for person, image_names in PERSON_IMAGES.items():

        print(f"\n========== {person} ==========")

        for image_name in image_names:

            embedding = process_image(
                image_name,
                detection_model,
                recognition_model
            )

            embeddings[image_name] = embedding

    print("\n[SUCCESS] All 9 embeddings generated.")

    return embeddings


# --------------------------------------------------
# 7. Same Person Comparisons
# --------------------------------------------------

def evaluate_same_person(embeddings):

    print("\n" + "=" * 60)
    print("SAME PERSON COMPARISONS")
    print("=" * 60)

    scores = []

    for person, image_names in PERSON_IMAGES.items():

        print(f"\n{person}:")

        # Compare every unique pair within this person
        for image1, image2 in combinations(
            image_names,
            2
        ):

            similarity = calculate_similarity(
                embeddings[image1],
                embeddings[image2]
            )

            scores.append(similarity)

            print(
                f"{image1} vs {image2} "
                f"= {similarity:.6f}"
            )

    return scores


# --------------------------------------------------
# 8. Different Person Comparisons
# --------------------------------------------------

def evaluate_different_person(embeddings):

    print("\n" + "=" * 60)
    print("DIFFERENT PERSON COMPARISONS")
    print("=" * 60)

    scores = []

    people = list(PERSON_IMAGES.keys())

    for person1, person2 in combinations(
        people,
        2
    ):

        print(f"\n{person1} vs {person2}:")

        images1 = PERSON_IMAGES[person1]
        images2 = PERSON_IMAGES[person2]

        # Compare every image of person1
        # against every image of person2
        for image1, image2 in product(
            images1,
            images2
        ):

            similarity = calculate_similarity(
                embeddings[image1],
                embeddings[image2]
            )

            scores.append(similarity)

            print(
                f"{image1} vs {image2} "
                f"= {similarity:.6f}"
            )

    return scores


# --------------------------------------------------
# 9. Display Evaluation Summary
# --------------------------------------------------

def display_summary(
    same_scores,
    different_scores
):

    print("\n" + "=" * 60)
    print("FACE SIMILARITY EVALUATION SUMMARY")
    print("=" * 60)

    print("\nSAME PERSON RESULTS")

    print(
        f"Total comparisons: {len(same_scores)}"
    )

    if same_scores:

        print(
            f"Average similarity: "
            f"{np.mean(same_scores):.6f}"
        )

        print(
            f"Minimum similarity: "
            f"{np.min(same_scores):.6f}"
        )

        print(
            f"Maximum similarity: "
            f"{np.max(same_scores):.6f}"
        )

    print("\nDIFFERENT PERSON RESULTS")

    print(
        f"Total comparisons: {len(different_scores)}"
    )

    if different_scores:

        print(
            f"Average similarity: "
            f"{np.mean(different_scores):.6f}"
        )

        print(
            f"Minimum similarity: "
            f"{np.min(different_scores):.6f}"
        )

        print(
            f"Maximum similarity: "
            f"{np.max(different_scores):.6f}"
        )

    print("\n" + "=" * 60)
    print("EVALUATION COMPLETED!")
    print("=" * 60)

    print(
        "\nNote: No verification threshold has "
        "been selected or calibrated yet."
    )


# --------------------------------------------------
# 10. Main Function
# --------------------------------------------------

def main():

    print("=" * 60)
    print("JOBNEST - FACE SIMILARITY EVALUATION")
    print("=" * 60)

    # Load models
    detection_model, recognition_model = load_models()

    # Generate embeddings
    embeddings = generate_all_embeddings(
        detection_model,
        recognition_model
    )

    # Same person comparisons
    same_scores = evaluate_same_person(
        embeddings
    )

    # Different person comparisons
    different_scores = evaluate_different_person(
        embeddings
    )

    # Final summary
    display_summary(
        same_scores,
        different_scores
    )


# --------------------------------------------------
# 11. Run Program
# --------------------------------------------------

if __name__ == "__main__":

    main()
