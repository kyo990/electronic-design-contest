# work4：Wokwi UART 串口遥控 RGB 灯

> 学习步骤、每关填空骨架和排错表见 **[`闯关指南.md`](闯关指南.md)**。

本目录对应课程发布的《Wokwi 第四周任务书》，周期 **2026/12/01–2026/12/08**。

> 任务书标题沿用“Wokwi 点亮 RGB 灯”，实际内容是 **UART 串口通信 + 文本指令协议**：用串口监视器当遥控器，控制颜色、亮度和呼吸开关。
> 任务书 PDF 不随公开仓库分发，请从课程平台获取。
>
> 三处需要先说明的偏差：
>
> 1. **Wokwi 的 MicroPython 无法创建 UART**：`machine.UART(...)` 的构造函数会卡死不返回（UART0/UART1、v1.22/v1.24/v1.28 多个固件版本均可复现）。因此仿真阶段用 **USB CDC 串口**验收协议（`USE_UART = False`），真实硬件把 `USE_UART` 改成 `True` 走 UART0（GP0/GP1、115200），协议代码完全共用。
> 2. 任务书说“复用第二周定时器代码”，按本仓库进度实际是 **work3 的定时器中断 PWM**（任务书周次比仓库晚一周）。
> 3. 真实硬件上 Pico 与 USB-TTL 交叉接线；Wokwi 里没有 USB 转串口模块，仿真阶段监视器直接走 USB。

> **当前验收状态**：Wokwi 仿真与 PC 侧 `selftest.py` 已完成；真实硬件 UART0 与 9600 乱码演示待接板验证。详见 [`NOTES.md`](NOTES.md) 和本文“验收清单”。

## 任务要求

### 任务一：回显与单字符指令

- 平台：Wokwi 在线仿真（wokwi.com），Raspberry Pi Pico + MicroPython
- 在上周工程基础上增加串口：GP0（Pico TX）接串口接收端，GP1（Pico RX）接串口发送端，波特率 **115200**
  （Wokwi 仿真阶段改用 USB CDC，原因见上方偏差说明和 [`闯关指南.md`](闯关指南.md)）
- 上电打印一行欢迎信息：板子名、波特率、指令帮助
- 实现回显：串口发什么字符，板子原样送回
- 单字符指令，收到后执行并回一行确认：

  | 指令 | 动作 |
  |---|---|
  | `R` / `G` / `B` | 点亮对应颜色（全亮） |
  | `O` | 全灭 |
  | `W` | 白光（三色全亮） |
  | `H` 或 `?` | 打印指令帮助 |

- 无法识别的字符回 `ERR unknown: x`
- 用非阻塞轮询接收：硬件用 `uart.any()` + `uart.read()`，仿真用 `select.poll` + `read(1)`；**不允许**在主循环里空等
- 指令判断写成查表（字典映射），不能把同一套逻辑抄六遍

### 任务二：串口遥控呼吸灯

- 指令升级为多参数文本协议，格式自定义但要在报告里写清楚
- 串口解析单独封装成 `handle_command(cmd)`，主循环每轮调用一次
- 保留 work3 的定时器中断波形生成：灯在呼吸时发指令，灯立刻响应、波形不抖、串口不丢字符
- 帧校验：每条指令以 `\n` 结尾；一帧超过 **32 字节**还没见到 `\n`，丢弃并回 `ERR frame too long`，程序继续跑
- `STATUS` 回传格式自定义，要求字段分隔清晰、可被电脑端脚本解析

## 协议说明

本实现采用“**单字符快捷指令 + 空格分隔的文本协议**”，以 `\n` 结尾，兼容 `\r\n` 和单独 `\r`，命令和通道大小写不敏感。

### 单字符指令

| 输入 | 动作 | 回执 |
|---|---|---|
| `R` | 红全亮 | `OK R=255 G=0 B=0` |
| `G` | 绿全亮 | `OK R=0 G=255 B=0` |
| `B` | 蓝全亮 | `OK R=0 G=0 B=255` |
| `O` | 全灭 | `OK R=0 G=0 B=0` |
| `W` | 白光 | `OK R=255 G=255 B=255` |
| `H` / `?` | 帮助 | 多行帮助文本 |

### 多参数指令

| 输入 | 动作 | 回执 |
|---|---|---|
| `SET R 255` | 红色占空比设为 255（0~255） | `OK R=255` |
| `SET G 128` | 绿色占空比设为 128 | `OK G=128` |
| `SET B 0` | 蓝色占空比设为 0 | `OK B=0` |
| `BREATHE ON` | 开启三路错相位呼吸 | `OK BREATHE=ON` |
| `BREATHE OFF` | 定格当前颜色 | `OK BREATHE=OFF` |
| `STATUS` | 上报三路占空比与呼吸状态 | `OK R=255 G=128 B=0 BREATHE=ON` |

- `R/G/B/O/W` 和 `SET` 会**自动关闭呼吸**再定格颜色，保证指令立即生效。
- `SET` 只改指定通道，其余两路停在呼吸停止时的值；要纯红可以依次发 `SET G 0`、`SET B 0`。
- `BREATHE OFF` 只是停止推进相位，duty 停在当前值；`BREATHE ON` 从当前相位继续流转。
- 上电默认开启呼吸。

