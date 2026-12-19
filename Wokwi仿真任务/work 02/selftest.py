"""work2 PC 侧自测：不需要 Wokwi，也不访问真实硬件。

用法（在 work 02 目录）：
    python selftest.py

用假的 machine.Pin / time.sleep_us 加载同目录的 main.py，验证：
  - PWM 常量：T_MS=20、N=100、STEP_US=200
  - frame(0/50/100) 的高低电平份数
  - 每份延时使用 sleep_us，而不是 sleep_ms
"""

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


machine = types.ModuleType("machine")
machine.Pin = FakePin
sys.modules["machine"] = machine

time_mod = types.ModuleType("time")
time_mod.sleep_us = lambda us: None
sys.modules["time"] = time_mod


def load():
    with open(MAIN, "r", encoding="utf-8") as fh:
        src = fh.read()
    cut = src.index("\nwhile True:")
    ns = {"__name__": "work2_main"}
    exec(compile(src[:cut], MAIN, "exec"), ns)
    return ns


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


def sample_frame(ns, duty):
    samples = []

    def fake_sleep(us):
        samples.append((us, ns["led"].value()))

    ns["time"].sleep_us = fake_sleep
    ns["frame"](duty)
    return samples


ns = load()
check("T_MS", ns["T_MS"] == 20, ns["T_MS"])
check("N", ns["N"] == 100, ns["N"])
check("STEP_US", ns["STEP_US"] == 200, ns["STEP_US"])
check("led pin GP10", ns["led"].p == 10, ns["led"].p)

off = sample_frame(ns, 0)
check("duty 0 length", len(off) == 100, len(off))
check("duty 0 all off", all(v == 0 for _, v in off), off[:5])
check("duty 0 step", all(us == 200 for us, _ in off), off[:3])

half = sample_frame(ns, 50)
check("duty 50 on count", sum(v for _, v in half) == 50, sum(v for _, v in half))
check("duty 50 first half on", all(v == 1 for _, v in half[:50]))
check("duty 50 second half off", all(v == 0 for _, v in half[50:]))

full = sample_frame(ns, 100)
check("duty 100 all on", all(v == 1 for _, v in full), full[:5])

print("\n%d passed, %d failed" % (passed, failed))
sys.exit(1 if failed else 0)
