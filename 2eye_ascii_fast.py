import sys
import time
import random
import numpy as np
import cv2
from picamera2 import Picamera2

CAP_W, CAP_H = 320, 240    # разрешение захвата: меньше = быстрее
COLS, ROWS = 100, 40       # размер глаза в символах (терминал не меньше 100x42)
THRESH = 20                # порог движения
MIN_AREA = 120             # минимальная площадь движения на уменьшенном кадре
FLIP = True                # зеркало: движение слева -> зрачок слева
SMOOTH = 0.2               # плавность зрачка

# Тёмная палитра: индекс -> (символ, код цвета 256-color)
CHARS = [' ', '.', ':', '+', '#', '@', '-']
COLORS = [0, 240, 238, 24, 17, 232, 236]

cx, cy = COLS / 2, ROWS / 2
ax, ay = COLS * 0.4, ROWS * 0.45
R, C = np.mgrid[0:ROWS, 0:COLS]
DX = C - cx
DY = R - cy
INSIDE = (DX / ax) ** 2 + (DY / ay) ** 2 <= 1
EDGE = (DX / ax) ** 2 + (DY / ay) ** 2 > 0.6

picam2 = Picamera2()
picam2.configure(picam2.create_video_configuration(
    main={"size": (CAP_W, CAP_H), "format": "RGB888"}))
picam2.start()

prev_gray = None
px, py = 0.0, 0.0
blink_start = None
next_blink = time.time() + random.uniform(2.5, 5.0)

def motion_target(frame):
    global prev_gray
    gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
    gray = cv2.GaussianBlur(gray, (9, 9), 0)
    if prev_gray is None:
        prev_gray = gray
        return None
    diff = cv2.absdiff(prev_gray, gray)
    prev_gray = gray
    _, mask = cv2.threshold(diff, THRESH, 255, cv2.THRESH_BINARY)
    m = cv2.moments(mask, binaryImage=True)
    if m["m00"] < MIN_AREA:
        return None
    nx = (m["m10"] / m["m00"]) / CAP_W * 2 - 1
    ny = (m["m01"] / m["m00"]) / CAP_H * 2 - 1
    return nx, ny

def build_frame(ox, oy, closed):
    ay_eff = max(1.0, ay * (1 - closed))
    inside = (DX / ax) ** 2 + (DY / ay_eff) ** 2 <= 1
    edge = (DX / ax) ** 2 + (DY / ay_eff) ** 2 > 0.6
    idx = np.zeros((ROWS, COLS), dtype=np.int8)
    idx[inside] = 1
    idx[inside & edge] = 2

    ir = 9.0
    ix = cx + ox * (ax - ir)
    iy = cy + oy * (ay_eff - ir * 0.5)
    d = np.sqrt((C - ix) ** 2 + (2 * (R - iy)) ** 2)
    iris = inside & (d <= ir)
    idx[iris] = 3
    idx[iris & (d <= ir * 0.6)] = 4
    idx[iris & (d <= ir * 0.3)] = 5

    if closed > 0.8:
        idx[:] = 0
        idx[int(cy), inside[int(cy)]] = 6

    lines = []
    for r in range(ROWS):
        row = []
        for c in range(COLS):
            i = idx[r, c]
            if i == 0:
                row.append(' ')
            else:
                row.append(f"\x1b[38;5;{COLORS[i]}m{CHARS[i]}")
        lines.append(''.join(row) + "\x1b[0m")
    return "\n".join(lines)

sys.stdout.write("\x1b[?25l\x1b[2J")
frames, t_fps = 0, time.time()
fps = 0.0
try:
    while True:
        frame = picam2.capture_array()
        if FLIP:
            frame = cv2.flip(frame, 1)

        target = motion_target(frame)
        tx, ty = target if target else (0.0, 0.0)
        px += (tx - px) * SMOOTH
        py += (ty - py) * SMOOTH

        now = time.time()
        closed = 0.0
        if blink_start is None and now >= next_blink:
            blink_start = now
        if blink_start is not None:
            t = (now - blink_start) / 0.15
            if t >= 1:
                blink_start = None
                next_blink = now + random.uniform(2.5, 5.0)
            else:
                closed = 1 - abs(2 * t - 1)

        screen = build_frame(px, py, closed)
        frames += 1
        if now - t_fps >= 1.0:
            fps = frames / (now - t_fps)
            frames, t_fps = 0, now
        sys.stdout.write("\x1b[H" + screen + f"\n\x1b[38;5;238mFPS: {fps:4.1f}  (Ctrl+C - выход)\x1b[0m")
        sys.stdout.flush()
finally:
    sys.stdout.write("\x1b[?25h\x1b[0m\n")
    picam2.stop()