### 错误回执

| 输入 | 回执 |
|---|---|
| `SET R abc` | `ERR bad value: abc` |
| `SET X 100` | `ERR bad channel: X` |
| `SET R 300` | `ERR range: 300` |
| `SET R` | `ERR usage: SET R\|G\|B 0-255` |
| `BREATHE maybe` | `ERR usage: BREATHE ON\|OFF` |
| `FOO` | `ERR unknown: FOO` |
| `x` | `ERR unknown: x` |
| 33 字节仍无 `\n` | `ERR frame too long`，丢弃到下一个 `\n` |
| 非法 UTF-8 字节 | `ERR bad frame` |

## 常量速查

| 常量 | 含义 | 默认值 |
|---|---|---|
| `USE_UART` | 收发通道 | `False`：USB CDC（Wokwi 仿真）；`True`：UART0（真实硬件） |
| `UART_ID` | 串口编号 | `0`（UART0，TX=GP0、RX=GP1） |
| `BAUD` | 波特率 | `115200` |
| `MAX_FRAME` | 单帧最大字节数 | `32` |
| `ECHO` | 逐字符回显开关 | `False`（任务一验收时改 `True`） |
| `LOOP_MS` | 主循环每轮停多久 | `5ms` |
| `TICK_MS` | 定时器中断周期 | `1ms` |
| `TICKS` | 一个 PWM 周期的 tick 数 | `20`（50Hz） |
| `PHASE_STEP` | 呼吸相位步进 | `1` |
| `PHASE_OFFSETS` | 三路相位偏移 | `(0, 85, 170)` |
| `MAX_DUTY` | 占空比上限 | `255`（协议用 0~255） |

## 接线表

### RGB 灯

| RGB 灯引脚 | 连接 | Pico 引脚 |
|---|---|---|
| COM（公共端） | 直接接 GND | `pico:GND.1` |
| R（红） | 串 220Ω | `pico:GP10` |
| G（绿） | 串 220Ω | `pico:GP11` |
| B（蓝） | 串 220Ω | `pico:GP12` |

### 串口

| Pico 引脚 | 接到 | 说明 |
|---|---|---|
| `GP0`（UART0 TX） | 串口接收端 RX | Pico 发，电脑收 |
| `GP1`（UART0 RX） | 串口发送端 TX | 电脑发，Pico 收 |
| `GND` | 串口模块 GND | 真实硬件必须共地 |

**仿真阶段（Wokwi）**：`diagram.json` 里**不加** `$serialMonitor` 接线，监视器保持默认的 USB CDC；`main.py` 里 `USE_UART = False`，`print()` 的输出直接出现在监视器。

**真实硬件阶段**：按上表交叉接线，代码里把 `USE_UART` 改成 `True`，收发走 `uart.write()` / `uart.any()`。`UART(0, baudrate=115200)` 默认就是 **TX=GP0、RX=GP1**，和硬件接法一一对应。

Wokwi 也支持把监视器接到 UART0：

```json
[ "$serialMonitor:RX", "pico:GP0", "" ],
[ "$serialMonitor:TX", "pico:GP1", "" ]
```

但**本周不要加**：Wokwi 的 MicroPython 在 `UART(0)` 构造时就会卡死，这也是仿真改用 USB CDC 的原因。

> **最容易踩的坑**：`print()` 走 USB CDC，`uart.write()` 走 GP0/GP1，是两条不同的通道；用哪条取决于 `USE_UART`。

Wokwi 元件类型：

- Pico：`wokwi-pi-pico`
- RGB 灯：`wokwi-rgb-led`，必须设 `"common": "cathode"`
- 电阻：`wokwi-resistor`，`"attrs": {"value": "220"}`
- 串口监视器：特殊 ID `$serialMonitor`，不用加到 `parts` 里

## 运行方式（Wokwi 网页版）

1. 打开 <https://wokwi.com/>，登录后新建 Pico + MicroPython 工程，或打开上周工程。
2. 把本目录 [`diagram.json`](diagram.json) 的内容粘贴到 Wokwi 的 `diagram.json` 标签页，确认三路 RGB 接线在；**不要**加 `$serialMonitor` 的 GP0/GP1 接线。
3. 把本目录 [`main.py`](main.py) 粘贴到代码编辑器，确认 `USE_UART = False`，点运行。
4. 打开底部的串口监视器（`Serial Monitor` 标签），应看到欢迎信息和帮助；在输入框输入 `R`、`SET G 128`、`BREATHE OFF`、`STATUS` 等指令，**每行按回车发送**。
   `diagram.json` 里已把 `serialMonitor.display` 设为 `always`，监视器会一直显示；如果面板被折叠，点底部标签或小箭头展开。
