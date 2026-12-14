"""One normalized mean embedding per participant. No image storage."""
from pathlib import Path
import os
import re
import sys
import tempfile

import numpy as np

DIM = 128
SAMPLES = 5
ROOT = Path(__file__).resolve().parent
DB = ROOT / "data" / "sface-2021dec.npz"


def default_db():
    # Keep existing Mac enrollments in place. Never copy them into the project.
    if sys.platform == "darwin":
        legacy = Path.home() / "Library/Application Support/cnn-face-demo" / DB.name
        if legacy.is_file():
            return legacy
    return DB


def normalize(vector):
    vector = np.asarray(vector, dtype=np.float32).reshape(-1)
    if vector.size != DIM or not np.isfinite(vector).all():
        raise ValueError("特征必须是 128 维有限向量")
    norm = np.linalg.norm(vector)
    if not np.isfinite(norm) or norm < 1e-8:
        raise ValueError("特征无效，请重试")
    return vector / norm


def valid_id(label):
    return bool(re.fullmatch(r"[A-Za-z0-9_-]{1,16}", label))


class Gallery:
    def __init__(self, path=None):
        self.path = default_db() if path is None else Path(path)
        self.templates = {}
        if self.path.exists():
            with np.load(self.path, allow_pickle=False) as data:
                labels, vectors = data["labels"].tolist(), data["vectors"]
                if (not isinstance(labels, list) or vectors.shape != (len(labels), DIM)
                        or not all(isinstance(x, str) and valid_id(x) for x in labels)
                        or len(set(labels)) != len(labels)):
                    raise ValueError("模板库格式异常，未覆盖原文件")
                self.templates = {k: normalize(v) for k, v in zip(labels, vectors)}

    def _commit(self, updated):
        if updated:
            self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            # Only replace the old file after the new archive is complete.
            tmp = tempfile.NamedTemporaryFile(dir=self.path.parent, suffix=".npz.tmp",
                                              delete=False)
            try:
                with tmp:
                    np.savez(tmp, labels=list(updated), vectors=np.stack(list(updated.values())))
                os.replace(tmp.name, self.path)
            finally:
                Path(tmp.name).unlink(missing_ok=True)
        else:
            self.path.unlink(missing_ok=True)
        self.templates = updated

    def enroll(self, label, samples):
        if not valid_id(label) or label in self.templates:
            raise ValueError("编号无效或已存在")
        if len(samples) != SAMPLES:
            raise ValueError("样本数不足或过多")
        template = normalize(np.mean([normalize(v) for v in samples], axis=0))
        self._commit({**self.templates, label: template})

    def delete(self, label):
        if label not in self.templates:
            raise KeyError(label)
        self._commit({k: v for k, v in self.templates.items() if k != label})

    def match(self, vector, threshold):
        if not -1 <= threshold <= 1:
            raise ValueError("阈值须在 [-1, 1] 内")
        if not self.templates:
            return None, None
        query = normalize(vector)
        scores = {k: float(np.clip(v @ query, -1, 1)) for k, v in self.templates.items()}
        best = max(scores, key=scores.get)
        score = scores[best]
        tied = sum(s == score for s in scores.values()) > 1
        return (best if score >= threshold and not tied else None), score
