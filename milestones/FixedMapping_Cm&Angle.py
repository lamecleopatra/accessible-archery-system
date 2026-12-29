import cv2
import numpy as np
from picamera2 import Picamera2

# Initialize camera
picam2 = Picamera2()
config = picam2.create_preview_configuration(main={"size": (320, 240), "format": "RGB888"})
picam2.configure(config)
picam2.start()

def draw_fixed_circle(frame):
    height, width, _ = frame.shape
    center_x, center_y = width // 2, height // 2
    target_radius_pixels = int((40 / 200) * height)  # Scaling 80cm diameter (40cm radius) target at 2m distance
    pixel_to_cm_ratio = 40 / target_radius_pixels  # Convert pixels to cm
    
    cv2.circle(frame, (center_x, center_y), target_radius_pixels, (0, 255, 0), 2)
    cv2.circle(frame, (center_x, center_y), 5, (147, 20, 255), -1)  # Pink dot at center
    return (center_x, center_y), target_radius_pixels, pixel_to_cm_ratio

def detect_arrow(frame, center, radius):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150, apertureSize=3)
    
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=50, minLineLength=50, maxLineGap=10)
    
    if lines is not None:
        longest_line = None
        max_length = 0
        for line in lines:
            x1, y1, x2, y2 = line[0]
            
            # Check if line is within the circle
            if np.sqrt((x1 - center[0])**2 + (y1 - center[1])**2) > radius and np.sqrt((x2 - center[0])**2 + (y2 - center[1])**2) > radius:
                continue
            
            length = np.sqrt((x2 - x1)**2 + (y2 - y1)**2)
            if length > max_length:
                max_length = length
                longest_line = (x1, y1, x2, y2)
        
        if longest_line:
            x1, y1, x2, y2 = longest_line
            d1 = np.sqrt((x1 - center[0])**2 + (y1 - center[1])**2)
            d2 = np.sqrt((x2 - center[0])**2 + (y2 - center[1])**2)
            tip = (x1, y1) if d1 < d2 else (x2, y2)
            
            cv2.line(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
            cv2.circle(frame, tip, 5, (0, 0, 255), -1)
            print("Arrow detected at:", tip)
            
            return tip
    else:
        print("No lines detected.")
    
    return None

def map_radius_angle(center, radius, pixel_to_cm_ratio, point):
    x, y = point
    cx, cy = center
    dx, dy = x - cx, cy - y  # Flipping y-axis to match desired angle convention
    r_pixels = np.sqrt(dx**2 + dy**2)
    r_cm = r_pixels * pixel_to_cm_ratio  # Convert to cm
    
    if r_pixels > radius:
        return None  # Ignore points outside the circle
    
    angle = (np.degrees(np.arctan2(dx, dy)) + 360) % 360  # Adjusting for 0° at the top
    return r_cm, angle

# Main loop
while True:
    frame = picam2.capture_array()
    
    center, radius, pixel_to_cm_ratio = draw_fixed_circle(frame)
    arrow_tip = detect_arrow(frame, center, radius)
    if arrow_tip is not None:
        mapped = map_radius_angle(center, radius, pixel_to_cm_ratio, arrow_tip)
        if mapped:
            r, angle = mapped
            cv2.putText(frame, f"r: {r:.2f} cm, angle: {angle:.2f}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
    
    cv2.imshow("Target Detection", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cv2.destroyAllWindows()
picam2.stop()
