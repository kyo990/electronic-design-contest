# work4 学习记录与报告（已完成）

> 完成日期：2026-12-06。以 Wokwi 在线仿真为主；真实硬件 UART 按 README 接线，代码里把 `USE_UART` 改成 `True`。

## 分关进度

| 关卡 | 内容 | 状态 | 日期 |
|---|---|---|---|
| 0 | 接线：RGB 三路 + 仿真走 USB 串口（硬件接 UART0） | 仿真完成；硬件按图待验 | 2026-12-06 |
| 1 | 串口基线与欢迎信息 | 通过 | 2026-12-06 |
| 2 | 非阻塞回显与波特率原理 | 通过 | 2026-12-06 |
| 3 | 单字符指令与查表 | 通过 | 2026-12-06 |
| 4 | 行缓冲、`\n` 定帧、32 字节上限 | 通过 | 2026-12-06 |
| 5 | 多参数协议 SET/BREATHE/STATUS | 通过 | 2026-12-06 |
| 6 | 接回定时器 PWM 与呼吸 | 通过 | 2026-12-06 |
| 7 | 并用与 20 条压力测试 | 通过 | 2026-12-06 |
| 8 | 调参、验收、同步、总结 | 已完成 | 2026-12-06 |

## 排错记录

| 日期 | 现象 | 原因 | 怎么修的 |
|---|---|---|---|
| 2026-12-06 | 上电灯不亮 | 只写了 `on_tick`，没初始化 `Timer` | `timer = Timer(); timer.init(period=TICK_MS, mode=Timer.PERIODIC, callback=on_tick)` |
| 2026-12-06 | `NameError: duty / MAX_DUTY` | work3 的常量没带过来 | 加 `MAX_DUTY = 255`、`duty = [0, 0, 0]` |
| 2026-12-06 | 单字符指令没反应 | 主循环只回显，没调 `handle_single`；`STATIC.read` 不存在 | 主循环分发；字典用 `.get()` |
| 2026-12-06 | `SET`/多字符没有回执 | `end_frame` 调了 `handle_single`；`handle_command` 的 `else` 缩进错 | 改调 `handle_command`，`else` 对齐外层 `if` |
| 2026-12-06 | 超长帧测试结果混乱 | 输入的是错误提示文字本身，或长行被拆成多帧 | 用 33/40 个 `a` 单独一帧测；每帧一条错误；长行输入受 Wokwi 输入框限制，另用 selftest 验证 |
| 2026-12-06 | `SET G/B` 回 OK 但灯不变 | 写成了 `g == val` / `b == val`（比较，不是赋值） | 改成 `g = val` / `b = val` |
| 2026-12-06 | 上电第一条 `STATUS` 报 `NameError` | `breathe_on` 没初始化 | 全局加 `breathe_on = True` |
| 2026-12-06 | 呼吸不启动 | `breathe_on` 初值为 `False`，或主循环没调 `advance_breathe()` | 改 `True`；主循环加 `advance_breathe()` |
| 2026-12-06 | 监视器全黑、不报错 | 主循环 `while True: pass` 饿死 TinyUSB | 主循环加 `time.sleep_ms(LOOP_MS)` |
| 2026-12-06 | Wokwi 里 UART 构造后卡死 | 仿真器/MicroPython 已知限制 | 仿真 `USE_UART=False` 走 USB CDC；硬件再改 `True` |
| 2026-12-06 | 长行输入回车困难 | Wokwi 输入框/99% CPU 的 UI 限制 | 粘贴、selftest 或临时 `TESTLONG` 验证；不修改协议代码 |

## 我定义的协议（报告用）

- 结尾符：`\n`（LF）；同时兼容 `\r\n` 和单独 `\r`。`\r`/`\n` 都触发 `end_frame`，CRLF 的第二个结尾符产生空帧，被 `if line:` 忽略。
- 最大帧长：`MAX_FRAME = 32` 字节（不含结尾符）。第 33 个非结尾字节触发 `ERR frame too long`，清空当前帧并丢弃到下一个结尾符，然后复位。
- 单字符指令：`R/G/B/O/W` 静态颜色，`H/?` 帮助；未知字符回 `ERR unknown: x`。
- 多参数动词：`SET R|G|B 0-255`、`BREATHE ON|OFF`、`STATUS`。
- `STATUS` 回执格式：`OK R=255 G=128 B=0 BREATHE=ON`（空格分隔的 `key=value`，上位机可 `split()` 解析）。
- 错误回执格式：
  - `ERR unknown: x`
  - `ERR usage: SET R|G|B 0-255`
  - `ERR usage: BREATHE ON|OFF`
  - `ERR bad channel: X`
  - `ERR bad value: abc`
  - `ERR range: 300`
  - `ERR frame too long`
  - `ERR bad frame`

## 脏数据自测

| 输入 | 预期回执 | 实际回执 | 程序是否继续运行 |
|---|---|---|---|
| `SET R abc` | `ERR bad value: abc` | `ERR bad value: abc` | 是 |
| `SET X 100` | `ERR bad channel: X` | `ERR bad channel: X` | 是 |
| `SET R 300` | `ERR range: 300` | `ERR range: 300` | 是 |
| `SET R` | `ERR usage: SET R\|G\|B 0-255` | `ERR usage: SET R\|G\|B 0-255` | 是 |
| `BREATHE maybe` | `ERR usage: BREATHE ON\|OFF` | `ERR usage: BREATHE ON\|OFF` | 是 |
| `FOO` | `ERR unknown: FOO` | `ERR unknown: FOO` | 是 |
| `x` | `ERR unknown: x` | `ERR unknown: x` | 是 |
| 33 字节无 `\n` | `ERR frame too long` | `ERR frame too long`，随后 `STATUS` 正常 | 是 |

