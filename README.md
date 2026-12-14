# 基于 CNN 的组员人脸识别与现场登记系统

Python 3.11 单机课程原型，Windows 10/11 x64 与 macOS 共用 `app.py` 和一个 OpenCV 窗口。一次只识别一人。无需服务器、账号或重新训练 CNN。

**验证状态**　原 Mac 版已由组员手测。适配后已在 Mac 和 Windows 上通过离线自检和模拟测试。Windows 摄像头仍待实测，真人准确率、误认率和最终阈值未测。

## Windows 10/11 快速启动

1. 安装 [Python 3.11 的 Windows 64 位版本](https://www.python.org/downloads/release/python-3119/)，可选用 3.11.9 的 Windows installer (64-bit)。保留 Python Launcher（`py`）或将 Python 3.11 加入 PATH。
2. 将 ZIP **全部解压**到本机有写权限且不自动同步的私人目录，如 `%LOCALAPPDATA%\cnn-face-demo`。进入能看到 `app.py`、`requirements.txt` 和 `start.cmd` 的目录。在资源管理器地址栏输入 `cmd` 并回车。
3. 第一次联网安装并自检，执行

```bat
.\start.cmd --setup
```

脚本创建项目内的 `.venv`，安装 NumPy、含窗口支持的 OpenCV 和 Pillow，下载并校验两个模型，最后运行 `app.py --check`。该步骤不打开摄像头。看到 Ready 后即可启动。失败时检查上方报错，解决后可重跑。

4. 在征得所有入镜者同意、说明模板用途和删除方法后，双击 `start.cmd` 或执行

```bat
.\start.cmd
```

默认摄像头为 0。要用另一只摄像头可运行 `.\start.cmd --camera 1`。只做离线自检可运行 `.\start.cmd --check`。无需每次执行安装步骤。

### 手动安装或排错

如果不使用脚本，在同一目录的 CMD 中逐行执行。已有合适的 `.venv` 可跳过第一行。若没有 `py`，先用 `python --version` 确认是 3.11，第一行改用 `python -m venv .venv`。

```bat
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install --timeout 120 --only-binary=:all: -r requirements.txt
.venv\Scripts\python.exe model_files.py
.venv\Scripts\python.exe app.py --check
.venv\Scripts\python.exe app.py --camera 0
```

- 如果 pip 报 `ReadTimeoutError`，说明下载依赖时网络读取超时。启动脚本将超时时间设为 120 秒，安装最多尝试 3 次。若仍失败，等网络稳定后重新执行 `.\start.cmd --setup`，无需删除 `.venv`。
- 如果访问 PyPI 持续超时，可在 PowerShell 中执行 `.\.venv\Scripts\python.exe -m pip install --index-url https://pypi.tuna.tsinghua.edu.cn/simple --timeout 120 --only-binary=:all: -r requirements.txt`，仅本次安装使用清华镜像。完成后再执行 `.\start.cmd --setup`。
- 摄像头打不开时，关闭占用摄像头的其他软件，检查 Windows 设置中的相机隐私权限，允许桌面应用使用相机。再尝试 `--camera 1` 或 `--camera 2`。程序按同一编号先尝试 DirectShow，失败后尝试 Media Foundation。
- 若未找到中文字体，安装简体中文字体，或将有权使用且含中文字形的 TTF 放在项目的 `fonts/chinese.ttf`。默认依次查找微软雅黑、黑体、宋体。
- 若窗口无法创建，确认使用本项目的虚拟环境和 `opencv-python`，不要混装 `opencv-python-headless`。输入编号前点击窗口并切到英文输入法。

## 模型准备

源码 ZIP 不含权重。首次执行 `model_files.py` 会从 OpenCV Zoo 下载模型到项目内的 `models/`。下载超时时会自动重试两次，服务器支持时可在本次运行中断点续传。已存在且校验正确的文件会复用。模型准备好后可离线运行，识别程序本身不联网。

下载失败时可从下表手动下载，或从已准备好的 Mac **只复制这两个 ONNX 文件**。在 `app.py` 旁新建 `models` 文件夹，保留原文件名。文件必须是完整二进制模型，不能是网页或 Git LFS 指针。再次运行 `.\start.cmd --setup` 或在已安装依赖时运行 `.\start.cmd --check`。

| 项目相对路径 | 下载 | 官方 SHA-256 来源 |
|---|---|---|
| `models/face_detection_yunet_2023mar.onnx` | [YuNet](https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx) | [文件指针](https://raw.githubusercontent.com/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx) |
| `models/face_recognition_sface_2021dec.onnx` | [SFace](https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx) | [文件指针](https://raw.githubusercontent.com/opencv/opencv_zoo/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx) |

## macOS 入口

已有环境与模型时，在原项目目录执行 `.venv/bin/python app.py`。可追加 `--camera 1` 选择摄像头。保留 AVFoundation 和系统华文黑体。首次使用请允许终端或 IDE 访问摄像头。全新安装时在源码目录执行

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python model_files.py
.venv/bin/python app.py --check
.venv/bin/python app.py
```

## Windows 空库预演

在**全新解压目录**中操作，不要覆盖或清空别人的数据库。只启动一个实例。以下为预期结果，实际情况请现场核对。

| 步骤 | 操作 | 预期 |
|---|---|---|
| 1 空库 | 启动后查看右上角，确认没有旧的 `data/sface-2021dec.npz` | 已登记 0 人 |
| 2 未知 | 甲单独正对镜头，暂不按键 | 左上角显示「未知」，最高相似度为横线 |
| 3 自愿登记 | 甲同意保存特征后，按 `E`，输入 `A01`，回车。正面、略向左、略向右、稍抬头、换光线，每次稳定后短按一次空格 | 第 5 次自动保存，人数变为 1。无脸或多人时提示重试，不采集 |
| 4 重开后认出 | 按 `Q` 退出，在同一目录再运行 `.\start.cmd`，甲重新入镜 | 已登记 1 人，预期显示 `A01` |
| 5 检查拒识 | 甲离开，由已同意测试的未登记者乙单独入镜 | 预期显示「未知」，若显示组员编号则记录误认 |
| 6 删除后恢复未知 | 按 `D`，输入 `A01`，回车，核对后按 `Y`。让甲重新入镜，再退出重开复查 | 已登记 0 人，甲显示「未知」，最后一条模板删除后库文件移除 |

其余组员可分别重复登记。编号长 1～16 位，可用英文字母、数字、短横线、下划线，自动转大写。输入时用退格纠正。不要长按空格，采集期间由操作者确认始终是同一个人，若换人请按 `Esc` 取消重来。

- **删除**　在识别界面按 `D`，输入完整编号，回车核对，再按 `Y`。删除后立即更新本地文件，最后一条删除后文件移除。可重启检查人数。重复编号无法覆盖，如需重录先删除。
- **取消或退出**　按 `Esc` 返回识别界面，未满 5 张的采样随之丢弃。按 `Q` 退出。输入编号时字母是编号的一部分，先按 `Esc` 再按 `Q`。

## 模型和自己实现的部分

| 来源 | 功能 |
|---|---|
| OpenCV Zoo 的预训练 [YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) | 检测人脸框及五个关键点。程序只接受恰好一个检测结果 |
| OpenCV 的对齐接口及预训练 [SFace CNN](https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface) | 用关键点对齐和裁剪人脸，提取 128 维特征。两份 ONNX 权重均保持不变 |
| 本项目 `app.py`、`controls.py` | 摄像头循环、单人检查、中文提示、按键登记、取消和删除确认 |
| 本项目 `face_store.py` | 每个样本先做 L2 归一化，5 个向量取均值后再归一化，形成一个编号对应的模板。实现本地保存、重开加载、删除、余弦匹配与未知拒识 |
| 本项目 `model_files.py`、`tests/` | 模型下载和校验、模拟向量与按键测试 |

查询向量也归一化，与各模板做点积得到余弦相似度。最高分达到阈值且只有一个最高分时显示对应编号。空库、最高分低于阈值或最高分并列都显示「未知」。相似度不是识别概率。窗口显示四位小数，程序用原始分数判断。登记仅更新模板库，无需重训 CNN。

## 用独立画面调阈值

默认 `0.50` 是便于启动的临时值，尚未标定。Windows 用 `.\start.cmd --threshold 0.50`，Mac 用 `.venv/bin/python app.py --threshold 0.50` 指定本次运行的阈值，取值范围为 (0, 1]。重开时需再次传入你选定的值。YuNet 检测分数门槛与这个身份匹配阈值相互独立。

1. 在时间段 A 完成登记。登记画面和登记后连续画面都不用于统计。
2. 时间段 B 重开程序，让组员和未登记志愿者轮流单独入镜。使用[空白测试表](测试记录表.md)记录最高分、实际输出和真实编号。每次独立入镜只计一次。
3. 看非组员误认和组员认错、被拒各有多少。误认较多时提高阈值，组员常被拒时检查登记质量并尝试降低阈值，再检查误认是否增加。不同人的分数范围可能重叠，不能保证完全分开。
4. 固定模板与选定阈值，在时间段 C 另取新画面并换一份表做最终测试。条件允许时更换非组员志愿者。分别报告组员认对、认错、被拒及非组员误认、正确拒识的次数和分母。缺少哪类测试就填「未测」。

## 本地数据和提交

默认不保存照片或视频，不上传数据。登记完成后，编号和人脸特征保存在项目目录下的 `data/sface-2021dec.npz`，与命令行所在目录无关。安装和自检不会创建特征库。文件未加密，Windows 下使用所在目录的访问权限。请避免共享目录、OneDrive、iCloud 或其他自动同步位置。

**已有 Mac 登记的兼容处理**　若旧库 `~/Library/Application Support/cnn-face-demo/sface-2021dec.npz` 存在，Mac 继续读写该文件，不复制、不迁移。Windows 不读取这个位置。删除旧库最后一条记录后，下一次启动使用项目内的路径。

参与者撤回同意或演示结束不再需要时，请用 `D` 删除对应编号。系统备份须另行处理。只转发原始源码 ZIP，不要重新压缩用过的项目目录。`.gitignore` 不会保护手动压缩的文件。填写后的测试表另存私人位置，提交报告时使用匿名汇总。

## 不使用真人数据的检查

Windows 用以下两条命令。Mac 将解释器路径换成 `.venv/bin/python`。

```bat
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe app.py --check
```

模拟测试使用临时目录和合成向量，覆盖匹配、拒识、重开、删除、单人限制及平台分支。自检使用空白图和模拟关键点检查模型推理、特征维度和中文绘制。两者均不会打开相机或读取真实模板，不能代替 Windows 摄像头和真人测试。
