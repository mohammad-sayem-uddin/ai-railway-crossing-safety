<div align="center">

# Train Gate Automation
### A Multimodal, Causal, Safety-Oriented Railway Level-Crossing Decision Architecture

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![PyTorch](https://img.shields.io/badge/PyTorch-YOLOv8n%20%2B%20CNN-EE4C2C?logo=pytorch&logoColor=white)](https://pytorch.org/)
[![Study](https://img.shields.io/badge/Field%20Corpus-27%20Events%20(54%20Streams)-0072B2)](#4-27-event-original-media-multimodal-results)
[![Generalization Audit](https://img.shields.io/badge/Leakage%20%26%20Retrain%20Audit-Complete-009E73)](#5-model-overfitting-leakage--generalization-audit)
[![Status](https://img.shields.io/badge/Status-Academic%20Research%20Prototype-D97706)](#8-limitations--safety-boundaries)

[Overview](#1-research-overview) · [Architecture](#2-system-architecture--v3-state-machine) · [Models & Dataset](#3-models--dataset) · [27-Event Results](#4-27-event-original-media-multimodal-results) · [Generalization Audit](#5-model-overfitting-leakage--generalization-audit) · [Demo Dashboard](#6-interactive-4-camera-replay-dashboard) · [Quick Start](#7-installation--reproducibility) · [Professor Handover](#9-academic-handover-package)

</div>

> [!CAUTION]
> **Academic research prototype — not certified safety software.**
> This repository implements a simulated, state-aware multimodal decision architecture for studying railway level-crossing automation. It is **not** certified railway signalling, interlocking, or vital safety software, and must **never** be connected to live railway infrastructure, track circuits, relays, or physical barrier actuators. All barrier motion is simulated in software.

---

## 1. Research Overview

Railway level crossings in Bangladesh rely heavily on manual gatekeepers who face severe visibility degradation (night, fog, glare), long freight/passenger consists, camera/sensor occlusion, and delayed human reaction. Rather than treating crossing control as a stateless frame-classification problem, this research designs and audits a **two-camera, audio-assisted, causal temporal state-machine architecture (`V3 Four-Layer FSM`)** that governs simulated barrier decisions across all three operational phases of a train transit:

1. **Approach (`L1`)** — Aggressive, fail-safe closure confirmation via dual-frame visual confirmation (`conf >= 0.35`, `k = 2`) with non-gating acoustic support.
2. **Occupancy / Passing (`L2`)** — Continuous presence tracking across front and back cameras (`front` / `side` / `rear` viewpoints) so brief single-camera occlusions never drop track occupancy.
3. **Departure & Clearance (`L3–L4`)** — Conservative, positive-evidence-only reopening requiring confirmed rear/departure observation, healthy sensors, independent occupancy clearance (`OccupancyState.CLEAR`), and a quiet `3.0 s` dwell. **Absence of detections never authorizes gate opening.**

### Research Highlights at a Glance

| Milestone | Key Verified Result | Primary Evidence |
|---|---|---|
| **Upright Original-Media Recovery (Mission 11)** | Orthogonal QuickTime display-matrix rotation (`db40305`) lifted causal front vision (`V2`) from `10/23 -> 23/23` (`p = 0.0018`), back side/rear (`V5`) from `9/23 -> 23/23` (`p = 0.0001`, `0/3` FP), and full multimodal fusion (`F6`) from `15/23 -> 23/23` (`F1 = 97.9%`). | [`COMPLETE_27_EVENT_UPRIGHT_MULTIMODAL_REPORT.md`](results/upright_27_event_evaluation/COMPLETE_27_EVENT_UPRIGHT_MULTIMODAL_REPORT.md) |
| **Passage Continuity & FP Forensics (Mission 12)** | Dual-camera fusion (`Front \| Back`) raised `[T0..T4]` continuous track coverage from `75.19% -> 95.67%` and cut `>= 5.0 s` blind-gap events from `8/23 -> 1/23`. Root-caused `no_train_002` FP (`58` front frames) to an overhead concrete flyover bridge (`ycen_med = 0.149`). | [`mission12_scientific_analysis.json`](results/upright_27_event_evaluation/mission12_scientific_analysis.json) |
| **Leakage & Generalization Audit (Mission 13)** | Forensic audit exposed session leakage in `705d388743ea` (`100%` eval `<=600 s`) and stem leakage in Audio `V3` (`59.3%` val pos windows). Clean Kaggle T4 100-epoch `YOLOv8n` retrains (`day_grouped_reg`) reached `mAP@0.50 = 0.9810, mAP@0.50:0.95 = 0.7731` while cutting held-out FPs `15 -> 4` (`-73%`); clean 5-fold audio CV measured `F1 = 0.8638 +- 0.0565`. | [`MODEL_GENERALIZATION_AND_OVERFITTING_REPORT.md`](docs/generated/MODEL_GENERALIZATION_AND_OVERFITTING_REPORT.md) |
| **4-Camera Synchronized Replay UI (Mission 14)** | Private localhost professor demonstration dashboard syncing two calibrated events (`event_002`, `event_013`) across 4 upright streams with source-PTS timing, stored YOLO boxes, horn scores, and causal `F6` state replay. | [`demo_dashboard/README.md`](demo_dashboard/README.md) |

---

## 2. System Architecture & V3 State Machine

Two perception models produce independent evidence streams in parallel. A causal collector aligns observations on a `5 Hz` timeline without stale backfill (`allow_stale_detection_backfill = False`), tracks per-source health (`HEALTHY`, `DEGRADED`, `STALE`, `MISSING`, `RECOVERING`), and drives an auditable **11-state finite state machine** coupled to a simulated physical barrier (`90°` open -> `0°` closed).

<p align="center">
  <img src="research/figures/mission15_1/fig01_v3_multimodal_architecture.png" alt="V3 Multimodal System Architecture" width="92%"/>
</p>

### Two-Camera Crossing Geometry

Two physical cameras (`front` facing approach, `back` facing departure) observe the crossing; `front`, `side`, and `rear` are **YOLOv8n viewpoint classes**, not three separate cameras.

<p align="center">
  <img src="research/figures/mission15_1/fig03_v3_two_camera_crossing_concept.png" alt="Two-Camera Railway Crossing Concept" width="88%"/>
</p>

### V3 Causal 11-State Gate-Control Machine

Closing is aggressive toward safety (`G1–G4`), whereas reopening (`G6–G9`) is fail-closed and requires positive departure confirmation plus independent occupancy clearance. Any critical sensor fault or stream end-of-file during active transit clamps the system to `FAULT_FAIL_SAFE` with the barrier held closed.

<p align="center">
  <img src="research/figures/mission15_1/fig06_v3_causal_gate_state_machine.png" alt="V3 Causal Gate-Control State Machine" width="92%"/>
</p>

<details>
<summary><b>Interactive Pipeline Dataflow (Mermaid)</b></summary>

```mermaid
flowchart LR
    subgraph SENSING["1. Synchronized Offline Streams (54 .mov files)"]
        F_CAM["Front Camera<br/>(Approach Viewpoint)"]
        B_CAM["Back Camera<br/>(Departure Viewpoint)"]
        MIC["Trackside Audio<br/>(16 kHz Mono WAV)"]
    end

    subgraph PERCEPTION["2. Frozen Perception Suppliers"]
        ROT["Orthogonal Display-Matrix<br/>Rotation (db40305)"]
        YOLO["YOLOv8n (39f402dfe460)<br/>front / side / rear | conf >= 0.35"]
        MEL["Natural log-Mel (64x32)<br/>1.0s win / 0.5s hop"]
        CNN["CompactTrainHornCNN (V3)<br/>25,697 params | T*=0.37 / Hyst (0.75,k=2)"]
    end

    subgraph CORE["3. V3 Causal Fusion & Safety Core (5 Hz)"]
        COLL["MultimodalEvidenceCollector<br/>No stale backfill | SourceTracker"]
        RULES["Predeclared Late-Fusion Rules<br/>(F6 / F8 / Exploratory F10-F11)"]
        FSM["11-State V3 Decision Engine<br/>Fail-closed FAULT_FAIL_SAFE"]
    end

    subgraph OUTPUT["4. Simulation & Audit"]
        GATE["PhysicalGateModel<br/>90° Open -> 0° Closed"]
        LOG["DecisionRecord Audit Log<br/>& 4-Camera Replay Dashboard"]
    end

    F_CAM --> ROT
    B_CAM --> ROT
    ROT --> YOLO --> COLL
    MIC --> MEL --> CNN --> COLL
    COLL --> RULES --> FSM --> GATE --> LOG
```

</details>

---

## 3. Models & Dataset

### Frozen Production Checkpoints (Preserved Bit-Identical)

| Model | Role | Checkpoint Path *(weights git-ignored)* | SHA-256 Digest | Operating Config |
|---|---|---|---|---|
| **YOLOv8n** | 3-class train viewpoint detector (`front`, `rear`, `side`) | `experiments/vision/39f402dfe460/checkpoints/weights/best.pt` | `3f5bb5b23f82f5d963d23dc8f3f1896a83532424d8e4ef70a406b6abfba18ebd` | `640×640`, `5.0 fps`, `conf >= 0.35` |
| **CompactTrainHornCNN (V3)** | Binary train-horn acoustic detector (`25,697` params) | `experiments/audio/RUN_20261008_AUDIO_V3_ESC50/checkpoints/best.pt` | `ea1bb81d74230af71ba22b6d534a2ac550bca05833d1532e223376926c512782` | Natural `log(mel + 1e-10)`, `T* = 0.37`, `F6` hysteresis `(0.75, k=2)` |
| **Legacy Audio V1/V2** | Superseded baselines (`models/audio/best_checkpoint.pt`) | `models/audio/best_checkpoint.pt` | `59b0785f73b201dfd2fb335b98f6ddb764c8544d1ca5fc9e8aa326d74ffcf7d5` | **Prohibited from inference** |

### Field Evaluation Corpus (`crossing_A`, Bangladesh)

- **27 recorded physical events (`54` upright `.mov` streams):** `23` full trains (`train_events/001..023`), `3` non-train road-traffic controls (`no_train_events/001..003`), and `1` solitary locomotive (`engine_events/001`).
- **Two recording sessions:** Session 1 (`2026-09-14`, daytime, `train_events/001..020`, iPhone 15 Pro Max) and Session 2 (`2026-10-04`, dusk/night, `train_events/021..023`, `3/3` controls, `1/1` solitary engine, iPad 10th gen).
- **Training Corpora Audited:** Vision V1 (`baler.v1i.yolov8`, `3,157` images / `1,315` unique sources / `3,267` boxes / `0` empty-background images) and Audio V3 (`172` clips: `86` horn segments from `57` stems + `86` ESC-50 distractors).

---

## 4. 27-Event Original-Media Multimodal Results

Re-decoding all `54/54` original `.mov` streams with QuickTime orthogonal display-matrix correction (`orthogonal_display_matrix_rotation_v1`, Mission 11) eliminated the sideways-frame degradation present in legacy `pre-db40305` caches and recovered all `8` previously missed trains:

| Modality / Fusion Rule | Pre-`db40305` Recall (/23) | Upright `db40305` Recall (/23) | No-Train FP (/3) | Solitary Engine (`Eng001`) | View 1 F1 (`23+3`) | Pre-`T2` Confirm (/22) |
|---|---:|---:|---:|:---:|---:|---:|
| **`V2` Front L1 Causal Vision** | 10/23 (`43.5%`) | **23/23 (`100.0%`)** | 1/3 (`no_train_002`) | YES | `97.9%` | 22/22 |
| **`V5` Back Side/Rear Vision** | 9/23 (`39.1%`) | **23/23 (`100.0%`)** | **0/3** | no | **100.0%** | — |
| **`A3` Audio Hysteresis `(0.75, k=2)`** | 9/23 (`39.1%`) | 9/23 (`39.1%`) | **0/3** | no | `56.3%` | — |
| **`F6` Full Multimodal (`V2 \| V5 \| A3`)** | 15/23 (`65.2%`) | **23/23 (`100.0%`)** | 1/3 (`no_train_002`) | YES | `97.9%` | 22/22 |
| **`F8` Exploratory 2-of-3 Quorum** *(post-hoc)* | 10/23 (`43.5%`) | **23/23 (`100.0%`)** | **0/3** | no | **100.0%** | 11/22 |
| **`F10` TrackROI \| RailBack \| Audio** *(exploratory)* | — | **23/23 (`100.0%`)** | **0/3** | **YES** | **100.0%** | **22/22** |
| **`F11` RailVehicle 2-of-3 Quorum (No ROI)** *(exploratory)* | — | **23/23 (`100.0%`)** | **0/3** | **YES** | **100.0%** | 11/22 |

<p align="center">
  <img src="docs/generated/figures/fig16_upright_vs_baseline_ablation.png" alt="Pre-db40305 vs Upright Multimodal Recall and Session Stratification" width="95%"/>
</p>

### Dual-Camera Passage Continuity & Fault Resilience

Even when front-camera recall reaches `23/23`, single-camera track occupancy across `[T0..T4]` averages only `75.19%` (dropping to `48.35%` in the `8` low-front trains and losing all `3/3` night trains `2.4–14.3 s` before `T4`). Dual-camera fusion (`Front | Back`) raises continuous coverage to **`95.67%`** and cuts `>= 5.0 s` blind-gap events from **`8/23 -> 1/23`**, while synthetic dropout stress confirms `F10` sustains `23/23` detection under complete front-camera blackout and `A3` rescues `9/23` (`0/3` FP) under dual-camera blackout.

<p align="center">
  <img src="docs/generated/figures/fig18_mission12_roi_dropout_and_fusion_value.png" alt="Continuous Passage Coverage, Exploratory Mitigations, and Dropout Stress" width="95%"/>
</p>

---

## 5. Model Overfitting, Leakage & Generalization Audit

To give an honest, publication-defensible diagnosis of both neural models (Mission 13), we audited the original training logs, reconciled an unfiltered `confusion_matrix` bug in [`evaluator.py`](src/railway_detection/vision/evaluator.py), constructed strictly calendar-day-disjoint vision splits (`min gap >= 44.8 h`) and stem-grouped audio splits, and executed **clean 100-epoch YOLOv8n retrains on Kaggle Tesla T4** alongside **5-seed / 5-fold audio ablations**:

| Modality & Experiment | Split Leakage Status | Train Score | Val Score | Official Held-Out Test | External `crossing_A` Field Transfer | Verdict |
|---|---|---:|---:|---:|---|---|
| **Frozen `YOLOv8n` (`39f402`)** | **Severe** (`100%` eval `<=600 s`, `2.38x` aug copies) | `mAP@50-95 = 0.9055` | `0.7684` | `0.8035` COCO (`0.855` buggy `evaluator.py`) | `60/60` bridge FP (`no_train_002`); `-5.8` to `-6.8 pp` on unseen subsets | Leaked + mild Ep91–97 overfit |
| **Clean `session_grouped_base`** | `1.00x` canonical, `0 <=600 s` | `0.9008` | `0.7622` | **`0.7113`** (`-18.95 pp` gap) | `59/60` bridge FP; `253/4/21` `@0.35` | High cross-session variance |
| **Clean `day_grouped_base`** | **Zero** same-day overlap (`>=44.8 h`) | `0.8876` | `0.7696` | **`0.7646`** (`mAP@50 = 0.9807`) | `60/60` bridge FP; `254/15/20` `@0.35` | Ep73->100 `val/cls` rises `+16.2%` |
| **Clean `day_grouped_reg`** | **Zero** same-day + MixUp/CopyPaste/WD/cosLR | `0.8938` | `0.7505` | **`0.7731`** (`P = 0.9823`, `mAP@50 = 0.9810`) | `60/60` bridge FP (needs empty negatives); **`257/4/17` (`-73%` FP)** | **Best clean vision recipe** |
| **Frozen `Audio V3` (`ea1bb81d`)** | **Severe** (`59.3%` Val / `35.4%` Test pos leaked) | `Win F1 = 0.9848` | **`0.9942`** | `0.8690` (`Rec Spec = 0.6923`) | `T*=0.37`: `13/13` FPs (`Spec = 0.0`, `PR = 0.7290`) | Leakage-biased threshold + shift failure |
| **Clean `Audio` (`5`-seed / `5`-fold CV)** | **Zero** stem overlap (`120/26/26` clips) | `0.9411` | `0.8843` | **`0.8413 +- .0221`** (`5`-fold CV **`0.8638`**) | External `PR-AUC = 0.6897 +- .0433` | Data-limited (learning curve climbs `0.761 -> 0.859`) |

<p align="center">
  <img src="docs/generated/model_generalization_audit/figures/fig_m13_v2_leakage_and_clean_retrain.png" alt="YOLOv8n Leakage Audit vs Clean Kaggle T4 Retraining" width="95%"/>
</p>

<p align="center">
  <img src="docs/generated/model_generalization_audit/figures/fig_m13_a3_errors_cv_and_learning_curve.png" alt="CompactTrainHornCNN Category Errors, Regularization Ablations, 5-Fold CV, and Learning Curve" width="95%"/>
</p>

---

## 6. Interactive 4-Camera Replay Dashboard

A private, localhost-only replay interface (`demo_dashboard/`) demonstrates synchronized upright playback of calibrated Mission 11 events (`train_events/event_002` and `train_events/event_013`) in a **Compare Two Events — Four-Camera View** with source-PTS timing, signed offset mapping (`t_back = t_event - offset`), stored YOLO bounding boxes, horn probability curves, and live `F6` state-machine overlays:

```bash
./scripts/launch_demo_dashboard.sh
# Open http://127.0.0.1:8514 (private exports stay git-ignored in demo_dashboard/exports/)
```

---

## 7. Installation & Reproducibility

**Requirements:** Python `>= 3.11`, setuptools src-layout package (`railway-detection`).

```bash
git clone https://github.com/mohammad-sayem-uddin/ai-railway-crossing-safety.git
cd ai-railway-crossing-safety
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip setuptools wheel
python -m pip install -e ".[dev,eval,pts]"
# Optional: exact locked environment
python -m pip install -r requirements.lock
```

### Verification Commands

```bash
# 1. Isolated synthetic & metadata test runner (guard-verified, zero raw media access)
.venv/bin/python scripts/run_synthetic_tests.py --report-path /tmp/synth_report.json

# 2. Full pytest verification suite
PYTHONPATH=src:. .venv/bin/pytest --import-mode=importlib -q

# 3. Four-camera sync timeline JS unit tests (Mission 14)
node --test tests/mission14_sync.test.cjs

# 4. Technical readiness, reproducibility audit, and SHA-256 hash lock checks
.venv/bin/python scripts/check_zero_blocker_readiness.py
.venv/bin/python scripts/audit_reproducibility.py --json /tmp/repro.json --md /tmp/repro.md
shasum -a 256 -c results/exploratory_v2/FILE_HASH_MANIFEST.sha256
```

---

## 8. Limitations & Safety Boundaries

- **Single-Site Exploratory Scope (`Option A`):** All `27` events come from one site (`crossing_A`) across two sessions (`100%` of controls in dusk/night Session 2). Cross-crossing and adverse-weather generalization are **not** proven and require multi-crossing collection (`Option C`: `235–271` cluster-adjusted events across `>= 5` crossings).
- **Human Ground Truth & Governance:** Annotations are researcher-adopted AI-assisted references (`7.0.0`); `0/27` active independent `Stage-2.1` human reviews exist on disk (`official_phase12_ready = false`).
- **Close-Range Siting & Reopening Boundary:** Median approach horizon `T2` is `3.6 s` (`21/22 < 5.2 s` discrete warn + closing budget -> `1/22` full closures `<= T2`, requiring `84–211 m` upstream camera siting). `0/27` events have physical occupancy sensors, so automatic gate reopening (`0/27` completed) remains an open hardware requirement.
- **Unverified Embedded Hardware:** CPU benchmarks (`Exp P`, `416 px` `16.84 ms` 4-thread, `0.384 ms` TorchScript audio) were measured on Apple M1 CPU (`physical_raspberry_pi_tested = false`).
- **Hard-Negative Requirement:** All four vision models (`39f402` + clean retrains) trigger on the overhead concrete flyover in `no_train_002` because `baler.v1i.yolov8` lacks empty-scene negatives; audio `T* = 0.37` triggers on `13/13` horn-free crossings without real field negative training clips.

---

## 9. Academic Handover Package

Everything required for manuscript preparation and peer review is indexed and hash-locked:

| Deliverable | Path | Contents |
|---|---|---|
| **Final Word Handover Package (Mission 15.1)** | [`docs/generated/FINAL_PROFESSOR_HANDOVER/`](docs/generated/FINAL_PROFESSOR_HANDOVER/) | `01_Research_Overview_and_Dataset.docx`, `02_Model_Training_and_Validation.docx`, `03_Complete_27_Event_Results.docx`, `04_Research_Figures_and_Tables.docx` |
| **Primary Academic Handover** | [`docs/generated/FINAL_PROFESSOR_RESEARCH_HANDOVER.md`](docs/generated/FINAL_PROFESSOR_RESEARCH_HANDOVER.md) | Complete Sections A–I + Missions 11–13 verified summary |
| **IEEE Manuscript Draft** | [`docs/generated/IEEE_MANUSCRIPT_TRAIN_GATE_AUTOMATION.md`](docs/generated/IEEE_MANUSCRIPT_TRAIN_GATE_AUTOMATION.md) | Venue-ready manuscript aligned with six-tier evidence boundaries |
| **Model Generalization Audit** | [`docs/generated/MODEL_GENERALIZATION_AND_OVERFITTING_REPORT.md`](docs/generated/MODEL_GENERALIZATION_AND_OVERFITTING_REPORT.md) | Full Vision & Audio overfitting, leakage, and clean-retrain report |
| **Publication Tables, Captions & SHAs** | [`PUBLICATION_TABLES_AND_CAPTIONS.md`](docs/generated/professor_research_handover/PUBLICATION_TABLES_AND_CAPTIONS.md), [`HANDOVER_EVIDENCE_MANIFEST.json`](docs/generated/professor_research_handover/HANDOVER_EVIDENCE_MANIFEST.json) | Tables I–XIII, Figs. 1–25, and `51 + 23` SHA-256 integrity locks |

---

## 10. Repository Structure

```text
Train_automation/
├── README.md                              # Project overview, architecture, results & quick start
├── PROJECT_STRUCTURE.md                   # Detailed module & documentation map
├── pyproject.toml                         # Package configuration & dependencies
├── requirements.lock                      # Pinned reproducible Python lockfile
├── configs/                               # Frozen experiment & V1/V2/V3 decision policy configs
├── src/railway_detection/                 # Core Python library (vision, audio, fusion, simulation, safety)
├── demo_dashboard/                        # Mission 14 four-camera synchronized localhost replay UI
├── scripts/                               # Experiment runners, audits, diagram & handover builders
├── tests/                                 # Guarded unit, synthetic, integration & dashboard test suites
├── data/                                  # Manifests, splits, governance records & caches (raw media git-ignored)
├── experiments/                           # Training logs, configs & eval artifacts (*.pt git-ignored)
├── results/                               # Verified Exp A–R, upright 27-event & Mission 13 audit outputs
├── research/                              # Publication architecture diagrams (mission15_1/) & figure registry
├── docs/                                  # Protocols, hazard model, generated reports & archive/legacy_audits/
└── schemas/                               # Governance & manifest JSON schemas
```

*Local-only by design (`.gitignore`): raw field videos (`data/raw/layer_b/`), `ESC-50-master/`, `Unseen_Video/`, signed local media authorization (`data/governance/AUTH-MEDIA-ACCESS.json`), model weights (`*.pt`), rendered dashboard videos (`demo_dashboard/exports/`), scratch files, virtual environments, and tool caches.*
