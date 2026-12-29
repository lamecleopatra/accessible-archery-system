import cv2
import numpy as np
from picamera2 import Picamera2
import math

# ---------------------------- #
#      Camera Initialization   #
# ---------------------------- #
frame_width, frame_height = 320, 240
picam2 = Picamera2()
config = picam2.create_preview_configuration(
    main={"size": (frame_width, frame_height), "format": "RGB888"}
)
picam2.configure(config)
picam2.start()

# ---------------------------- #
#    Fixed Outer Circle Params #
# ---------------------------- #
# (kept exactly as in your original)
circle_radius = int((90 / 200) * frame_height)
circle_center = (frame_width // 2, frame_height // 2)

# ---------------------------- #
#    Physical ↔ Pixel Mapping  #
# ---------------------------- #
# The physical radius is 40 cm = 400 mm
physical_radius_mm = 400.0
# Derive mm-per-pixel from the pixel circle_radius
mm_per_pixel = physical_radius_mm / circle_radius

# ---------------------------- #
#     Feedback Helper Fns      #
# ---------------------------- #
def get_feedback_zone(r_mm):
    if   r_mm <=  20: return "Bullseye!"
    elif r_mm <=  40: return "Zone 10"
    elif r_mm <=  80: return "Zone 9"
    elif r_mm <= 120: return "Zone 8"
    elif r_mm <= 160: return "Zone 7"
    elif r_mm <= 200: return "Zone 6"
    elif r_mm <= 240: return "Zone 5"
    elif r_mm <= 280: return "Zone 4"
    elif r_mm <= 320: return "Zone 3"
    elif r_mm <= 360: return "Zone 2"
    elif r_mm <= 400: return "Zone 1"
    else:             return None

def get_clock_zone(angle_deg):
    hr = int((angle_deg + 15) // 30) % 12
    return f"{hr if hr != 0 else 12} o'clock"

# ---------------------------- #
#         Main Loop            #
# ---------------------------- #
while True:
    frame   = picam2.capture_array()
    display = frame.copy()

    # 1) get Canny edges
    gray  = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
    blur  = cv2.GaussianBlur(gray, (5,5), 0)
    edges = cv2.Canny(blur, 50, 150)

    # 2) detect all line segments
    lines = cv2.HoughLinesP(
        edges, rho=1, theta=np.pi/180,
        threshold=50, minLineLength=50, maxLineGap=10
    )

    # 3) filter to those with at least one endpoint inside your circle
    valid = []
    if lines is not None:
        for x1,y1,x2,y2 in lines[:,0]:
            d1 = math.hypot(x1-circle_center[0], y1-circle_center[1])
            d2 = math.hypot(x2-circle_center[0], y2-circle_center[1])
            if d1 <= circle_radius or d2 <= circle_radius:
                valid.append((x1,y1,x2,y2))

    # draw your original circle
    cv2.circle(display, circle_center, circle_radius, (0,255,0), 2)

    if valid:
        # pick the longest segment
        x1,y1,x2,y2 = max(valid, key=lambda ln: math.hypot(ln[2]-ln[0], ln[3]-ln[1]))
        cv2.line(display, (x1,y1), (x2,y2), (255,0,0), 2)

        # find the tip end (closer to center)
        d1 = math.hypot(x1-circle_center[0], y1-circle_center[1])
        d2 = math.hypot(x2-circle_center[0], y2-circle_center[1])
        tip = (x1,y1) if d1 < d2 else (x2,y2)
        cv2.circle(display, tip, 5, (0,0,255), -1)

        # convert pixel‐radius to mm
        r_px = math.hypot(tip[0]-circle_center[0], tip[1]-circle_center[1])
        r_mm = r_px * mm_per_pixel

        # get your zone label
        zone = get_feedback_zone(r_mm)
        if zone:
            # compute angle from +Y axis, clockwise
            dx = tip[0] - circle_center[0]
            dy = circle_center[1] - tip[1]
            angle = (math.degrees(math.atan2(dx, dy)) + 360) % 360
            clock = get_clock_zone(angle)

            feedback = f"Arrow at {zone} {clock}"
            print(feedback)  # console

            # overlay on the detection window
            cv2.putText(
                display, feedback, (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,0,255), 2
            )

    cv2.imshow("Arrow Detection Overlay", display)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cv2.destroyAllWindows()
picam2.stop()