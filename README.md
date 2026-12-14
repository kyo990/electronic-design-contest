# 电子设计竞赛项目

三人协作的电子设计竞赛共享仓库，记录 Wokwi 仿真与 K210 开发板两条训练线的成果：Wokwi 线从 GPIO、软件 PWM、定时器中断 PWM 到 UART 文本协议；K210 线从摄像头画面与红色色块检测入门，延伸到像素级尺寸测量。

## 项目进度（Wokwi 仿真任务）

| 周次 | 主题 | 代码 | 学习资料 | 状态 |
|---|---|---|---|---|
| work 01 | GPIO 点亮 RGB 灯 / 颜色循环 | [main.py](Wokwi仿真任务/work%2001/main.py) | [README](Wokwi仿真任务/work%2001/README.md) · [闯关指南](Wokwi仿真任务/work%2001/闯关指南.md) · [NOTES](Wokwi仿真任务/work%2001/NOTES.md) | 代码已完成（2026-11-14） |
| work 02 | 软件 PWM 呼吸灯 | [main.py](Wokwi仿真任务/work%2002/main.py) | [README](Wokwi仿真任务/work%2002/README.md) · [闯关指南](Wokwi仿真任务/work%2002/闯关指南.md) · [NOTES](Wokwi仿真任务/work%2002/NOTES.md) | 代码已完成（2026-12-01） |
| work 03 | 定时器中断 PWM / 三路彩色流转 | [main.py](Wokwi仿真任务/work%2003/main.py) | [README](Wokwi仿真任务/work%2003/README.md) · [闯关指南](Wokwi仿真任务/work%2003/闯关指南.md) · [NOTES](Wokwi仿真任务/work%2003/NOTES.md) | 代码已完成（2026-11-28） |
| work 04 | UART 文本协议 / 串口遥控呼吸灯 | [main.py](Wokwi仿真任务/work%2004/main.py) | [README](Wokwi仿真任务/work%2004/README.md) · [闯关指南](Wokwi仿真任务/work%2004/闯关指南.md) · [NOTES](Wokwi仿真任务/work%2004/NOTES.md) · [selftest.py](Wokwi仿真任务/work%2004/selftest.py) | 仿真/文档完成（2026-12-07）；硬件 UART 待验 |

## 项目进度（K210 开发板）

| 周次 | 主题 | 代码 | 学习资料 | 状态 |
|---|---|---|---|---|
| work 01 | 摄像头找颜色 / 色块检测与像素测量（MAIX Bit） | [01.py](K210开发板/work%2001/01.py) | [README](K210开发板/work%2001/README.md) · [闯关指南](K210开发板/work%2001/闯关指南.md) · [NOTES](K210开发板/work%2001/NOTES.md) | 学习资料完成（2026-12-09）；实板验收通过（2026-12-14） |

> K210 第一周学习资料与验收后的最终代码 `01.py` 已入库；任务书 DOCX/PDF 本地保存、不随公开仓库分发。

> 每周目录里的 `README.md` 是任务、接线、常量和验收清单；`闯关指南.md` 是分关学习路径；`NOTES.md` 是学习记录与复盘。

## 快速开始

### Wokwi 仿真

1. 打开 <https://wokwi.com/>，新建或打开 Raspberry Pi Pico + MicroPython 工程。
2. 选一个 `Wokwi仿真任务/work 0x` 目录，把 `diagram.json` 贴到 Wokwi 的 `diagram.json` 标签页，把 `main.py` 贴到代码编辑器。
3. 点运行；接线、常量、运行方式和验收项见对应 `README.md`。
4. work 04：仿真保持 `USE_UART=False`（USB CDC）；真实硬件改成 `True`（UART0、GP0/GP1、115200）。Wokwi 的 `machine.UART(...)` 会卡死，属已知限制。

### K210 开发板

1. 安装 MaixPy IDE，用 Type-C 数据线连接开发板，选择板型与串口（FT2232D 批次会显示两个串口，选第一个）。
2. 运行官方摄像头例程，确认 2.4 寸屏出现实时画面。
3. 按 [`K210开发板/work 01/闯关指南.md`](K210开发板/work%2001/闯关指南.md) 逐关学习；阈值用色块工具现场重标，结果记入 NOTES；完成后可与 [`01.py`](K210开发板/work%2001/01.py) 对照。

## 验证

```bash
python -m py_compile "Wokwi仿真任务/work 01/main.py" "Wokwi仿真任务/work 02/main.py" "Wokwi仿真任务/work 03/main.py" "Wokwi仿真任务/work 04/main.py" "K210开发板/work 01/01.py"

for f in "Wokwi仿真任务/work 01/diagram.json" "Wokwi仿真任务/work 02/diagram.json" "Wokwi仿真任务/work 03/diagram.json" "Wokwi仿真任务/work 04/diagram.json"; do
  python -m json.tool "$f" > /dev/null
done

cd "Wokwi仿真任务/work 04" && python selftest.py   # 39 passed, 0 failed
```

GitHub Actions 在 [`.github/workflows/ci.yml`](.github/workflows/ci.yml) 里跑同样的检查。

K210 第一周的 `01.py` 依赖 MaixPy 专有模块（`sensor`、`lcd`），CI 只做 `py_compile` 语法检查，无法代替实板验证；实板验收按 [`K210开发板/work 01/README.md`](K210开发板/work%2001/README.md) 的验收清单执行，证据记入 NOTES。

## 目录说明

- `Wokwi仿真任务/work 01`–`work 04`：每周的代码、接线、任务说明、闯关指南和学习记录；
- `K210开发板/work 01`：第一周学习资料（README、闯关指南、NOTES）与验收后的最终代码 `01.py`，基于 Sipeed MAIX Bit 套件；任务书本地保存，不随公开仓库分发；
- `hardware/`、`software/`、`docs/`、`test/`：后续硬件、软件、文档和测试资料的预留目录；
- `.github/workflows/`：CI 检查；
- `README.md`、`LICENSE`：项目说明与 MIT 许可。

## 技术主线

- work 01：GPIO 输出、共阴 RGB、颜色组合与循环；
- work 02：软件 PWM，周期/占空比、`sleep_us` 和 0.2ms 的坑；
- work 03：`machine.Timer` 中断 PWM，tick/计数/比较，50Hz，三路彩色；
- work 04：字节流定帧、32 字节上限、`SET`/`BREATHE`/`STATUS`、非阻塞轮询、USB CDC/UART0 双通道；
- K210 work 01：MaixPy 摄像头初始化、LAB 阈值、`find_blobs` 色块检测、像素尺寸测量。

## 协作约定

- 开始修改前先同步远端最新内容。
- 提交信息应简洁说明改动内容。
- 不提交临时文件、编译产物或包含密钥的文件。
- 课程任务书 PDF 不随公开仓库分发。

## 开源许可

本项目采用 [MIT License](LICENSE)。
