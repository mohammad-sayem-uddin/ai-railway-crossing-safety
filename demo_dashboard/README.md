# Mission 14 recorded replay dashboard

This is a private, localhost-only professor demonstration of the verified Mission 11 upright inference outputs. It uses the exact frozen YOLOv8n and CompactTrainHornCNN provenance recorded in `results/upright_inference_v2/UPRIGHT_INFERENCE_MANIFEST.json`; it does not run live neural inference during playback.

## Run

From `/Users/sayemuddin/Desktop/Train_automation`:

```sh
./scripts/launch_demo_dashboard.sh
```

Open <http://127.0.0.1:8514>. The server binds to localhost and serves only allowlisted browser MP4 derivatives for the comparison view; it never exposes arbitrary raw recordings or authorization files. The launcher prepares four private H.264 camera derivatives with original audio on the selected front feeds. Stop with Ctrl-C.

The first API request loads the two selected event evidence catalogs. The browser's two video elements use narrow, event-allowlisted source routes. Each source opening is checked against `AUTH-MEDIA-ACCESS.json`; arbitrary raw paths, governance files, checkpoints, and other repository files are not routable. To generate the professor-viewable MP4s, run:

```sh
.venv/bin/python -m demo_dashboard.render_event
```

or use the documented verification command:

```sh
.venv/bin/python - <<'PY'
from demo_dashboard.render import render_event
for event in ("train_events/event_002", "train_events/event_013"):
    print(render_event(event))
PY
```

Exports are private and ignored under `demo_dashboard/exports/`. They contain side-by-side upright front/back replay panes, stored YOLO boxes/confidences, the recorded horn score, F6 state and a replay disclosure. Original front-camera audio is muxed where FFmpeg is available.

## Evidence boundaries

- `side` is a YOLO class seen through the front/back cameras; there is no side-camera feed.
- Both selected events are `CALIBRATION_SUPPORTED` under the candidate R04 sync manifest, with offsets +4.1867 s (event 002) and +3.2780 s (event 013), ±0.05 s bound. The UI states the mapping and source-PTS basis.
- F6 is the Mission 11 **EXPLORATORY_COHORT_SELECTED** configuration displayed: front L1 OR back side/rear L1 OR audio hysteresis (0.75, k=2), using frozen checkpoints. Exploratory configurations are not silently substituted.
- Reopening is shown as **NOT VERIFIED** for both event replays because the source FSM summary records `reopen_completed: false`.
- Mission 11 event-level results are explicitly exploratory against researcher-adopted AI-assisted reference annotations. They are not independent human ground truth.
## Mission 14.1 four-camera comparison

The default mode is **Compare Two Events — Four-Camera View**. Event 002 is the upper row and Event 013 the lower row; front is left and back is right. Use **PLAY ALL**, **PAUSE ALL**, **RESTART ALL**, the shared seek bar, speed selector, audio-source selector, and Fullscreen/Theater. **START RESEARCH DEMO** loads both events at event-relative zero and starts the four feeds.

The required combined professor export is `demo_dashboard/exports/two_event_synchronized_research_demo.mp4`. It uses the signed calibration mapping `t_back = t_event - offset`, full union durations (34.3887 s and 76.515 s), explicit WAITING/ENDED states, actual Mission 11 boxes, and one audible source (Event 013 front) to avoid mixing two recordings.
