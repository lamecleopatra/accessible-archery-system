import cv2
import numpy as np
from picamera2 import Picamera2
import math
import subprocess

# Initialize camera
picam2 = Picamera2()
config = picam2.create_preview_configuration(
    main={"size": (320, 240), "format": "RGB888"}
)
picam2.configure(config)
picam2.start()

# Memory to store previous arrow detections
arrow_memory = []
distance_threshold = 15  # Minimum distance to consider an arrow "new"

def draw_fixed_circle(frame):
    height, width, _ = frame.shape
    center_x, center_y = width // 2, height // 2
    target_radius_pixels = int((90 / 200) * height)  # Scaling 90cm target at 2m distance
    pixel_to_cm_ratio = 90 / (2 * target_radius_pixels)  # Convert pixels to cm
    
    cv2.circle(frame, (center_x, center_y), target_radius_pixels, (0, 255, 0), 2)
    cv2.circle(frame, (center_x, center_y), 5, (147, 20, 255), -1)  # Pink dot at center
    return (center_x, center_y), target_radius_pixels, pixel_to_cm_ratio

def is_new_arrow(tip):
    """Check if the detected arrow is significantly different from stored ones."""
    for old_tip in arrow_memory:
        distance = np.linalg.norm(np.array(tip) - np.array(old_tip))
        if distance < distance_threshold:
            return False
    return True

def speak(text: str):
    """Use espeak to speak the given text."""
    subprocess.run(['espeak', '-s140', '-p50', text])

def detect_arrow(frame, center, radius):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150, apertureSize=3)
    
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=50, minLineLength=50, maxLineGap=10)
    if lines is None:
        return None
    
    longest_line = None
    max_length = 0
    for x1, y1, x2, y2 in lines[:,0]:
        # Check if line is (at least partially) within the circle
        d1 = np.hypot(x1 - center[0], y1 - center[1])
        d2 = np.hypot(x2 - center[0], y2 - center[1])
        if d1 > radius and d2 > radius:
            continue
        
        length = np.hypot(x2 - x1, y2 - y1)
        if length > max_length:
            max_length = length
            longest_line = (x1, y1, x2, y2)
    
    if not longest_line:
        return None

    x1, y1, x2, y2 = longest_line
    d1 = np.hypot(x1 - center[0], y1 - center[1])
    d2 = np.hypot(x2 - center[0], y2 - center[1])
    tip = (x1, y1) if d1 < d2 else (x2, y2)

    if is_new_arrow(tip):
        arrow_memory.append(tip)
        cv2.line(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
        cv2.circle(frame, tip, 5, (0, 0, 255), -1)
        return tip

    return None

def map_radius_angle(center, radius, pixel_to_cm_ratio, point):
    x, y = point
    cx, cy = center
    dx, dy = x - cx, cy - y
    r_pixels = np.hypot(dx, dy)
    r_mm = r_pixels * pixel_to_cm_ratio * 10  # Convert to mm
    
    if r_pixels > radius:
        return None
    
    angle = (math.degrees(math.atan2(dx, dy)) + 360) % 360
    return r_mm, angle

def get_feedback(r_mm):
    if r_mm <= 20:
        return "Bullseye!"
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

def get_clock_zone(angle):
    # Divide 360° into 12 sectors of 30° each
    hour = int((angle + 15) // 30) % 12
    return f"{hour if hour != 0 else 12} o'clock"

# Main loop
while True:
    frame = picam2.capture_array()
    
    center, radius, pixel_to_cm_ratio = draw_fixed_circle(frame)
    arrow_tip = detect_arrow(frame, center, radius)
    
    if arrow_tip is not None:
        mapped = map_radius_angle(center, radius, pixel_to_cm_ratio, arrow_tip)
        if mapped:
            r_mm, angle = mapped
            zone_fb = get_feedback(r_mm)
            clock_fb = get_clock_zone(angle)
            if zone_fb:
                speech = f"{zone_fb}, {clock_fb}"
                # Draw text
                cv2.putText(frame, speech, (10, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                # Speak once
                speak(speech)
    
    cv2.imshow("Target Detection", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Cleanup
cv2.destroyAllWindows()
picam2.stop()