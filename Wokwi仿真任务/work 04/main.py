# work4 最终实现：串口指令遥控 RGB 灯 + 定时器中断呼吸
# 对应《闯关指南.md》第 0–8 关。
#
# 运行通道：
#   USE_UART = False -> USB CDC 串口（Wokwi 仿真用；print 输出，select.poll 接收）
#   USE_UART = True  -> UART0（真实硬件：GP0=TX、GP1=RX、115200）
# 协议解析、指令表、帧处理两种通道完全共用，只有收发这一层不同。
#
# 为什么仿真默认用 USB CDC：Wokwi 的 Pico MicroPython 固件里，
# machine.UART 的构造函数会卡死不返回（UART0/UART1、多个固件版本均可复现）。
# 因此仿真阶段用 USB 串口验证协议，UART 版本代码保留，插上真实板子时
# 把 USE_UART 改成 True 即可。

import sys
import time
from machine import Pin, Timer

# ---------------- 通道选择 ----------------
USE_UART = False         # Wokwi 仿真用 False；真实硬件改成 True

# ---------------- 串口参数 ----------------
UART_ID = 0              # UART0：TX=GP0，RX=GP1
BAUD = 115200            # 任务书统一波特率
MAX_FRAME = 32           # 一帧最多 32 字节（不含结尾的 \n）
ECHO = False             # 任务一验收时改成 True：逐字符原样回显
LOOP_MS = 5              # 主循环每一轮停多久，毫秒

# ---------------- PWM / 呼吸参数（沿用 work3）----------------
TICK_MS = 1              # 定时器中断周期，毫秒
TICKS = 20               # 一个 PWM 周期的 tick 数（20 → 50Hz）
PHASE_STEP = 1           # 呼吸相位每轮前进多少
PHASE_OFFSETS = (0, 85, 170)   # 三路错开约 1/3 周期
MAX_DUTY = 255           # 占空比范围 0~255

LED_PINS = (10, 11, 12)  # GP10=红，GP11=绿，GP12=蓝

# ---------------- 全局状态 ----------------
leds = []
counters = [0, 0, 0]
duty = [0, 0, 0]         # 当前三路占空比，0~255
breathe_on = True        # 上电默认开启呼吸
phase = 0                # 呼吸相位，0~255
uart = None
poller = None
timer = None
rxbuf = bytearray()      # 当前帧的字节缓冲
overflow = False         # 当前帧是否已判定超长


def send(text):
    # 仿真走 USB CDC（print），硬件走 UART0
    if USE_UART:
        uart.write((text + "\n").encode())
    else:
        print(text)


def echo_byte(byte):
    # 逐字符回显：通道跟着 USE_UART 走
    if not ECHO:
        return
    if USE_UART:
        uart.write(bytes([byte]))
    else:
        sys.stdout.write(chr(byte))


def set_duty(r, g, b):
    global duty
    # 换一个新列表：回调要么看到旧值，要么看到新值，不会读到一半
    duty = [r, g, b]


def set_static(r, g, b):
    global breathe_on
    breathe_on = False
    set_duty(r, g, b)


def tri(x):
    # x 取 0~255，输出约 0→255→0 的三角波
    return MAX_DUTY - abs(2 * x - MAX_DUTY)


def advance_breathe():
    global phase
    if not breathe_on:
        return
    phase = (phase + PHASE_STEP) % 256
    set_duty(tri((phase + PHASE_OFFSETS[0]) % 256),
             tri((phase + PHASE_OFFSETS[1]) % 256),
             tri((phase + PHASE_OFFSETS[2]) % 256))


