"""Keyboard flow, independent of camera and HighGUI."""
from face_store import SAMPLES, valid_id


class Session:
    def __init__(self, gallery):
        self.gallery = gallery
        self.reset()

    def reset(self, notice=""):
        self.mode = "watch"
        self.label = ""
        self.samples = []
        self.notice = notice

    def prompt(self):
        if self.mode == "enroll":
            return f"已获本人同意后输入新编号  {self.label}_    回车开始    Esc 取消"
        if self.mode == "capture":
            return f"登记 {self.label}   {len(self.samples)}/{SAMPLES}    变换角度或光线，按空格采一张    Esc 取消"
        if self.mode == "delete":
            return f"输入要删除的编号  {self.label}_    回车核对    Esc 取消"
        if self.mode == "confirm":
            return f"确定删除 {self.label} 的模板？    Y 确认    Esc 取消"
        return "E 登记    D 删除    Q 退出"

    def key(self, key, feature):
        if key < 0:
            return True
        if key == 27:
            self.reset("已取消")
        elif self.mode in ("enroll", "delete"):
            if key in (10, 13):
                exists = self.label in self.gallery.templates
                if not self.label:
                    self.notice = "请先输入编号"
                elif self.mode == "enroll" and exists:
                    self.notice = "编号已存在，请换编号或先删除"
                elif self.mode == "delete" and not exists:
                    self.notice = "没有该编号"
                else:
                    self.mode = "capture" if self.mode == "enroll" else "confirm"
                    self.notice = ""
            elif key in (8, 127):
                self.label = self.label[:-1]
                self.notice = ""
            elif 32 <= key <= 126 and valid_id(self.label + chr(key)):
                self.label += chr(key).upper()
                self.notice = ""
        elif self.mode == "confirm":
            if key in (ord("y"), ord("Y")):
                self.gallery.delete(self.label)
                self.reset(f"已删除 {self.label}")
        elif key in (ord("q"), ord("Q")):
            return False
        elif self.mode == "capture":
            if key == 32:
                if feature is None:
                    self.notice = "未采集，请保持单人入镜后重试"
                else:
                    self.samples.append(feature.copy())
                    self.notice = "已采集，请换姿势后再按空格"
                    if len(self.samples) == SAMPLES:
                        self.gallery.enroll(self.label, self.samples)
                        self.reset(f"登记成功  {self.label}")
        elif key in (ord("e"), ord("E"), ord("d"), ord("D")):
            self.mode = "enroll" if chr(key).lower() == "e" else "delete"
            self.notice = "英文输入法，限 1 到 16 位字母、数字、短横线或下划线"
        return True
