std_msgs/Header header       # frame_id = map
string run_id
string state                 # INIT|SCAN|COVERAGE|SELECT|NAVIGATE|ALIGN|COLLECT|UPDATE|RECOVERY|RETURN|DONE|ERROR
string active_track_id       # "trk_003" or ""
string active_target_class   # "weed", "waste", or ""
geometry_msgs/Pose2D active_target_pose
float32 battery_pct          # [0.0, 100.0]
uint16 bin_fill
uint16 bin_capacity
uint16 queue_len
uint16 collected_count
uint16 recovery_count
float32 coverage_pct
float32 sim_elapsed_s
float32 real_time_factor
string reason_code           # machine-readable status reason
string detail                # human-readable, never parsed by code
