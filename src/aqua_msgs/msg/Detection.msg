uint8 CLASS_UNKNOWN=0
uint8 CLASS_WEED=1
uint8 CLASS_WASTE=2
uint8 CLASS_OBSTACLE=3

uint8 cls                    # one of the CLASS_* constants
float32 confidence           # [0.0, 1.0]
uint16 bbox_x_px             # top-left x in the source image
uint16 bbox_y_px             # top-left y in the source image
uint16 bbox_w_px
uint16 bbox_h_px
float32 range_m              # lidar-fused range in base_link, > 0.0
float32 bearing_rad          # [-pi, pi], +CCW, base_link
float32 size_est_m           # lateral width estimate, > 0.0
