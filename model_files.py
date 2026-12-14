"""Only this setup script uses the network. The camera app only verifies files."""
import hashlib
from http.client import HTTPException
from pathlib import Path
import shutil
import sys
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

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


def download_part(url, part):
    for attempt in range(1, 4):
        offset = part.stat().st_size if attempt > 1 and part.exists() else 0
        request = Request(url)
        if offset:
            request.add_header("Range", f"bytes={offset}-")
        try:
            with urlopen(request, timeout=60) as src:
                # A server ignoring Range sends the full file. Start over in that case.
                resume = getattr(src, "status", 200) == 206
                if resume and not src.getheader("Content-Range", "").startswith(f"bytes {offset}-"):
                    raise ValueError("模型下载的续传位置不符")
                with part.open("ab" if resume else "wb") as dst:
                    shutil.copyfileobj(src, dst, length=64 * 1024)
                if getattr(src, "length", 0):
                    raise ConnectionError("模型下载提前结束")
            return
        except HTTPError:
            raise
        except (URLError, TimeoutError, ConnectionError, HTTPException) as exc:
            if attempt == 3:
                raise
            print(f"Download interrupted ({exc}). Retrying [{attempt + 1}/3] ...", flush=True)
            sleep(attempt)


def download():
    FOLDER.mkdir(exist_ok=True)
    for name, digest in MODELS.items():
        target = FOLDER / name
        if not valid(target, digest):
            part = target.with_suffix(".part")
            folder = name.rsplit("_", 1)[0]
            try:
                print(f"Downloading {name} ...", flush=True)
                download_part(f"{BASE}/{folder}/{name}", part)
                if not valid(part, digest):
                    raise ValueError(f"{name} SHA-256 不符，已放弃安装")
                part.replace(target)
            finally:
                part.unlink(missing_ok=True)
        print(f"SHA-256 OK  {name}")


if __name__ == "__main__":
    try:
        download()
    except (OSError, ValueError, HTTPException) as exc:
        sys.exit(f"模型准备失败，请重试或按 README 手动下载。{exc}")
