import cv2
import numpy as np
import random
import time
from picamera2 import Picamera2

W, H = 640, 480            # размер кадра камеры
EYE_W, EYE_H = 800, 500    # размер окна с глазом
MIN_AREA = 800             # минимальная площадь движения, пикселей (меньше = шум)
THRESH = 25                # порог разницы кадров
FLIP = True                # зеркалить камеру (True: движение слева -> зрачок слева)
SMOOTH = 0.12              # плавность движения зрачка (0..1)
MAX_OFFSET = 0.6           # максимальное смещение зрачка относительно радиуса радужки

picam2 = Picamera2()
picam2.configure(picam2.create_video_configuration(main={"size": (W, H), "format": "RGB888"}))
picam2.start()

prev_gray = None
px, py = 0.0, 0.0          # текущая позиция зрачка, -1..1
blink_start = None
next_blink = time.time() + random.uniform(2.5, 5.0)

def motion_target(frame_gray):
    """Возвращает нормализованный центр движения (-1..1) или None, если движения нет."""
    global prev_gray
    gray = cv2.GaussianBlur(frame_gray, (21, 21), 0)
    if prev_gray is None:
        prev_gray = gray
        return None
    diff = cv2.absdiff(prev_gray, gray)
    prev_gray = gray
    _, mask = cv2.threshold(diff, THRESH, 255, cv2.THRESH_BINARY)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    m = cv2.moments(mask, binaryImage=True)
    if m["m00"] < MIN_AREA:
        return None
    cx = m["m10"] / m["m00"]
    cy = m["m01"] / m["m00"]
    nx = (cx / W) * 2 - 1
    ny = (cy / H) * 2 - 1
    return nx, ny

def draw_eye(canvas, ox, oy, closed):
    cx, cy = EYE_W // 2, EYE_H // 2
    rx, ry = 300, 180
    ry_eff = max(4, int(ry * (1 - closed)))
    # белок глаза
    cv2.ellipse(canvas, (cx, cy), (rx, ry_eff), 0, 0, 360, (255, 255, 255), -1)
    if closed > 0.8:
        cv2.line(canvas, (cx - rx, cy), (cx + rx, cy), (0, 0, 0), 4)
        return
    # радужка
    iris_r = 120
    ix = int(cx + ox * (rx - iris_r) * MAX_OFFSET / 0.6 * 0.6)
    iy = int(cy + oy * (ry - iris_r) * MAX_OFFSET / 0.6 * 0.6)
    ix = int(np.clip(ix, cx - rx + iris_r, cx + rx - iris_r))
    iy = int(np.clip(iy, cy - ry_eff + iris_r // 2, cy + ry_eff - iris_r // 2))
    cv2.circle(canvas, (ix, iy), iris_r, (180, 90, 30), -1)
    cv2.circle(canvas, (ix, iy), 55, (0, 0, 0), -1)          # зрачок
    cv2.circle(canvas, (ix - 25, iy - 25), 14, (255, 255, 255), -1)  # блик

cv2.namedWindow("eye", cv2.WINDOW_NORMAL)

try:
    while True:
        frame = picam2.capture_array()
        if FLIP:
            frame = cv2.flip(frame, 1)
        gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)

        target = motion_target(gray)
        if target is None:
            tx, ty = 0.0, 0.0           # нет движения: смотрим прямо
        else:
            tx, ty = target

        px += (tx - px) * SMOOTH
        py += (ty - py) * SMOOTH

        # моргание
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
                closed = 1 - abs(2 * t - 1)   # 0 -> 1 -> 0 за 0.15 с

        canvas = np.zeros((EYE_H, EYE_W, 3), dtype=np.uint8)
        draw_eye(canvas, px, py, closed)
        cv2.imshow("eye", canvas)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
finally:
    picam2.stop()
    cv2.destroyAllWindows()
