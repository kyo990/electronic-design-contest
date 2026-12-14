# K210 work 01：摄像头找颜色（色块检测 + 像素尺寸测量）
# 硬件：Sipeed MAIX Bit（FT2232D 批次，16MB flash）；固件：MaixPy v0.6.2-85-g23d09fbcc；IDE：MaixPy 0.2.5
# 阈值标定条件：室内米色灯光、晚上、手机红色图片；换光照或目标需用色块工具重新标定

import sensor, time, lcd

# 摄像头配置
PIXFORMAT = sensor.RGB565       # 彩色格式，找红色必须用
FRAMESIZE = sensor.QVGA         # 320x240，与 2.4 寸屏 1:1
SKIP_FRAMES_MS = 2000           # 启动跳过时长（毫秒），等自动曝光/白平衡稳定

# 红色 LAB 阈值与 find_blobs 参数
RED_THRESHOLD = (61, 100, 36, 127, 27, 127)
PIXELS_THRESHOLD = 100          # 实际像素数下限（像素）
AREA_THRESHOLD = 100            # 外接矩形面积下限（像素^2）
MERGE = True                    # 合并相邻色块（反光/阴影打碎时）
MARGIN = 20                     # 合并允许的间距（像素）

# 屏幕绘制参数
DRAW_COLOR = (255, 0, 0)        # 外接矩形颜色
DRAW_THICKNESS = 2              # 框线粗细（像素）
CROSS_COLOR = (0, 255, 0)       # 质心十字颜色
CROSS_SIZE = 5                  # 十字大小（像素）
TEXT_COLOR = (255, 255, 255)    # 尺寸文字颜色
TEXT_OFFSET_Y = 12              # 文字相对框顶的偏移（像素）

lcd.init()

sensor.reset()
sensor.set_pixformat(PIXFORMAT)
sensor.set_framesize(FRAMESIZE)
sensor.skip_frames(time=SKIP_FRAMES_MS)

# 锁定当前曝光/白平衡/增益，减少自动调整导致的阈值漂移
sensor.set_auto_exposure(False)
sensor.set_auto_whitebal(False)
sensor.set_auto_gain(False)

clock = time.clock()

while True:
    clock.tick()
    img = sensor.snapshot()

    blobs = img.find_blobs([RED_THRESHOLD],
                           pixels_threshold=PIXELS_THRESHOLD,
                           area_threshold=AREA_THRESHOLD,
                           merge=MERGE,
                           margin=MARGIN)

    if blobs:
        b = max(blobs, key=lambda x: x.pixels())
        w = b.w()
        h = b.h()
        pixels = b.pixels()
        area = w * h
        density = pixels / float(area) if area else 0.0

        img.draw_rectangle(b.rect(), color=DRAW_COLOR, thickness=DRAW_THICKNESS)
        img.draw_cross(b.cx(), b.cy(), color=CROSS_COLOR, size=CROSS_SIZE)
        img.draw_string(b.x(), max(0, b.y() - TEXT_OFFSET_Y),
                        "w=%d h=%d" % (w, h), color=TEXT_COLOR)

        stat = ("blobs=%d w=%d h=%d pixels=%d area=%d density=%.2f" %
                (len(blobs), w, h, pixels, area, density))
    else:
        stat = "blobs=0"

    lcd.display(img)
    print("%s fps=%.1f" % (stat, clock.fps()))
