import cv2
import time
from picamera2 import Picamera2

MIN_AREA = 800          # минимальная площадь движения, пикселей
THRESHOLD = 25          # чувствительность
SNAPSHOT_EVERY = 5.0    # не сохранять чаще, чем раз в N секунд

picam2 = Picamera2()
picam2.configure(picam2.create_video_configuration(
    main={"size": (640, 480), "format": "RGB888"}))
picam2.start()
time.sleep(1)

prev_gray = None
last_snapshot = 0

while True:
    frame = picam2.capture_array()
    gray = cv2.GaussianBlur(cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY), (21, 21), 0)

    if prev_gray is None:
        prev_gray = gray
        continue

    diff = cv2.absdiff(prev_gray, gray)
    thresh = cv2.dilate(cv2.threshold(diff, THRESHOLD, 255, cv2.THRESH_BINARY)[1], None, iterations=2)
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    motion = False
    for c in contours:
        if cv2.contourArea(c) < MIN_AREA:
            continue
        motion = True
        x, y, w, h = cv2.boundingRect(c)
        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

    bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
    if motion:
        cv2.putText(bgr, "MOTION", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
        now = time.time()
        if now - last_snapshot > SNAPSHOT_EVERY:
            cv2.imwrite(f"motion_{time.strftime('%Y%m%d_%H%M%S')}.jpg", bgr)
            last_snapshot = now

    cv2.imshow("Motion", bgr)
    prev_gray = gray
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

picam2.stop()
cv2.destroyAllWindows()
