import cv2
import numpy as np
from picamera2 import Picamera2

# Initialize camera
picam2 = Picamera2()
config = picam2.create_preview_configuration(main={"size": (320, 240), "format": "RGB888"})
picam2.configure(config)
picam2.start()

# Define green laser color range in HSV
lower_green = np.array([40, 50, 50])  # Adjust as needed
upper_green = np.array([90, 255, 255])  # Adjust as needed
brightness_threshold = 150  # Adjust as needed

while True:
    frame = picam2.capture_array()
    
    # Convert to HSV color space
    hsv = cv2.cvtColor(frame, cv2.COLOR_RGB2HSV)
    
    # Extract brightness channel (V)
    value_channel = hsv[:, :, 2]
    
    # Create a mask based on brightness threshold
    brightness_mask = (value_channel > brightness_threshold).astype(np.uint8) * 255

    # Create a mask for green color
    color_mask = cv2.inRange(hsv, lower_green, upper_green)
    
    # Combine color and brightness masks
    final_mask = cv2.bitwise_and(color_mask, brightness_mask)
    
    # Apply the mask to the frame
    result = cv2.bitwise_and(frame, frame, mask=final_mask)
    
    # Show results
    cv2.imshow("Laser Detection", result)
    cv2.imshow("Mask", final_mask)
    
    # Exit on 'q' key press
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Cleanup
cv2.destroyAllWindows()
picam2.stop()
