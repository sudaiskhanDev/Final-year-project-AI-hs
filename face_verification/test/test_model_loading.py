
from pathlib import Path
import onnxruntime as ort


# --------------------------------------------------
# 1. Project Paths
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]

MODEL_DIR = BASE_DIR / "models" / "buffalo_l"

DETECTION_MODEL = MODEL_DIR / "det_10g.onnx"
RECOGNITION_MODEL = MODEL_DIR / "w600k_r50.onnx"


# --------------------------------------------------
# 2. Load SCRFD Face Detection Model
# --------------------------------------------------

def load_detection_model():

    print("\nLoading SCRFD Face Detection Model...")

    if not DETECTION_MODEL.exists():
        raise FileNotFoundError(
            f"Detection model not found: {DETECTION_MODEL}"
        )

    session = ort.InferenceSession(
        str(DETECTION_MODEL),
        providers=["CPUExecutionProvider"]
    )

    print("[SUCCESS] SCRFD model loaded!")

    print("Input details:")

    for input_item in session.get_inputs():
        print(
            f"Name: {input_item.name}, "
            f"Shape: {input_item.shape}, "
            f"Type: {input_item.type}"
        )

    print("Output details:")

    for output_item in session.get_outputs():
        print(
            f"Name: {output_item.name}, "
            f"Shape: {output_item.shape}, "
            f"Type: {output_item.type}"
        )

    return session


# --------------------------------------------------
# 3. Load ArcFace Recognition Model
# --------------------------------------------------

def load_recognition_model():

    print("\nLoading ArcFace Face Recognition Model...")

    if not RECOGNITION_MODEL.exists():
        raise FileNotFoundError(
            f"Recognition model not found: {RECOGNITION_MODEL}"
        )

    session = ort.InferenceSession(
        str(RECOGNITION_MODEL),
        providers=["CPUExecutionProvider"]
    )

    print("[SUCCESS] ArcFace model loaded!")

    print("Input details:")

    for input_item in session.get_inputs():
        print(
            f"Name: {input_item.name}, "
            f"Shape: {input_item.shape}, "
            f"Type: {input_item.type}"
        )

    print("Output details:")

    for output_item in session.get_outputs():
        print(
            f"Name: {output_item.name}, "
            f"Shape: {output_item.shape}, "
            f"Type: {output_item.type}"
        )

    return session


# --------------------------------------------------
# 4. Main Test
# --------------------------------------------------

def main():

    print("=" * 55)
    print("JOBNEST FACE VERIFICATION")
    print("LOCAL AI MODEL LOADING TEST")
    print("=" * 55)

    try:

        detection_session = load_detection_model()

        recognition_session = load_recognition_model()

        print("\n" + "=" * 55)
        print("BOTH MODELS LOADED SUCCESSFULLY!")
        print("=" * 55)

        print("\nAvailable execution providers:")
        print(ort.get_available_providers())

    except Exception as error:

        print("\nMODEL LOADING FAILED!")
        print(f"Error: {error}")

    print("\nTest completed.")


if __name__ == "__main__":
    main()
