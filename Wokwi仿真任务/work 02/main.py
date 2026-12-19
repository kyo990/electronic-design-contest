# work2：软件 PWM 呼吸灯（红灯接 GP10，串 220Ω）
from machine import Pin
import time

DUTY_STEP = 1              # 每帧 duty 变化 1 个百分点；改大呼吸更快、台阶更粗
T_MS = 20                  # PWM 周期 20ms，对应 50Hz
N = 100                    # 一个周期切成 100 份，亮度有 0~100 共 101 档
STEP_US = T_MS * 1000 // N  # 每份时长：200µs（0.2ms）
led = Pin(10, Pin.OUT)      # 红灯：GP10，串 220Ω


def frame(duty):
    # duty 是 0~100 的百分比；折算成本周期前多少份输出高电平
    on = duty * N // 100
    for i in range(N):
        # 前 on 份输出高电平（灯亮），其余输出低电平（灯灭）
        # 条件表达式写成一行，不用 if/else 两段
        led.value(1 if i < on else 0)
        # 每份 0.2ms；毫秒级延时只接受整数毫秒，所以用微秒级
        time.sleep_us(STEP_US)


while True:
    # 上升：duty 0 -> 100，灯由暗到亮；右端 101 不包含，才能取到 100
    for duty in range(0, 101, DUTY_STEP):
        frame(duty)
    # 下降：duty 100 -> 0，灯由亮到暗；终点 -1 才能取到 0
    for duty in range(100, -1, -DUTY_STEP):
        frame(duty)
