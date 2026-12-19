"""work3 PC 侧自测：不需要 Wokwi，也不访问真实硬件。

用法（在 work 03 目录）：
    python selftest.py

用假的 machine.Pin / Timer 加载同目录的 main.py，验证：
  - TICKS=20 对应 50Hz
  - 回调按占空比输出高低电平
  - 三路计数器互相独立
  - 回调不超过 10 行，且不含 sleep / print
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


class FakeTimer:
    PERIODIC = 1
    ONE_SHOT = 2
    inits = []

    def init(self, **kw):
        FakeTimer.inits.append(kw)
        self.kw = kw


machine = types.ModuleType("machine")
machine.Pin = FakePin
machine.Timer = FakeTimer
sys.modules["machine"] = machine

time_mod = types.ModuleType("time")
time_mod.sleep_ms = lambda ms: None
time_mod.ticks_ms = lambda: 0
time_mod.ticks_diff = lambda now, last: now - last
sys.modules["time"] = time_mod


def load():
    with open(MAIN, "r", encoding="utf-8") as fh:
        src = fh.read()
    cut = src.index("\ntimer = Timer()")
    ns = {"__name__": "work3_main"}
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


def count_high(ns, ticks):
    highs = [0, 0, 0]
    for _ in range(ticks):
        ns["on_tick"](None)
        for k in range(3):
            highs[k] += ns["leds"][k].value()
    return highs


ns = load()
check("TICK_MS", ns["TICK_MS"] == 1, ns["TICK_MS"])
check("TICKS 50Hz", ns["TICKS"] == 20, ns["TICKS"])
check("led pins", tuple(led.p for led in ns["leds"]) == (10, 11, 12),
      tuple(led.p for led in ns["leds"]))
with open(MAIN, "r", encoding="utf-8") as fh:
    src = fh.read().splitlines()
start = next(i for i, line in enumerate(src) if line.startswith("def on_tick"))
body = []
for line in src[start + 1:]:
    if line.startswith("def ") or (line and not line.startswith(" ") and not line.startswith("\t")):
        break
    if line.strip():
        body.append(line)
check("callback <= 10 lines", len(body) <= 10, len(body))
check("callback has no sleep/print",
      all("sleep" not in line and "print" not in line for line in body), body)

ns["set_duty"](0, 0, 0)
check("duty 0 all off", count_high(ns, 20) == [0, 0, 0])

ns["counters"][:] = [0, 0, 0]
ns["set_duty"](100, 100, 100)
check("duty 100 all on", count_high(ns, 20) == [20, 20, 20])

ns["counters"][:] = [0, 0, 0]
ns["set_duty"](50, 0, 100)
highs = count_high(ns, 20)
check("independent duties", highs == [10, 0, 20], highs)

print("\n%d passed, %d failed" % (passed, failed))
sys.exit(1 if failed else 0)
