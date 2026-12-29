import cv2
import numpy as np
from picamera2 import Picamera2
import math
import subprocess
import time

# Initialize camera
picam2 = Picamera2()
config = picam2.create_preview_configuration(main={"size": (320, 240), "format": "RGB888"})
picam2.configure(config)
picam2.start()

# Define green laser color range in HSV (adjust as needed)
lower_green = np.array([40, 50, 50])
upper_green = np.array([90, 255, 255])
brightness_threshold = 150  # Adjust as needed

# Define target center and maximum radius
frame_width, frame_height = 320, 240
target_center = (frame_width // 2, frame_height // 2)
max_radius = min(frame_width, frame_height) // 2

# Number of scoring zones (standard archery)
num_zones = 10

def get_zone_and_clock(x, y):
    """
    Given the (x, y) position of the detection, calculates the scoring zone and clock hour.
    """
    dx = x - target_center[0]
    dy = target_center[1] - y  # Flip y-axis for image coordinate system
    distance = math.hypot(dx, dy)

    # Determine scoring zone (zone 10 is center, 1 is outer ring)
    zone_width = max_radius / num_zones
    raw_zone = int(distance // zone_width)
    if raw_zone < num_zones:
        zone = num_zones - raw_zone
    else:
        zone = None  # Outside of target

    # Calculate the angle in degrees, adjusting so that 12 o'clock is upward.
    theta_deg = math.degrees(math.atan2(dy, dx))
    normalized_theta = (theta_deg + 360) % 360
    clock_angle = (90 - normalized_theta + 360) % 360
    clock_hour = int((clock_angle + 15) / 30)
    clock_hour = 12 if clock_hour == 0 else clock_hour

    return zone, clock_hour

# Variables for TTS throttling (3-second pause between feedback)
last_spoken_time = 0
feedback_delay = 3  # seconds

while True:
    frame = picam2.capture_array()
    
    # Convert frame to HSV, then apply brightness and color masks
    hsv = cv2.cvtColor(frame, cv2.COLOR_RGB2HSV)
    value_channel = hsv[:, :, 2]
    brightness_mask = (value_channel > brightness_threshold).astype(np.uint8) * 255
    color_mask = cv2.inRange(hsv, lower_green, upper_green)
    final_mask = cv2.bitwise_and(color_mask, brightness_mask)
    
    # Detect contours for the laser spot
    contours, _ = cv2.findContours(final_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    detected_label = None  # This will store the label for the first valid detection in the frame

    for contour in contours:
        if cv2.contourArea(contour) > 10:
            x, y, w, h = cv2.boundingRect(contour)
            cx, cy = x + w // 2, y + h // 2

            zone, clock_hour = get_zone_and_clock(cx, cy)

            if zone:
                detected_label = f"Zone {zone}, {clock_hour} o'clock"
                cv2.putText(frame, detected_label, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                break  # Only process the first valid detection in the frame
            else:
                cv2.putText(frame, "Out of bounds", (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
    
    # Throttle TTS announcements to once every 3 seconds regardless of laser location.
    current_time = time.time()
    if detected_label is not None and (current_time - last_spoken_time) >= feedback_delay:
        subprocess.Popen(['espeak', detected_label])
        last_spoken_time = current_time

    # Draw the target: a green outer circle and a pink center dot (BGR value for pink: (180,105,255))
    cv2.circle(frame, target_center, max_radius, (0, 255, 0), 2)
    cv2.circle(frame, target_center, 3, (180, 105, 255), -1)

    # Show the frame
    cv2.imshow("Laser Detection", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Cleanup
cv2.destroyAllWindows()
picam2.stop()
