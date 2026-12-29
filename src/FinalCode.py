import cv2
import numpy as np
from picamera2 import Picamera2
import math
import subprocess
import time

# === Camera Setup ===
picam2 = Picamera2()
config = picam2.create_preview_configuration(main={"size": (320, 240), "format": "RGB888"})
picam2.configure(config)
picam2.start()
time.sleep(2)

# === Parameters ===
frame_width, frame_height = 320, 240
laser_center = (frame_width // 2, frame_height // 2)
laser_max_radius = min(frame_width, frame_height) // 2
num_zones = 10
lower_green = np.array([40, 50, 50])
upper_green = np.array([90, 255, 255])
brightness_threshold = 150

arrow_memory = []
distance_threshold = 15  # px

# === Feedback Timers ===
combined_feedback_delay = 5
last_combined_time = 0
last_combined_msg = ""

def speak(text):
    subprocess.Popen(['espeak', '-s140', '-p50', text])

def get_clock_zone(angle):
    index = int(angle // 30)
    hour = 12 - index
    if hour <= 0:
        hour += 12
    return f"{hour} o'clock"

def get_arrow_feedback(r_mm):
    if r_mm <= 20:
        return "Bullseye"
    elif r_mm <= 40:
        return "Zone 10"
    elif r_mm <= 80:
        return "Zone 9"
    elif r_mm <= 120:
        return "Zone 8"
    elif r_mm <= 160:
        return "Zone 7"
    elif r_mm <= 200:
        return "Zone 6"
    elif r_mm <= 240:
        return "Zone 5"
    elif r_mm <= 280:
        return "Zone 4"
    elif r_mm <= 320:
        return "Zone 3"
    elif r_mm <= 360:
        return "Zone 2"
    elif r_mm <= 400:
        return "Zone 1"
    else:
        return None

def draw_target(frame):
    h, w, _ = frame.shape
    center = (w // 2, h // 2)
    radius = int((90 / 200) * h)
    ratio = 90 / (2 * radius)
    cv2.circle(frame, center, radius, (0, 255, 0), 2)
    cv2.circle(frame, center, 5, (147, 20, 255), -1)
    return center, radius, ratio

def is_new_arrow(tip):
    for prev in arrow_memory:
        if np.linalg.norm(np.array(tip) - np.array(prev)) < distance_threshold:
            return False
    return True

def detect_arrow_tip(frame, center, radius):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=50, minLineLength=50, maxLineGap=10)
    if lines is None:
        return None

    best_line = None
    max_len = 0
    for x1, y1, x2, y2 in lines[:, 0]:
        d1 = math.hypot(x1 - center[0], y1 - center[1])
        d2 = math.hypot(x2 - center[0], y2 - center[1])
        if d1 > radius and d2 > radius:
            continue
        length = math.hypot(x2 - x1, y2 - y1)
        if length > max_len:
            max_len = length
            best_line = (x1, y1, x2, y2)

    if not best_line:
        return None

    x1, y1, x2, y2 = best_line
    d1 = math.hypot(x1 - center[0], y1 - center[1])
    d2 = math.hypot(x2 - center[0], y2 - center[1])
    tip = (x1, y1) if d1 < d2 else (x2, y2)

    if is_new_arrow(tip):
        arrow_memory.append(tip)
        cv2.line(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
        cv2.circle(frame, tip, 5, (0, 0, 255), -1)
        return tip
    return None

def process_arrow(frame):
    center, radius, ratio = draw_target(frame)
    tip = detect_arrow_tip(frame, center, radius)
    if not tip:
        return None

    dx, dy = tip[0] - center[0], center[1] - tip[1]
    r_pixels = math.hypot(dx, dy)
    if r_pixels > radius:
        return None

    r_mm = r_pixels * ratio * 10
    angle = (math.degrees(math.atan2(dx, dy)) + 360) % 360
    zone = get_arrow_feedback(r_mm)
    if zone:
        clock = get_clock_zone(angle)
        return f"Arrow at {zone}, {clock}"
    return None

def process_laser(frame):
    hsv = cv2.cvtColor(frame, cv2.COLOR_RGB2HSV)
    v = hsv[:, :, 2]
    bright_mask = (v > brightness_threshold).astype(np.uint8) * 255
    color_mask = cv2.inRange(hsv, lower_green, upper_green)
    mask = cv2.bitwise_and(color_mask, bright_mask)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for c in contours:
        if cv2.contourArea(c) > 10:
            x, y, w, h = cv2.boundingRect(c)
            cx, cy = x + w//2, y + h//2
            dx = cx - laser_center[0]
            dy = laser_center[1] - cy
            dist = math.hypot(dx, dy)
            zone_width = laser_max_radius / num_zones
            raw_zone = int(dist // zone_width)
            if raw_zone < num_zones:
                zone = num_zones - raw_zone
                angle = (math.degrees(math.atan2(dx, dy)) + 360) % 360
                clock = get_clock_zone(angle)
                cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                return f"Laser at zone {zone}, {clock}"
    return None

# === Main Loop ===
while True:
    frame = picam2.capture_array()
    now = time.time()

    arrow_feedback = process_arrow(frame)
    laser_feedback = process_laser(frame)

    # Combine both messages
    combined_parts = []
    if arrow_feedback:
        combined_parts.append(arrow_feedback)
    if laser_feedback:
        combined_parts.append(laser_feedback)

    combined_msg = ". ".join(combined_parts) if combined_parts else None

    if combined_msg and (combined_msg != last_combined_msg or (now - last_combined_time >= combined_feedback_delay)):
        speak(combined_msg)
        last_combined_time = now
        last_combined_msg = combined_msg

    # Show feed
    cv2.imshow("Arrow & Laser Detection", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cv2.destroyAllWindows()
picam2.stop()