> 超长帧补充：Wokwi 长行输入多次尝试都能看到 `ERR frame too long` 和随后的 `STATUS` 恢复；仓库最终版 `selftest.py` 另有 `USB frame too long once`、`USB recover after long`、`USB 32-byte frame` 三项，作为“每帧只报一次 + 32 字节边界”的正式证据。

## 波特率实验

- 115200 下回显现象：Wokwi USB CDC 正常，`ECHO=True` 时任意字符原样返回，无乱码。
- 真实硬件改成 9600 后的现象：本记录以 Wokwi 仿真为主，未在真实 USB-TTL 上复测；按原理会出现乱码。
- Wokwi 里为什么复现不了：仿真监视器默认走 USB CDC，波特率只是占位参数；即使把监视器接到 UART0，Wokwi 也会自动识别波特率，不做真实 UART 的位级采样。
- 我的解释：双方波特率不一致时，接收方按自己的波特率采样；起始位对齐后，每个 bit 的采样点相对发送方逐位漂移，累积超过半个 bit 就会采错，帧错位后字节全乱。

## 20 条压力测试

- 发送的 20 条指令：`SET R 0`、`13`、`26`、`39`、`52`、`65`、`78`、`91`、`104`、`117`、`130`、`143`、`156`、`169`、`182`、`195`、`208`、`221`、`234`、`255`（中间误多发了一条 `SET R 225`，实际收到 21 条回执）。
- 回执是否全部按顺序出现：是，21 条 `OK R=...` 按顺序出现，无丢行。
- 灯光有没有卡顿/熄灭/乱跳：无；第一条 `SET R` 会按静态优先设计关闭呼吸，之后是静态亮度更新，属预期行为。
- 如果丢字符，我怎么调整的：本次未丢。`LOOP_MS = 5`，115200 下 5ms 约 57 字节，20 条短指令分几轮取完；若真丢，先减小 `LOOP_MS`，并检查 `on_tick` 里没有慢操作。

## 串口与波形并用

- 波形由谁产生：`on_tick` 定时器中断，`TICK_MS = 1`、`TICKS = 20` → 50Hz；回调 5 行，只读 duty 并翻转引脚。
- 串口解析在主循环还是中断：主循环（`pump_input` → `feed` → `handle_command` → `send`；`advance_breathe` 也在主循环）；中断只负责 PWM。
- 为什么发送回执变慢不会让 PWM 抖：定时器中断每 1ms 抢占 CPU，独立于主循环；回调用 `d = duty` 取引用快照，串口/打印耗时不影响中断更新引脚。
- `BREATHE OFF` 是怎么“定格”的：`set_static`/`do_breathe` 把 `breathe_on` 置 False；`advance_breathe()` 直接 `return`，duty 停在最后计算值；定时器继续用这个 duty 产生 PWM。

## 最终自查结果

- `python -m py_compile main.py`：通过。
- `python selftest.py`：**45 passed, 0 failed**（覆盖 USB/UART、R/O/W/H/?、ECHO、超长帧只报一次、恢复、32 字节边界、20 条顺序、CRLF、坏 UTF-8）。
- `python -m json.tool diagram.json`：OK。
- `on_tick` 5 行，无 `sleep`/`print`；常量在文件开头并有注释；`STATIC`/`VERBS` + `.get()` 查表；`uart.any()`/`poller.poll(0)` 非阻塞。
- Wokwi 仿真：欢迎信息、单字符、SET/BREATHE/STATUS、脏数据、呼吸、20 条压力测试、超长帧报错 + `STATUS` 恢复均通过。
- 待真实硬件：UART0（GP0/GP1、115200）、9600 乱码演示；Wokwi 无法复现，原因见 README 与上文偏差说明。

## 总结

1. 串口是字节流，我用 `rxbuf` 跨多次读取累积，遇到 `\n`/`\r` 才 `end_frame`；解码、`strip()` 后一帧只调用一次 `handle_command`，空帧被 `if line:` 忽略。
2. 结尾符负责“消息到哪儿结束”，支持变长多参数指令；最大长度负责“缓冲区多大就放弃”，防止无限吃内存，并在超长时只报一次错、丢弃到下一个结尾符后恢复。两者缺一不可。
3. 接收用非阻塞轮询：`poll(0)`/`uart.any()` 立即返回，没数据继续呼吸和别的活；阻塞 `read` 会让主循环停摆，呼吸节奏和指令响应都受影响。
4. `print()` 走 USB CDC（TinyUSB），`uart.write()` 走 UART0 的 GP0；`USE_UART` 只切换收发通道，协议解析和指令表两条通道共用。
5. 波特率不一致时，接收方按自己的速率采样，起始位同步后采样点逐位漂移，帧错位后字节全乱。Wokwi 的虚拟监视器/USB CDC 不做真实位级采样、会自动识别波特率，所以复现不了。
6. 静态颜色优先：`set_static` 先 `breathe_on = False` 再 `set_duty`，所以 `SET`/颜色指令立即停呼吸并定格；`BREATHE ON` 从当前 `phase` 继续。这样指令响应可预测，状态也能用 `STATUS` 读到。
7. Wokwi 的 MicroPython 在 `machine.UART(...)` 构造函数里卡死，是仿真器限制；仿真用 USB CDC（`USE_UART=False`），硬件用 UART0 115200（`USE_UART=True`），同一套协议和解析代码，分两条通道验收。
8. 真正学会的是：把字节流按行切成指令、用非阻塞主循环保持响应、把波形留给定时器中断、以及用结尾符 + 最大长度让协议“可解析、可恢复、不会被打爆”。
