std_msgs/Header header
string run_id
string event_type            # COLLECTION_ATTEMPT | DOCK_COMPLETE
string track_id              # mission-local "trk_003"; never a truth ID
string target_class          # "weed" or "waste"
geometry_msgs/Pose2D target_pose  # mission belief at attempt time, map frame
bool success
string reason_code           # OK | PROB_MISS | OUT_OF_RANGE | HEADING_ERROR |
                             # BIN_FULL | INTAKE_DISABLED | NO_ENTITY | REMOVE_FAILED
uint8 attempt_index          # 1-based within this track
float32 range_m              # true intake-to-entity range at activation
float32 heading_error_rad
float32 probability_used
uint16 bin_fill_after
float32 battery_pct_after
