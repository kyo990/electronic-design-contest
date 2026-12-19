"""work1 PC 侧自测：不需要 Wokwi，也不访问真实硬件。

用法（在 work 01 目录）：
    python selftest.py

用假的 machine.Pin / time.sleep 加载同目录的 main.py，验证：
  - 引脚映射 GP10/11/12
  - 单色、全亮/全灭、两两混色的输出顺序
  - set_all / show 会真正写到三个引脚
"""

import os
import sys
import types

MAIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py")


class FakePin:
    OUT = 1
    pins = []

    def __init__(self, p, mode=None):
        self.p = p
        self.v = 0
        FakePin.pins.append(self)

    def value(self, v=None):
        if v is None:
            return self.v
        self.v = v


machine = types.ModuleType("machine")
machine.Pin = FakePin
sys.modules["machine"] = machine

sleeps = []
time_mod = types.ModuleType("time")
time_mod.sleep = lambda seconds: sleeps.append(seconds)
sys.modules["time"] = time_mod


def load():
    with open(MAIN, "r", encoding="utf-8") as fh:
        src = fh.read()
    cut = src.index("\nwhile True:")
    ns = {"__name__": "work1_main"}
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


def pin_values(ns):
    return tuple(pin.value() for pin in ns["PINS"])


ns = load()
check("pin map GP10/11/12", tuple(pin.p for pin in ns["PINS"]) == (10, 11, 12),
      tuple(pin.p for pin in ns["PINS"]))
check("single colors", ns["SINGLE"] == ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
check("pair colors", ns["PAIRS"] == ((1, 1, 0), (0, 1, 1), (1, 0, 1)))
check("delay default", ns["DELAY"] == 1, ns["DELAY"])

ns["set_all"](1)
check("set_all on", pin_values(ns) == (1, 1, 1), pin_values(ns))
ns["set_all"](0)
check("set_all off", pin_values(ns) == (0, 0, 0), pin_values(ns))

sleeps[:] = []
ns["show"]((1, 0, 0))
check("show red then off", pin_values(ns) == (0, 0, 0), pin_values(ns))
check("show waits DELAY", sleeps == [ns["DELAY"]], sleeps)

print("\n%d passed, %d failed" % (passed, failed))
sys.exit(1 if failed else 0)