def on_tick(timer):
    d = duty
    for k in range(3):
        counters[k] = (counters[k] + 1) % TICKS
        leds[k].value(1 if counters[k] < d[k] * TICKS // MAX_DUTY else 0)


def send_help():
    send("board=Raspberry Pi Pico baud=%d" % BAUD)
    send("R/G/B static, O off, W white, H/? help")
    send("SET R|G|B 0-255")
    send("BREATHE ON|OFF")
    send("STATUS")


# 单字符指令查表：字符 -> (红, 绿, 蓝)，0~255
STATIC = {
    'R': (255, 0, 0),
    'G': (0, 255, 0),
    'B': (0, 0, 255),
    'O': (0, 0, 0),
    'W': (255, 255, 255),
}


def handle_single(cmd):
    color = STATIC.get(cmd)
    if color is not None:
        set_static(color[0], color[1], color[2])
        send("OK R=%d G=%d B=%d" % color)
        return True
    if cmd == 'H' or cmd == '?':
        send_help()
        return True
    return False


def do_set(parts):
    if len(parts) != 3:
        send("ERR usage: SET R|G|B 0-255")
        return
    ch = parts[1].upper()
    if ch != 'R' and ch != 'G' and ch != 'B':
        send("ERR bad channel: " + parts[1])
        return
    try:
        val = int(parts[2])
    except ValueError:
        send("ERR bad value: " + parts[2])
        return
    if val < 0 or val > MAX_DUTY:
        send("ERR range: " + parts[2])
        return
    r, g, b = duty
    if ch == 'R':
        r = val
    elif ch == 'G':
        g = val
    else:
        b = val
    set_static(r, g, b)
    send("OK %s=%d" % (ch, val))


def do_breathe(parts):
    global breathe_on
    if len(parts) != 2:
        send("ERR usage: BREATHE ON|OFF")
        return
    arg = parts[1].upper()
    if arg == 'ON':
        breathe_on = True
    elif arg == 'OFF':
        breathe_on = False
    else:
        send("ERR usage: BREATHE ON|OFF")
        return
    send("OK BREATHE=" + arg)


def do_status(parts):
    state = "ON" if breathe_on else "OFF"
    send("OK R=%d G=%d B=%d BREATHE=%s" % (duty[0], duty[1], duty[2], state))


# 多参数指令查表：动词 -> 处理函数
VERBS = {
    'SET': do_set,
    'BREATHE': do_breathe,
    'STATUS': do_status,
}


def handle_command(cmd):
    # 串口解析的唯一入口：单字符查 STATIC，多参数查 VERBS
    parts = cmd.split()
    head = parts[0]
    if len(parts) == 1 and len(head) == 1:
        if not handle_single(head.upper()):
            send("ERR unknown: " + head)
        return
    handler = VERBS.get(head.upper())
    if handler:
        handler(parts)
    else:
        send("ERR unknown: " + head)


def reset_frame():
    global rxbuf, overflow
    rxbuf = bytearray()
    overflow = False


def end_frame():
    # 收到 \n 或 \r：结束当前帧
    if overflow:
        reset_frame()
        return
    try:
        line = bytes(rxbuf).decode().strip()
    except UnicodeError:
        reset_frame()
        send("ERR bad frame")
        return
    reset_frame()
    if line:
        handle_command(line)


def add_byte(byte):
    global rxbuf, overflow
    if overflow:
        return
    if len(rxbuf) >= MAX_FRAME:
        # 超过 32 字节还没见到 \n：报一次错，然后丢弃到下一个 \n
        overflow = True
        rxbuf = bytearray()
        send("ERR frame too long")
    else:
        rxbuf.append(byte)


def feed(data):
    for byte in data:
        echo_byte(byte)
        if byte == 10 or byte == 13:    # \n 或 \r：一帧结束，兼容 LF/CR/CRLF
            end_frame()
        else:
            add_byte(byte)


def pump_input():
    # 非阻塞：UART 用 any()/read()，USB 用 select.poll + read(1)
    if USE_UART:
        n = uart.any()
        if n:
            data = uart.read(n)
            if data:
                feed(data)
        return
    while poller.poll(0):
        ch = sys.stdin.read(1)
        if not ch:
            break
        feed(ch.encode())


def setup():
    global uart, poller, leds, timer
    leds = [Pin(p, Pin.OUT) for p in LED_PINS]
    if USE_UART:
        from machine import UART
        uart = UART(UART_ID, baudrate=BAUD)
    else:
        import select
        poller = select.poll()
        poller.register(sys.stdin, select.POLLIN)
    timer = Timer()
    timer.init(period=TICK_MS, mode=Timer.PERIODIC, callback=on_tick)
    if USE_UART:
        send("Pico RGB UART ready | Raspberry Pi Pico @ %d baud" % BAUD)
    else:
        send("Pico RGB USB ready | Raspberry Pi Pico @ %d baud" % BAUD)
    send_help()


if __name__ == "__main__":
    setup()
    while True:
        pump_input()
        advance_breathe()
        time.sleep_ms(LOOP_MS)
