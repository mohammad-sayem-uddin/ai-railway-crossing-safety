# Mission 14 execution verification

**Date:** 2026-11-20  
**Repository:** `/Users/sayemuddin/Desktop/Train_automation`  
**Branch:** `exp/four-layer-completion`

## Launch

```sh
./scripts/launch_demo_dashboard.sh
```

Local URL: `http://127.0.0.1:8514`

## Selected events and provenance

- `train_events/event_002`
  - front: `data/raw/layer_b/v2/train_events/event_002/camera_front.mov`
  - back: `data/raw/layer_b/v2/train_events/event_002/camera_back.mov`
  - Mission 11 predictions: `results/upright_inference_v2/predictions/train_events_event_002_{front,back}.jsonl`
  - audio: `results/upright_inference_v2/predictions/train_events_event_002_front_audio_descriptive_rows.jsonl`
  - calibrated offset: `+4.1867 s ±0.05 s`
- `train_events/event_013`
  - front: `data/raw/layer_b/v2/train_events/event_013/camera_front.mov`
  - back: `data/raw/layer_b/v2/train_events/event_013/camera_back.mov`
  - Mission 11 predictions: `results/upright_inference_v2/predictions/train_events_event_013_{front,back}.jsonl`
  - audio: `results/upright_inference_v2/predictions/train_events_event_013_front_audio_descriptive_rows.jsonl`
  - calibrated offset: `+3.2780 s ±0.05 s`

Both event manifests report successful upright inference, `source_pts`, `-90°` display-matrix metadata, and source SHA-256 matches. `AUTH-MEDIA-ACCESS-20261119-MISSION10` was verified before source decoding.

## Verification results

- Dashboard API health: **PASS** (`/api/health` returned 200).
- Four-camera asset preparation: **PASS** — Event 002/013 front/back H.264 derivatives decode at 360×640; front derivatives retain their original AAC track, back derivatives are silent.
- Event switching catalog: **PASS** (both qualified event IDs and distinct sync/audio streams returned).
- Source-PTS and signed calibration mapping: **PASS** — front is the master clock; back time is `t_event − offset`.
- Browser overlays: **PASS** — stored frame-level boxes/confidences are rendered using upright Mission 11 coordinates and aspect-preserving letterboxing.
- Browser Play/Pause/Restart/seek/speed: **PASS** — exercised through native headless Chromium CDP.
- Drift correction: **PASS** — repeated seeks and 2× playback stayed within the tested bounded correction envelope.
- Short-event handling: **PASS** — explicit WAITING/ENDED slates; no silent looping or frozen ended-camera frame.
- Audio/fusion/FSM: **PASS** — event-specific causal samples, exact upright F6 engine replay, and `CLEARANCE NOT VERIFIED / NO AUTOMATIC REOPENING`.
- Fullscreen/theater mode: **PASS** — native fullscreen interaction exercised.
- Security routes: **PASS** — arbitrary raw/governance/media traversal requests returned 404; export serving is allowlisted and rechecks authorization.
- Combined export: **PASS** with FFmpeg probe:
  - `demo_dashboard/exports/two_event_synchronized_research_demo.mp4` — H.264/AAC, 1280×1200, 76.515 s, 19.0 MB.
  - Layout: Event 002 top, Event 013 bottom; front left/back right; Event 013 front original audio only, padded with silence.
- Private derivative handling: **PASS** (`demo_dashboard/exports/` is ignored; no raw footage or authorization was added by this dashboard).

Browser evidence files are private ignored derivatives:

- `demo_dashboard/exports/browser_verification.json`
- `demo_dashboard/exports/browser_four_camera_zero.png`
- `demo_dashboard/exports/browser_four_camera_12s.png`
- `demo_dashboard/exports/browser_shorter_event_ended.png`
- `demo_dashboard/exports/browser_fullscreen.png`
- `demo_dashboard/exports/mission14_1_contact_sheet.png`

## Tests

```text
.venv/bin/pytest -q tests/test_mission14_dashboard.py 
4 passed

.venv/bin/pytest -q tests/test_mission14_dashboard.py \
  tests/unit/test_mission11_upright_deliverables.py \
  tests/unit/test_mission12_mitigations_and_auth.py \
  tests/unit/test_mission13_audit_deliverables.py
14 passed
```

## Limitations

- The dashboard is a recorded inference replay, not real-time neural inference.
- Audio playback in the interactive UI follows each original source camera; the exported MP4 muxes the authorized front-camera audio as the event audio track.
- “Calibration supported” is the repository’s acoustic/visual corroboration verdict, not independent hardware genlock proof; the ±0.05 s bound is shown.
- Mission 11 event-level scores are exploratory against researcher-adopted AI-assisted reference annotations, not independently reviewed ground truth.
- There is no physical side camera; `side` is a detector class from the front/back streams.
- No git commit was created.