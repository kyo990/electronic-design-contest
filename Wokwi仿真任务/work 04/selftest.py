"""work4 PC 侧协议自测：不需要 Wokwi，也不访问真实硬件。

用法（在 work 04 目录）：
    python selftest.py

用假的 machine / select / stdin 加载同目录的 main.py，分别验证：
  - USE_UART = False 的 USB CDC 路径
  - USE_UART = True  的 UART0 路径

最后一行为 “45 passed, 0 failed” 即通过。它只验证协议逻辑，
不能替代 Wokwi 的在线验收和真实硬件的 UART 验收。
"""

import contextlib
import importlib.util
import io
import os
import sys
import types

MAIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py")


class FakePin:
    OUT = 1

    def __init__(self, p, mode=None):
        self.p = p
        self.v = 0

    def value(self, v=None):
        if v is None:
            return self.v
        self.v = v


class FakeTimer:
    PERIODIC = 1
    ONE_SHOT = 2

    def init(self, **kw):
        self.kw = kw


class FakeUART:
    def __init__(self, *a, **kw):
        self.out = bytearray()
        self.rx = bytearray()
        self.kw = kw

    def write(self, b):
        self.out.extend(b)

    def any(self):
        return len(self.rx)

    def read(self, n=None):
        if n is None:
            n = len(self.rx)
        d = bytes(self.rx[:n])
        del self.rx[:n]
        return d


machine = types.ModuleType("machine")
machine.Pin = FakePin
machine.Timer = FakeTimer
machine.UART = FakeUART
sys.modules["machine"] = machine


class FakeStdin:
    def __init__(self):
        self.buf = ""

    def read(self, n=1):
        if not self.buf:
            return None
        ch = self.buf[0]
        self.buf = self.buf[1:]
        return ch


STDIN = FakeStdin()
sys.stdin = STDIN


class FakePoller:
    def register(self, obj, ev):
        pass

    def poll(self, timeout=0):
        return [1] if STDIN.buf else []


select_mod = types.ModuleType("select")
select_mod.POLLIN = 1
select_mod.poll = lambda: FakePoller()
sys.modules["select"] = select_mod


def load(name):
    spec = importlib.util.spec_from_file_location(name, MAIN)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


passed = 0
failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print("PASS", name)
    else:
        failed += 1
        print("FAIL", name, detail)


def usb_cmd(m, text):
    STDIN.buf = text
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        m.pump_input()
    return buf.getvalue()


