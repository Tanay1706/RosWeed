std_msgs/Header header       # frame_id = base_link, stamp = camera sim time
string detector_mode         # "hsv" or "yolov8n"
aqua_msgs/Detection[] detections
