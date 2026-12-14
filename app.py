"""Single-window, local YuNet + SFace demonstration for macOS and Windows."""
import argparse
from functools import lru_cache
import os
from pathlib import Path
import sys
from zipfile import BadZipFile

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from controls import Session
from face_store import Gallery, ROOT, normalize
from model_files import model_paths

WINDOW = "CNN Face Demo"
DEFAULT_THRESHOLD = 0.50  # Provisional only. Calibrate with separate sessions.
WIDTH = 960


class Pipeline:
    def __init__(self):
        yunet, sface = model_paths()
        # Python handles Unicode paths even on Windows builds with narrow OpenCV file APIs.
        self.detector = cv2.FaceDetectorYN.create(
            "onnx", np.fromfile(yunet, np.uint8), b"", (640, 480), 0.85, 0.3)
        self.recognizer = cv2.FaceRecognizerSF.create("onnx", np.fromfile(sface, np.uint8), b"")

    def analyze(self, frame):
        h, w = frame.shape[:2]
        self.detector.setInputSize((w, h))
        _, faces = self.detector.detect(frame)
        if faces is None or len(faces) == 0:
            return None, None, "未检测到人脸，请重试"
        if len(faces) != 1:
            return None, None, "多人入镜，请单人重试"
        face = faces[0]
        aligned = self.recognizer.alignCrop(frame, face)
        try:
            vector = normalize(self.recognizer.feature(aligned))
        except ValueError:
            return None, None, "特征无效，请重试"
        return face[:4].astype(int), vector, ""


@lru_cache
def font(size):
    candidates = [(ROOT / "fonts" / "chinese.ttf", 0)]
    if sys.platform == "win32":
        folder = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
        candidates.extend((folder / name, 0) for name in ("msyh.ttc", "simhei.ttf", "simsun.ttc"))
    else:
        candidates.append((Path("/System/Library/Fonts/STHeiti Medium.ttc"), 1))
    for path, index in candidates:
        if path.is_file():
            return ImageFont.truetype(str(path), size, index=index)
    raise RuntimeError("找不到中文字体，请安装简体中文字体或放入 fonts/chinese.ttf")


def open_camera(index):
    if sys.platform == "darwin":
        return cv2.VideoCapture(index, cv2.CAP_AVFOUNDATION)
    for backend in (cv2.CAP_DSHOW, cv2.CAP_MSMF):
        cap = cv2.VideoCapture(index, backend)
        try:
            if cap.isOpened() and cap.grab():
                return cap
        except cv2.error:
            pass
        cap.release()
    raise RuntimeError(f"摄像头 {index} 无法读取，请检查桌面应用相机权限、占用情况或 --camera 编号")


def render(frame, result, session, threshold):
    box, feature, status = result
    gallery = session.gallery
    score = None
    accent = "#FCD18A"
    if feature is not None:
        if session.mode == "capture":
            status, accent = "单人入镜，可以采集", "#7CDEFF"
        else:
            label, score = gallery.match(feature, threshold)
            status = label or "未知"
            if label:
                accent = "#80E5BC"
    header = Image.new("RGB", (WIDTH, 62), "#122137")
    draw = ImageDraw.Draw(header)
    draw.text((20, 30), status, font=font(28), fill=accent, anchor="lm")
    value = "—" if score is None else f"{score:.4f}"
    stats = f"最高相似度 {value}     阈值 {threshold:g}     已登记 {len(gallery.templates)} 人"
    draw.text((WIDTH-18, 30), stats, font=font(18), fill="white", anchor="rm")
    footer = Image.new("RGB", (WIDTH, 84), "#122137")
    draw = ImageDraw.Draw(footer)
    draw.text((20, 23), session.prompt(), font=font(21), fill="white", anchor="lm")
    hint = session.notice or "仅限已同意的参与者   /   本地处理，不保存照片"
    draw.text((20, 59), hint, font=font(17), fill="#ADCAE0", anchor="lm")
    if box is not None:
        x, y, w, h = box
        cv2.rectangle(frame, (x, y), (x+w, y+h), (185, 230, 230), 2)
    return np.vstack([np.asarray(header)[:, :, ::-1], frame, np.asarray(footer)[:, :, ::-1]])


def check(pipeline):
    # No camera, user database or real input is used in this mode.
    from tempfile import TemporaryDirectory
    frame = np.zeros((540, WIDTH, 3), dtype=np.uint8)
    result = pipeline.analyze(frame)
    if result[1] is not None:
        raise RuntimeError("空白帧被当作人脸")
    mock = np.array([200, 100, 180, 200, 245, 175, 335, 175, 290, 210,
                     260, 250, 320, 250, 1], dtype=np.float32)
    aligned = pipeline.recognizer.alignCrop(frame, mock)
    normalize(pipeline.recognizer.feature(aligned))
    with TemporaryDirectory() as d:
        render(frame, result, Session(Gallery(Path(d) / "mock.npz")), DEFAULT_THRESHOLD)
    print("自检通过：模型校验、YuNet 空白帧、模拟关键点对齐、SFace 128 维输出、中文界面绘制。未打开摄像头。")


def run(pipeline, camera, threshold):
    session = Session(Gallery())
    font(21)
    cap = open_camera(camera)
    try:
        if not cap.isOpened():
            raise RuntimeError("摄像头无法打开，请检查摄像头权限、占用情况或 --camera 编号")
        cv2.namedWindow(WINDOW, cv2.WINDOW_AUTOSIZE)
        while True:
            ok, raw = cap.read()
            if not ok or raw is None:
                raise RuntimeError("读取摄像头失败，请检查权限并重启")
            height = round(raw.shape[0] * WIDTH / raw.shape[1])
            frame = cv2.resize(raw, (WIDTH, height), interpolation=cv2.INTER_AREA)
            result = pipeline.analyze(frame)
            cv2.imshow(WINDOW, render(frame, result, session, threshold))
            key = cv2.waitKey(10)
            if cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                break
            if not session.key(key, result[1]):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD, help="余弦阈值，初值 0.50，尚未标定")
    parser.add_argument("--camera", type=int, default=0, help="摄像头编号，默认 0")
    parser.add_argument("--check", action="store_true", help="离线自检，不打开摄像头")
    args = parser.parse_args()
    if args.camera < 0:
        parser.error("摄像头编号必须为非负整数")
    if not 0 < args.threshold <= 1:
        parser.error("阈值范围为 (0, 1]")
    pipeline = Pipeline()
    if args.check:
        check(pipeline)
    else:
        run(pipeline, args.camera, args.threshold)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError, KeyError, BadZipFile, RuntimeError, cv2.error) as exc:
        sys.exit(f"无法继续运行：{exc}")