5. 做任务一“回显”验收：把 `ECHO` 改成 `True` 再运行，输入什么就回什么；演示完改回 `False`。
6. 做压力测试：连续快速发送 20 条指令，回执应全部按顺序出现，灯不卡顿。
7. （可选）在 `work 04` 目录运行 `python selftest.py`：用假的 `machine`/`select` 在 PC 上回归两条通道，最后一行为 `45 passed, 0 failed`。
8. 验证通过后，把 `main.py`（和改过的 `diagram.json`）同步回本目录。

## 本目录文件

| 文件 | 说明 |
|---|---|
| `闯关指南.md` | 九关学习路径、填空骨架、验收点、排错表 |
| `main.py` | 双通道（USB CDC / UART0）最终实现 |
| `selftest.py` | PC 侧协议自测（45 项），不依赖 Wokwi |
| `diagram.json` | RGB 三路；仿真阶段监视器走 USB（不接 GP0/GP1） |
| `README.md` | 任务、协议、常量、接线、运行方式 |
| `NOTES.md` | 已完成的学习记录与报告 |

## 与任务书不一致、需要知道的地方

### 1. Wokwi 的 MicroPython 无法创建 UART

Wokwi 的 Pico MicroPython 在 `machine.UART(...)` 的构造函数内部卡死：没有异常、没有超时，程序停在这一行不再返回。UART0 在 v1.22.0 / v1.24.1 / v1.28.0 都试过，UART1 也一样；接不接监视器、用不用显式 `tx=`/`rx=` 参数，都没有区别。这是仿真器限制，不是代码错误。

本仓库的应对：

- 仿真阶段 `USE_UART = False`，用 USB CDC 串口验收协议（`print` + `select.poll`），监视器不接 GP0/GP1；
- UART 的收发代码原样保留（`uart.write` / `uart.any` / `uart.read`），真实硬件把 `USE_UART` 改成 `True` 即可；
- `diagram.json` 的固件固定为 `micropython-20231227-v1.22.0`：USB 输入在这个版本上实测可用；v1.24.x 的 `sys.stdin` 读取有回归（MicroPython #16550），所以不用 1.24；
- 报告里如实写“仿真器限制 + 真实硬件的验收方式”，不要伪造 UART 截图。

### 2. 9600 乱码在 Wokwi 里复现不了

Wokwi 的 Pico 仿真里，监视器默认走 **USB CDC**，波特率只是占位参数；即使把监视器接到 UART0，Wokwi 也会**自动识别波特率**。所以“把监视器改成 9600 看乱码”在仿真里做不到。这不是接线或代码问题。

正确做法：

- 在指南第 2 关理解原理：接收方按自己的波特率采样，双方不一致时每个 bit 的采样点逐位漂移，帧错位后字节全乱；
- 有条件就在真实 USB-TTL 上演示：代码 115200、电脑端开 9600（或反过来），观察乱码；
- 报告里写清楚“现象 + 原理 + 为什么仿真器复现不了”，比硬凑一个假现象更符合工程要求。

### 3. 单字符指令要按回车

Wokwi 监视器是**整行发送**：输入框里打 `R` 后按回车，Pico 才收到 `R\n`。真实串口终端逐键发送时，单字符同样会立即到达。验收时“一个字符 + 回车”即可。

### 4. 周次错位

任务书写的“复用第二周定时器代码”，按仓库进度是 **work3** 的 `machine.Timer` 中断 PWM；本目录直接沿用了 work3 的 `on_tick` 结构，只把占空比范围改成 0~255。

## 验收清单

### 任务一

- [ ] **仿真**：`USE_UART = False`，监视器走 USB，欢迎信息和指令正常
- [ ] **硬件**：UART0（GP0 TX / GP1 RX）接好，波特率 115200，`USE_UART = True`
- [ ] 上电能打印板子名、波特率、指令帮助
- [ ] `ECHO = True` 时任意字符原样回显，无乱码
- [ ] 能解释 9600 波特率为什么出乱码，以及 Wokwi 为什么复现不了
- [ ] `R/G/B/O/W/H/?` 六个指令全部生效，每条都有回执
- [ ] 未知字符回 `ERR unknown: x`
- [ ] 硬件用 `uart.any()` + `uart.read()`；仿真用 `select.poll` + `read(1)`；主循环没有空等
- [ ] 单字符指令用字典查表，没有抄六遍 if

### 任务二

- [ ] 上电自动呼吸，全程可用串口实时改色、开关呼吸
- [ ] `SET R|G|B 0~255`、`BREATHE ON|OFF`、`STATUS` 全部生效
- [ ] 串口解析封装在 `handle_command(cmd)`，主循环每轮调用
- [ ] 定时器中断波形原样保留，呼吸时发指令灯立刻响应、波形不抖
- [ ] 帧以 `\n` 结尾，超过 32 字节回 `ERR frame too long` 并能继续跑
- [ ] `STATUS` 回执字段清晰、可用脚本解析
- [ ] `SET R abc`、`SET X 100`、超长帧等脏数据逐条报错，程序不崩溃、灯不中断
- [ ] 呼吸开着连发 20 条指令，全部正确回执，灯光无卡顿
- [ ] 能回答“为什么协议要定义结尾符和最大长度”

## 开源许可

本项目采用 [MIT License](../../LICENSE)。
