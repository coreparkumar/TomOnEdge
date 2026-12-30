# 02_sensing: Raw vehicle sensor data (IMU, GPS, camera feeds)...

**What it reads (inputs):** Raw vehicle sensor data (IMU, GPS, camera feeds)

**What it does (process):** Run local edge sensing: object detection (ONNX/YOLOv8), vehicle tracking, and event extraction. Filter for relevant road events.

**What it writes (outputs):** `raw_events/` (JSON detections)

## Check
Check that `raw_events/` contains valid JSON detections. Verify event timestamps and spatial consistency.
