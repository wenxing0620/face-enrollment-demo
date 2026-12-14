"""Only this setup script uses the network. The camera app only verifies files."""
import hashlib
from pathlib import Path
import shutil
import sys
from urllib.request import urlopen

FOLDER = Path(__file__).resolve().parent / "models"
BASE = "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models"
MODELS = {
    "face_detection_yunet_2023mar.onnx":
        "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4",
    "face_recognition_sface_2021dec.onnx":
        "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79",
}


def valid(path, digest):
    if not path.is_file():
        return False
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() == digest


def model_paths():
    for name, digest in MODELS.items():
        if not valid(FOLDER / name, digest):
            command = "start.cmd --setup" if sys.platform == "win32" else ".venv/bin/python model_files.py"
            raise ValueError(f"{name} 缺失或校验失败，请先运行 {command}")
    return tuple(str(FOLDER / name) for name in MODELS)


def download():
    FOLDER.mkdir(exist_ok=True)
    for name, digest in MODELS.items():
        target = FOLDER / name
        if not valid(target, digest):
            part = target.with_suffix(".part")
            folder = name.rsplit("_", 1)[0]
            try:
                print(f"Downloading {name} ...", flush=True)
                with urlopen(f"{BASE}/{folder}/{name}", timeout=60) as src, part.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
                if not valid(part, digest):
                    raise ValueError(f"{name} SHA-256 不符，已放弃安装")
                part.replace(target)
            finally:
                part.unlink(missing_ok=True)
        print(f"SHA-256 OK  {name}")


if __name__ == "__main__":
    try:
        download()
    except (OSError, ValueError) as exc:
        sys.exit(f"模型准备失败，请重试或按 README 手动下载。{exc}")