def run_usb_tests():
    mod = load("work4_usb")

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        mod.setup()
    o = buf.getvalue()
    check("USB setup welcome", "Pico RGB USB ready" in o and "baud=115200" in o, o)
    check("USB setup help", "STATUS" in o and "BREATHE ON|OFF" in o, o)
    check("USB path does not build UART", mod.uart is None, mod.uart)

    check("USB R", usb_cmd(mod, "R\n") == "OK R=255 G=0 B=0\n")
    check("USB R duty", mod.duty == [255, 0, 0], mod.duty)
    check("USB R disables breathe", mod.breathe_on is False)

    check("USB O", usb_cmd(mod, "O\n") == "OK R=0 G=0 B=0\n")
    check("USB O duty", mod.duty == [0, 0, 0], mod.duty)
    check("USB W", usb_cmd(mod, "W\n") == "OK R=255 G=255 B=255\n")
    help_out = usb_cmd(mod, "H\n")
    check("USB H", "STATUS" in help_out and "SET R|G|B 0-255" in help_out, help_out)
    q_out = usb_cmd(mod, "?\n")
    check("USB ?", "BREATHE ON|OFF" in q_out, q_out)
    check("USB restore R", usb_cmd(mod, "R\n") == "OK R=255 G=0 B=0\n")

    check("USB SET G", usb_cmd(mod, "SET G 128\n") == "OK G=128\n")
    check("USB SET G duty", mod.duty == [255, 128, 0], mod.duty)
    check("USB STATUS", usb_cmd(mod, "STATUS\n") == "OK R=255 G=128 B=0 BREATHE=OFF\n")

    cases = [
        ("SET R abc\n", "ERR bad value: abc\n"),
        ("SET X 100\n", "ERR bad channel: X\n"),
        ("SET R 300\n", "ERR range: 300\n"),
        ("SET R\n", "ERR usage: SET R|G|B 0-255\n"),
        ("FOO\n", "ERR unknown: FOO\n"),
        ("x\n", "ERR unknown: x\n"),
        ("BREATHE maybe\n", "ERR usage: BREATHE ON|OFF\n"),
    ]
    for raw, want in cases:
        got = usb_cmd(mod, raw)
        check("USB error " + repr(raw), got == want, got)

    check("USB lowercase SET", usb_cmd(mod, "set b 7\n") == "OK B=7\n")
    check("USB BREATHE ON reply", usb_cmd(mod, "BREATHE ON\n") == "OK BREATHE=ON\n")
    check("USB BREATHE ON state", mod.breathe_on is True)
    mod.advance_breathe()
    d1 = list(mod.duty)
    mod.advance_breathe()
    d2 = list(mod.duty)
    check("USB breathing advances", d1 != d2, (d1, d2))
    check("USB BREATHE OFF reply", usb_cmd(mod, "BREATHE OFF\n") == "OK BREATHE=OFF\n")
    d3 = list(mod.duty)
    mod.advance_breathe()
    mod.advance_breathe()
    check("USB BREATHE OFF freezes", mod.duty == d3, (d3, mod.duty))

    check("USB frame too long once", usb_cmd(mod, "X" * 33 + "\n").count("ERR frame too long") == 1)
    check("USB recover after long", usb_cmd(mod, "STATUS\n").startswith("OK R="))
    check("USB 32-byte frame", usb_cmd(mod, "STATUS" + " " * 26 + "\n").startswith("OK R="))

    cmds = "".join("SET R %d\n" % i for i in range(20))
    out = usb_cmd(mod, cmds)
    lines = out.strip().split("\n")
    check("USB 20 commands all replied", len(lines) == 20, lines)
    check("USB 20 commands in order", lines == ["OK R=%d" % i for i in range(20)], lines)

    check("USB CRLF", usb_cmd(mod, "R\r\n") == "OK R=255 G=0 B=0\n")

    # 非法 UTF-8：USB 路径按字符读，用字节层直接喂
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        mod.feed(bytes([0xFF, 10]))
    check("USB bad utf-8 frame", buf.getvalue() == "ERR bad frame\n", buf.getvalue())

    mod.ECHO = True
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        mod.feed(b"R\n")
    check("USB echo mode", buf.getvalue().startswith("R\nOK R=255 G=0 B=0\n"), buf.getvalue())
    mod.ECHO = False

    mod.set_duty(255, 255, 255)
    cb = mod.timer.kw["callback"]
    for _ in range(20):
        cb(None)
    check("USB timer full on", all(p.v == 1 for p in mod.leds), [p.v for p in mod.leds])
    mod.set_duty(0, 0, 0)
    for _ in range(20):
        cb(None)
    check("USB timer full off", all(p.v == 0 for p in mod.leds), [p.v for p in mod.leds])

    check("handle_command exists", callable(getattr(mod, "handle_command", None)))


def run_uart_tests():
    mod = load("work4_uart")
    mod.USE_UART = True
    mod.setup()
    check("UART path builds UART", isinstance(mod.uart, FakeUART))
    check("UART baudrate", mod.uart.kw.get("baudrate") == 115200, mod.uart.kw)
    welcome = mod.uart.out.decode()
    check("UART setup welcome", "Pico RGB UART ready" in welcome, welcome)

    mod.uart.out = bytearray()
    mod.uart.rx.extend(b"SET G 200\n")
    mod.pump_input()
    check("UART pump_input", mod.uart.out.decode() == "OK G=200\n", mod.uart.out)
    check("UART duty", mod.duty[1] == 200 and mod.duty[0] == 0, mod.duty)

    mod.uart.out = bytearray()
    mod.uart.rx.extend(b"R\n")
    mod.pump_input()
    check("UART R", mod.uart.out.decode() == "OK R=255 G=0 B=0\n", mod.uart.out)


run_usb_tests()
run_uart_tests()

print("\n%d passed, %d failed" % (passed, failed))
sys.exit(1 if failed else 0)
