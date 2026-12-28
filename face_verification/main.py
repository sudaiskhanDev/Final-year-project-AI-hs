
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZipFile, BadZipFile
import hashlib
import shutil
import sys


# --------------------------------------------------
# 1. Project Paths
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

MODELS_DIR = BASE_DIR / "models"
MODEL_DIR = MODELS_DIR / "buffalo_l"

ZIP_PATH = MODELS_DIR / "buffalo_l.zip"
TEMP_DIR = MODELS_DIR / "buffalo_l_temp"


# --------------------------------------------------
# 2. Official Model Download
# --------------------------------------------------

MODEL_URL = (
    "https://github.com/deepinsight/insightface/"
    "releases/download/v0.7/buffalo_l.zip"
)

EXPECTED_SHA256 = (
    "80ffe37d8a5940d59a7384c201a2a38d4741f2f3c51eef46ebb28218a7b0ca2f"
)

REQUIRED_FILES = [
    "det_10g.onnx",
    "w600k_r50.onnx",
]


# --------------------------------------------------
# 3. Verify Existing Model
# --------------------------------------------------

def model_is_ready():

    if not MODEL_DIR.exists():
        return False

    return all(
        (MODEL_DIR / filename).is_file()
        for filename in REQUIRED_FILES
    )


# --------------------------------------------------
# 4. Download Model ZIP
# --------------------------------------------------

def download_model():

    print("\nDownloading InsightFace buffalo_l model...")
    print("Model size is approximately 289 MB.")
    print("Please wait...\n")

    request = Request(
        MODEL_URL,
        headers={"User-Agent": "JobNest-FaceVerification/1.0"}
    )

    try:
        with urlopen(request, timeout=60) as response:
            total_size = int(
                response.headers.get("Content-Length", 0)
            )

            downloaded = 0

            with open(ZIP_PATH, "wb") as file:

                while True:

                    chunk = response.read(1024 * 1024)

                    if not chunk:
                        break

                    file.write(chunk)
                    downloaded += len(chunk)

                    if total_size:
                        percentage = downloaded * 100 / total_size

                        print(
                            f"\rDownload progress: {percentage:.1f}%",
                            end=""
                        )

        print("\n\nDownload completed.")

    except Exception:
        if ZIP_PATH.exists():
            ZIP_PATH.unlink()
        raise


# --------------------------------------------------
# 5. Verify Download Integrity
# --------------------------------------------------

def verify_download():

    print("\nVerifying downloaded ZIP...")

    sha256 = hashlib.sha256()

    with open(ZIP_PATH, "rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024), b""
        ):
            sha256.update(chunk)

    actual_hash = sha256.hexdigest()

    if actual_hash.lower() != EXPECTED_SHA256.lower():

        ZIP_PATH.unlink(missing_ok=True)

        raise ValueError(
            "Model ZIP checksum verification failed. "
            "Please download again."
        )

    print("ZIP checksum verified successfully.")


# --------------------------------------------------
# 6. Extract Model Files
# --------------------------------------------------

def extract_model():

    print("\nExtracting model files...")

    if TEMP_DIR.exists():
        shutil.rmtree(TEMP_DIR)

    TEMP_DIR.mkdir(parents=True, exist_ok=True)

    try:
        with ZipFile(ZIP_PATH, "r") as archive:

            # Prevent unsafe paths inside ZIP
            for member in archive.infolist():

                target = (TEMP_DIR / member.filename).resolve()

                if not target.is_relative_to(TEMP_DIR.resolve()):
                    raise ValueError(
                        "Unsafe path detected in model ZIP."
                    )

            archive.extractall(TEMP_DIR)

        # Locate the model files in extracted contents
        detection_files = list(
            TEMP_DIR.rglob("det_10g.onnx")
        )

        if not detection_files:
            raise FileNotFoundError(
                "det_10g.onnx not found in downloaded model."
            )

        source_dir = detection_files[0].parent

        for filename in REQUIRED_FILES:

            source_file = source_dir / filename

            if not source_file.is_file():
                raise FileNotFoundError(
                    f"Required model file missing: {filename}"
                )

        # Replace incomplete model directory
        if MODEL_DIR.exists():
            shutil.rmtree(MODEL_DIR)

        shutil.copytree(source_dir, MODEL_DIR)

    finally:
        if TEMP_DIR.exists():
            shutil.rmtree(TEMP_DIR)


# --------------------------------------------------
# 7. Main Function
# --------------------------------------------------

def main():

    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 55)
    print("JOBNEST - FACE VERIFICATION MODEL SETUP")
    print("=" * 55)

    if model_is_ready():

        print("\nModel already exists locally.")
        print("No download required.")
        print(f"Model location: {MODEL_DIR}")

        return

    print("\nModel not found or incomplete.")

    try:

        download_model()

        verify_download()

        extract_model()

        if not model_is_ready():
            raise RuntimeError(
                "Model installation could not be verified."
            )

        print("\n" + "=" * 55)
        print("MODEL DOWNLOADED AND SAVED SUCCESSFULLY!")
        print("=" * 55)

        print(f"\nModel location: {MODEL_DIR}")

        for filename in REQUIRED_FILES:
            print(f"  [OK] {filename}")

    except Exception as error:

        print("\nMODEL SETUP FAILED!")
        print(f"Error: {error}")

        sys.exit(1)

    finally:

        ZIP_PATH.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
 