# k210 work01 - By: Zhang - 周四 12月 10 2026

import sensor, image, time, lcd

lcd.init()
PIXFORMAT = sensor.RGB565
FRAMESIZE = sensor.QVGA
RED_THRESHOLD = (61, 100, 36, 127, 27, 127)
PIXELS_THRESHOLD = 100
AREA_THRESHOLD = 100
MERGE = True
MARGIN = 20

sensor.reset()
sensor.set_pixformat(PIXFORMAT)
sensor.set_framesize(FRAMESIZE)
sensor.skip_frames(time = 2000)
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

        img.draw_rectangle(b.rect(), color=(255, 0, 0), thickness=2)
        img.draw_cross(b.cx(), b.cy(), color=(0, 255, 0), size=5)
        img.draw_string(b.x(), max(0, b.y() - 12), "w=%d h=%d" % (w, h), color=(255, 255, 255))

        print("w=%d h=%d pixels=%d area=%d density=%.2f" %
              (w, h, pixels, area, pixels / float(area)))

    lcd.display(img)
    print("blobs=%d" % len(blobs))
    print("fps=%.1f" % clock.fps())

