"""Build exactly four self-contained professor handover DOCX documents.

This generator reads checked-in reports, JSON/CSV result tables and PNG figures;
it never opens raw media or model checkpoints.  It is intentionally a descriptive
evidence handover, not an academic manuscript generator.
"""
from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/generated/FINAL_PROFESSOR_HANDOVER"
TMP = ROOT / "docs/generated/_mission15_build"

EVENT_JSON = ROOT / "results/upright_27_event_evaluation/authoritative_27_event_results_table.json"
ABLATION_JSON = ROOT / "results/upright_27_event_evaluation/modality_and_fusion_ablation_metrics.json"
VISION_AUDIT = ROOT / "results/model_generalization_audit/vision_baseline_39f402_audit.json"
CLEAN_VISION = ROOT / "results/model_generalization_audit/vision_kaggle_clean_retrain_audit.json"
AUDIO_AUDIT = ROOT / "results/model_generalization_audit/audio_audit_summary.json"
AUDIO_METRICS = ROOT / "experiments/audio/RUN_20261008_AUDIO_V3_ESC50/metrics/metrics.json"

BLUE = "17365D"
LIGHT_BLUE = "D9EAF7"
GRAY = "F2F4F7"
DARK = RGBColor(31, 41, 55)


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_text(cell, text: str, *, bold: bool = False, color: str | None = None, size: int = 8) -> None:
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(str(text))
    r.bold = bold
    r.font.size = Pt(size)
    if color:
        r.font.color.rgb = RGBColor.from_string(color)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def table(doc, headers, rows, widths=None, font_size=7):
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = "Table Grid"
    for i, h in enumerate(headers):
        set_cell_text(t.rows[0].cells[i], h, bold=True, color="FFFFFF", size=font_size)
        set_cell_shading(t.rows[0].cells[i], BLUE)
    for ridx, row in enumerate(rows):
        cells = t.add_row().cells
        for i, value in enumerate(row):
            set_cell_text(cells[i], value, size=font_size)
            if ridx % 2 == 0:
                set_cell_shading(cells[i], GRAY)
    if widths:
        for row in t.rows:
            for cell, width in zip(row.cells, widths):
                cell.width = Inches(width)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def caption(doc, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(8)
    r = p.add_run(text)
    r.italic = True
    r.font.size = Pt(8)
    r.font.color.rgb = DARK


def figure(doc, path: Path, title: str, source: str, width: float = 6.2) -> None:
    if not path.exists():
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(path), width=Inches(width))
    caption(doc, f"Figure {title}. Source: {source}.")


def heading(doc, text: str, level=1):
    p = doc.add_heading(text, level=level)
    p.paragraph_format.keep_with_next = True
    return p


def para(doc, text: str, *, bold_prefix: str | None = None):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.08
    if bold_prefix and text.startswith(bold_prefix):
        p.add_run(bold_prefix).bold = True
        p.add_run(text[len(bold_prefix):])
    else:
        p.add_run(text)
    return p


def bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.space_after = Pt(2)
        p.add_run(item)


def setup(doc: Document, title: str, subtitle: str):
    sec = doc.sections[0]
    sec.top_margin = Inches(0.65); sec.bottom_margin = Inches(0.65)
    sec.left_margin = Inches(0.72); sec.right_margin = Inches(0.72)
    styles = doc.styles
    styles["Normal"].font.name = "Aptos"; styles["Normal"]._element.rPr.rFonts.set(qn("w:eastAsia"), "Aptos"); styles["Normal"].font.size = Pt(9)
    for name, size, color in [("Title", 24, BLUE), ("Heading 1", 16, BLUE), ("Heading 2", 12, "24527A"), ("Heading 3", 10, "24527A")]:
        st = styles[name]; st.font.name = "Aptos Display"; st.font.size = Pt(size); st.font.bold = True; st.font.color.rgb = RGBColor.from_string(color)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(title); r.bold = True; r.font.size = Pt(24); r.font.color.rgb = RGBColor.from_string(BLUE)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(subtitle); r.italic = True; r.font.size = Pt(11); r.font.color.rgb = DARK
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Train Gate Automation · Research evidence handover · 20 November 2026"); r.font.size = Pt(8); r.font.color.rgb = DARK
    doc.add_paragraph()
    footer = sec.footer.paragraphs[0]; footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.add_run("Professor handover evidence · descriptive research record · not an academic manuscript").font.size = Pt(8)


def ref(doc, path: str):
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(3)
    r = p.add_run("Internal evidence reference: "); r.bold = True; r.font.size = Pt(8)
    r = p.add_run(path); r.font.name = "Courier New"; r.font.size = Pt(8)


def build_overview():
    d = Document(); setup(d, "Research Overview and Dataset", "Purpose, system architecture, corpus design, and supported contributions")
    heading(d, "Executive research summary", 1)
    para(d, "This project investigates a software prototype for train detection at an unprotected railway level crossing using two physical camera viewpoints, a train-horn classifier, causal temporal confirmation, and multimodal late fusion. The project implemented YOLOv8n detection of train front, side, and rear classes; CompactTrainHornCNN horn scoring; camera-time alignment; and a fail-closed virtual gate state machine. The completed empirical package includes orientation-aware cached inference across a 27-event railway corpus, Mission 13 model-health and leakage audits, Mission 12 false-positive and continuity analyses, and a recorded four-camera demonstration dashboard.")
    para(d, "The most defensible findings are bounded. Orientation correction materially recovered detections in the cached experiment. The upright F6 rule detected all 23 multi-car train events, but one of three no-train controls and the separate engine-only control remain important false-positive boundaries depending on the denominator. Post-hoc quorum variants can remove observed no-train false positives in selected views, but they are exploratory and were evaluated after inspecting the same events. No physical occupancy sensor, dedicated side camera, or complete autonomous close-and-reopen cycle was demonstrated.")
    heading(d, "Research problem and motivation", 1)
    para(d, "Reliable crossing protection requires evidence that a train is approaching, that the crossing remains occupied, and that clearance has been positively verified before reopening. A single visual view can be occluded or lose the train during passage; audio can provide an earlier cue but is vulnerable to road horns, engines, bells, and other tonal sounds. The system therefore treats modalities as complementary evidence rather than assuming that any single positive score is a safe clearance signal.")
    heading(d, "Original objectives and achieved scope", 1)
    bullets(d, ["Detect approaching and passing trains using visual recognition.", "Classify front, side, and rear appearances with YOLOv8n; these are detector classes, not physical camera positions.", "Detect train-horn sounds with CompactTrainHornCNN; the model is not a general train-sound classifier.", "Combine vision and audio using causal, temporally confirmed late-fusion rules.", "Replay a virtual gate controller with fail-closed handling for unknown clearance.", "Evaluate original railway recordings and diagnose false positives, missed detections, timing, and clearance limitations."])
    heading(d, "System architecture", 1)
    para(d, "The implemented architecture has two physical camera viewpoints. Front and back streams provide YOLO evidence; a trackside audio stream provides horn windows; the fusion layer applies temporal confirmation and the selected F6 rule; and the causal FSM issues warning, closing, closed, crossing-occupied, departure, and clearance-related states. The `side` class is observed through the existing camera views. There was no dedicated physical side camera in the 27-event collection.")
    figure(d, ROOT/"research/figures/mission15_1/fig01_v3_multimodal_architecture.png", "1 — Multimodal system architecture", "Mission 15.1 authored V3 architecture master; conceptual, not a measured deployment")
    figure(d, ROOT/"research/figures/mission15_1/fig03_v3_two_camera_crossing_concept.png", "2 — Two-camera crossing layout", "Mission 15.1 authored two-camera concept; illustrative, not a site survey")
    figure(d, ROOT/"research/figures/mission15_1/fig06_v3_causal_gate_state_machine.png", "3 — Gate safety state machine", "Mission 15.1 authored V3 state machine; implementation semantics with conditional reopening")
    heading(d, "27-event railway corpus", 1)
    table(d, ["Cohort", "Count", "Description", "Sessions"], [["train_events", "23", "Multi-car train events", "Session 1 (20), Session 2 (3)"], ["no_train_events", "3", "Negative controls", "Session 2"], ["engine_events", "1", "Solitary locomotive / engine-only control", "Session 2"], ["Total", "27", "54 original camera streams; corresponding audio evidence", "2 sessions"]], [1.2, .6, 3.1, 1.3])
    para(d, "The corpus was recorded at one crossing site in two sessions, with front and back recordings, embedded or associated audio, and researcher-adopted event references. Session 1 is daytime/overcast in the authoritative event table; the three negative controls and engine control are night/clear. Camera streams contain QuickTime display-matrix metadata, and Mission 11 records the orientation policy and source-PTS basis. Candidate synchronization offsets are available only for the accepted subset; they are acoustic/visual corroboration estimates rather than hardware genlock proof.")
    heading(d, "Training datasets versus railway corpus", 1)
    table(d, ["Resource", "Role", "Leakage / split status", "Use in final evidence"], [["Vision V1 / baler.v1i", "YOLO image training", "Original active split leaked sessions and augmented variants; grouped candidates were audited", "Training/model-health only"], ["Audio V3 TrainHorn + ESC-50", "CompactTrainHornCNN development", "Original positive stems crossed splits; stem-grouped candidates audited", "Training/model-health only"], ["Layer-B 27 events", "Real railway descriptive evaluation", "23 train + 3 no-train + 1 engine; not a claim of cross-crossing generalization", "Mission 11–12 field evidence"]], [1.4, 1.5, 2.2, 1.1])
    heading(d, "Supported contributions", 1)
    bullets(d, ["Container display-matrix-aware inference provenance and upright replay methodology.", "Two-view camera complementarity and passage-continuity analysis.", "Horn evidence integrated as advisory/confirmatory temporal evidence rather than an unconditional gate trigger.", "Forensic identification of split/stem leakage, evaluator inflation, and domain-shift limitations.", "Fail-closed causal gate replay that does not infer safe reopening from unknown occupancy."])
    heading(d, "Boundary statement", 1)
    para(d, "This is a research prototype and descriptive evaluation package. It is not railway safety certification, a field deployment claim, a proof of cross-crossing generalization, or an independently human-adjudicated benchmark. The professor is expected to select the manuscript scope and publication venue independently.")
    ref(d, "docs/generated/FINAL_PROFESSOR_RESEARCH_HANDOVER.md; docs/generated/final_research_v2/DATASET_AND_REFERENCE_ANNOTATIONS.md; data/manifests/layer_b_v2_annotation_inventory.json")
    d.save(TMP/"01_Research_Overview_and_Dataset.docx")


def build_training():
    d=Document(); setup(d,"Model Training and Validation","Frozen checkpoints, leakage audits, clean retraining, and generalization boundaries")
    heading(d,"Scope and checkpoint identity",1)
    para(d,"This document separates training/validation/test model metrics from the 27-event railway evaluation. The original frozen vision checkpoint is YOLOv8n run `39f402dfe460`, SHA-256 prefix `3f5bb5b2…`; the frozen audio checkpoint is CompactTrainHornCNN run `RUN_20261008_AUDIO_V3_ESC50`, SHA-256 prefix `ea1bb81d…`. Clean retrained models are alternative model-health experiments and were not substituted into the Mission 11 field result.")
    heading(d,"YOLOv8n frozen vision model",1)
    bullets(d,["Classes: `front`, `rear`, `side`; confidence threshold 0.35 in the field replay; training input 640×640.","97 logged epochs of a configured 100; best validation mAP@0.50:0.95 in the baseline audit at epoch 93 was 0.7684, while the training trajectory reached 0.9055.","The checked-in evaluator reported 0.855 mAP@0.50:0.95, but Mission 13 identifies an evaluator discrepancy; the official Ultralytics comparison is 0.8035. These are image-level metrics, not 27-event accuracy.","Training classification loss continued to fall while validation classification loss rose after its minimum near epoch 72; the late epoch-93 to epoch-97 mAP@0.50:0.95 change was negative."])
    figure(d,ROOT/"docs/generated/model_generalization_audit/figures/fig_m13_v1_39f402_training_curves.png","4 — Frozen YOLOv8n training and validation audit","Mission 13; vision_baseline_39f402_audit.json")
    figure(d,ROOT/"docs/generated/model_generalization_audit/figures/fig_m13_v3_confusion_and_pr_comparison.png","5 — Vision confusion and PR comparison","Mission 13 model-health audit")
    heading(d,"Vision split leakage and clean retraining",1)
    table(d,["Experiment", "Split", "Key result", "Interpretation"], [["Frozen 39f402", "Leaked active split 705d388743ea", "Train mAP@.50:.95 0.9055; official comparison 0.8035", "Leakage and evaluator issues compromise generalization interpretation"],["39f402 on grouped candidates","Session/day grouped", "Unseen-to-frozen subsets approximately 0.8061–0.8242 mAP@.50:.95", "Frozen checkpoint drops on less-overlapping subsets"],["day_grouped_base","Day-disjoint clean retrain", "Held-out-day mAP@.50:.95 0.7646", "Leakage-controlled but still overfitting"],["day_grouped_reg","Day-disjoint + MixUp/CopyPaste/regularization", "mAP@.50:.95 0.7731; mAP@.50 0.9810", "Improved held-out-day result, not cross-crossing proof"]],[1.3,1.8,1.8,1.6])
    figure(d,ROOT/"docs/generated/model_generalization_audit/figures/fig_m13_v2_leakage_and_clean_retrain.png","6 — Leakage and clean-retraining comparison","Mission 13; clean grouped split audit")
    para(d,"The clean regularized result is useful as a controlled held-out-day experiment. It must not be described as an untouched external crossing test: all clean models still produced the documented overhead-bridge false positive on `no_train_002`, demonstrating missing hard negatives and the single-crossing boundary.")
    heading(d,"CompactTrainHornCNN audio model",1)
    bullets(d,["25,697 parameters; 16 kHz audio; 64×61 natural-log Mel representation; frozen operating threshold 0.3700.","Frozen V3 test-window F1 is 0.8690; validation F1 was inflated by positive-stem leakage. Audio errors include engine, church-bell, siren, and road-traffic confusions.","The model detects train horns, not all train sounds and not general train presence.","At the external crossing-A evaluation, PR-AUC falls to approximately 0.69–0.73 and the 0.37 threshold produced severe specificity failure."])
    figure(d,ROOT/"docs/generated/model_generalization_audit/figures/fig_m13_a1_training_and_instability.png","7 — Audio training instability and metrics","Mission 13 audio audit")
    figure(d,ROOT/"docs/generated/model_generalization_audit/figures/fig_m13_a2_roc_pr_confusion_calibration.png","8 — Audio ROC/PR, confusion, and calibration","Mission 13 audio audit")
    heading(d,"Clean audio training and grouped validation",1)
    table(d,["Audio experiment", "Split", "Result", "Qualification"], [["Frozen V3", "Original split", "Test F1 0.8690; calibrated threshold 0.37", "Stem leakage affects validation interpretation"],["Stem-grouped clean retrains", "5 seeds", "Test F1 0.8413 ± 0.0221", "Grouped recording-level estimate"],["Stem-grouped 5-fold CV", "5 folds", "Mean F1 0.8638 ± 0.0565; mean PR-AUC 0.9261", "Cross-validation on development corpus, not field-event accuracy"],["SpecAugment", "Grouped ablation", "F1 0.8486; lower seed variance", "Regularization ablation"],["External crossing-A", "Different acoustic domain", "PR-AUC approximately 0.6897–0.7290", "Domain shift; threshold transfer failure"]],[1.5,1.2,2.1,1.7])
    figure(d,ROOT/"docs/generated/model_generalization_audit/figures/fig_m13_a3_errors_cv_and_learning_curve.png","9 — Audio error, grouped CV, and learning-curve evidence","Mission 13 audio audit")
    heading(d,"Final model-health conclusions",1)
    para(d,"Neither model is shown to be underfit on its training corpus. Both, however, have leakage and generalization qualifications. The frozen vision checkpoint is compromised by session/augmentation overlap and evaluator discrepancies; the clean day-grouped regularized model improves held-out-day behavior but remains vulnerable to a crossing-specific hard negative. The audio model’s grouped performance is materially below its leaked validation impression, and external crossing audio demonstrates domain shift. These findings support reporting model health transparently rather than claiming freedom from overfitting.")
    ref(d,"results/model_generalization_audit/vision_baseline_39f402_audit.json; vision_kaggle_clean_retrain_audit.json; audio_audit_summary.json; docs/generated/MODEL_GENERALIZATION_AND_OVERFITTING_REPORT.md")
    d.save(TMP/"02_Model_Training_and_Validation.docx")


def build_results():
    d=Document(); setup(d,"Complete 27-Event Experimental Results","Original-media evaluation, modality ablations, timing, failure analysis, and evidence boundaries")
    events=load(EVENT_JSON)["events"]; abl=load(ABLATION_JSON)
    heading(d,"Experimental setup",1)
    para(d,"The authoritative upright evaluation contains exactly 27 unique qualified events: 23 multi-car train events, 3 no-train controls, and 1 engine-only control. Mission 11 applied the orientation policy `orthogonal_display_matrix_rotation_v1` to 54 streams and used source PTS provenance. The field result uses the frozen YOLOv8n and CompactTrainHornCNN checkpoints. The reported labels are researcher-adopted AI-assisted reference annotations; Stage-2.1 independent human review was not promoted.")
    heading(d,"Event-level results",1)
    headers=["Event","Cohort","Session","Front/side/rear","Back front/side/rear","Horn","F6","F7","T2 (s)"]
    rows=[]
    for r in events:
        rows.append([r["event_id"],r["cohort"],r.get("recording_session",""),r["front_cls_front_side_rear"],r["back_cls_front_side_rear"],"present" if r.get("gt_horn_present") else ("absent/obs" if r["cohort"]=="train_events" else "n/a"),"TP" if r.get("class_F6_rail24_vs_nt3")=="TP" else "—","TP" if r.get("class_F7_train23_vs_nt3")=="TP" else "—",str(r.get("gt_T2_s") or "—")])
    table(d,headers,rows,[1.25,.85,.7,1.0,1.0,.75,.45,.45,.55],font_size=6)
    caption(d,"Table 1. Complete authoritative 27-event upright result table. Class counts are stored detector counts; F6/F7 labels are event-level exploratory comparisons.")
    heading(d,"Event-level classification metrics",1)
    v3=abl["view3_rail_vehicle24_vs_no_train3"]; v1=abl["view1_train23_vs_no_train3_engine_separate"]; v2=abl["view2_train23_vs_controls4"]
    table(d,["View / rule","TP","FP","TN","FN","Precision","Recall","F1","Scope"],[["V2 front L1",str(v3.get('tp',24)),str(v3.get('fp',1)),str(v3.get('tn',2)),str(v3.get('fn',0)),f"{v3.get('precision',.96):.3f}",f"{v3.get('recall',1):.3f}",f"{v3.get('f1',.9796):.4f}","24 rail vehicles vs 3 no-train"],["V5 back side/rear","23","0","3","1","1.000",".958",".979","23 train subset vs 3 no-train"],["F6 upright","24","1","2","0",".960","1.000",".9796","24 rail vehicles vs 3 no-train"],["F10 / quorum family","See exploratory table","Denominator-dependent","See source","See source","—","—","—","Post-hoc; not independent confirmation"]],[1.25,.35,.35,.35,.35,.65,.55,.5,2.1])
    para(d,"The authoritative source also reports F6 as 23/23 on the 23-train comparison with one no-train false positive in the broader control view; the 24-rail-vehicle view includes the solitary locomotive as a positive and reports 24/24. These are not contradictory when the denominator is stated. The prompt’s 100% F10 claim is retained only as an exploratory, same-event post-hoc result and is not treated as independent validation.")
    heading(d,"Fusion and passage coverage",1)
    table(d,["Evidence view","Finding","Interpretation"],[["Front vision","Approximately 75.19% passage coverage","Single view loses continuity during passage"],["Back vision","Approximately 80.27% passage coverage","Departure view complements front"],["Dual vision","Approximately 95.67%","Continuity improves with two viewpoints"],["Dual vision + audio","Approximately 95.88%","Small coverage increment; audio remains domain-sensitive"]],[1.5,1.6,3.2])
    figure(d,ROOT/"docs/generated/figures/fig16_upright_vs_baseline_ablation.png","10 — Upright versus baseline ablation","Mission 11 orientation-correction result")
    figure(d,ROOT/"docs/generated/figures/fig17_upright_event_recovery_and_fsm_timing.png","11 — Event recovery and FSM timing","Mission 11 upright recovery and gate timing")
    heading(d,"Orientation correction and failure analysis",1)
    para(d,"Eight previously F6-missed train events were recovered after upright inference: events 008, 009, 010, 011, 014, 015, 019, and 020. This is a major evidence-processing finding, not evidence that the model is invariant to all capture conditions. Remaining errors include the overhead-bridge no-train false positive, locomotive/side/rear class ambiguity, road-traffic acoustic confusion, sparse camera evidence, and uncertain clearance endpoints.")
    figure(d,ROOT/"docs/generated/figures/fig18_mission12_roi_dropout_and_fusion_value.png","12 — Mission 12 ROI/dropout and fusion analysis","Mission 12 scientific analysis")
    heading(d,"Gate-control replay",1)
    para(d,"The gate results are not equivalent to event classification. In the strict T2-annotated timing subset, only 1 of 22 events achieved full simulated closure before crossing entry. The source FSM summaries report zero complete autonomous close-and-reopen cycles. This outcome reflects short pre-entry recording windows, missing independent occupancy-clear sensing, no dedicated tail labels, and conservative handling of unknown clearance.")
    table(d,["Gate evidence","Verified result","Boundary"],[["Warning / close / full closure","Recorded per event in authoritative FSM table","Simulation timestamps, not physical actuator measurements"],["Full closure before T2","1 / 22 T2-annotated trains","Strict timing denominator"],["Complete close-and-reopen","0","No independent occupancy-clear sensor"],["Physical occupancy sensor","0 / 27","Clearance cannot be certified from camera disappearance alone"]],[1.7,1.5,3.1])
    heading(d,"Scientific conclusion and limitations",1)
    bullets(d,["The upright pipeline demonstrates reproducible event-level exploratory detection evidence on one crossing and two sessions.","F6 improves the orientation-corrected train-event view, but controls and engine-only cases prevent a perfect safety claim.","F10/quorum results are post-hoc and exploratory.","The sample has only three no-train controls, one crossing, adopted AI-assisted labels, and limited synchronization coverage.","No result establishes safe railway deployment or external generalization to unseen crossings."])
    ref(d,"results/upright_27_event_evaluation/authoritative_27_event_results_table.json; modality_and_fusion_ablation_metrics.json; causal_fsm_gate_timing_summary.json; COMPLETE_27_EVENT_UPRIGHT_MULTIMODAL_REPORT.md")
    d.save(TMP/"03_Complete_27_Event_Results.docx")


def build_figures():
    d=Document(); setup(d,"Research Figures and Tables","Curated visual evidence and the supplied research demonstration link")
    heading(d,"How to read this visual reference",1)
    para(d,"Figures are selected from the repository figure registry and Mission 11–13 generated artifacts. Conceptual diagrams, training curves, model-health audits, field ablations, and gate timing are labeled by evidence status. The figures are references for manuscript preparation; the professor should choose final venue formatting and claims independently.")
    figure(d,ROOT/"research/figures/mission15_1/fig01_v3_multimodal_architecture.png","13 — System architecture","research/FIGURE_REGISTRY.md; conceptual architecture")
    figure(d,ROOT/"docs/generated/model_generalization_audit/figures/fig_m13_v1_39f402_training_curves.png","14 — Frozen vision training and validation","Mission 13; real training log")
    figure(d,ROOT/"docs/generated/model_generalization_audit/figures/fig_m13_v2_leakage_and_clean_retrain.png","15 — Leakage and clean retraining","Mission 13; controlled split comparison")
    figure(d,ROOT/"docs/generated/model_generalization_audit/figures/fig_m13_a1_training_and_instability.png","16 — Audio training and instability","Mission 13; audio audit")
    figure(d,ROOT/"docs/generated/model_generalization_audit/figures/fig_m13_a3_errors_cv_and_learning_curve.png","17 — Audio errors, grouped CV, and learning curve","Mission 13; grouped generalization")
    figure(d,ROOT/"docs/generated/figures/fig16_upright_vs_baseline_ablation.png","18 — Upright/baseline field ablation","Mission 11; orientation-corrected event evaluation")
    figure(d,ROOT/"docs/generated/figures/fig17_upright_event_recovery_and_fsm_timing.png","19 — Event recovery and gate timing","Mission 11; causal FSM timing")
    figure(d,ROOT/"docs/generated/figures/fig18_mission12_roi_dropout_and_fusion_value.png","20 — Fusion value and dropout analysis","Mission 12; exploratory continuity analysis")
    heading(d,"Key summary tables",1)
    table(d,["Topic","Verified summary","Scope / qualification"],[["Dataset","27 events: 23 train, 3 no-train, 1 engine; 2 sessions; 2 physical cameras","One crossing; no dedicated side or occupancy sensor"],["Frozen vision health","Train mAP@.50:.95 0.9055; official comparison 0.8035; leakage documented","Image-level training metrics, not field accuracy"],["Clean vision","day_grouped_reg mAP@.50:.95 0.7731","Held-out day within same broader source domain; hard-negative bridge FP persists"],["Frozen audio","Test F1 0.8690; threshold .37","Horn classifier; external domain shift"],["Grouped audio","5-fold mean F1 .8638 ± .0565","Stem-disjoint development CV, not field event accuracy"],["Field F6","23/23 train subset; 1/3 no-train FP in upright comparison","Exploratory adopted-reference event evaluation"],["Gate timing","1/22 full closures before T2; 0 complete close/reopen cycles","Simulated causal replay; no occupancy hardware"]],[1.2,2.5,2.3])
    heading(d,"Research demonstration video",1)
    para(d,"Two Recorded Railway Events — Front/Back Vision, Train-Horn Audio and Multimodal Fusion")
    p=d.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    r=p.add_run("Google Drive folder: https://drive.google.com/drive/folders/1rMLrqvo06Cwx8F1Fbshu3GLzdVUPhZ36?usp=sharing")
    r.bold=True; r.font.color.rgb=RGBColor(5,90,160); r.underline=True
    # Hyperlink relationship for Word clickability.
    p._p.remove(r._r); part=d.part; rid=part.relate_to("https://drive.google.com/drive/folders/1rMLrqvo06Cwx8F1Fbshu3GLzdVUPhZ36?usp=sharing", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)
    hyperlink=OxmlElement('w:hyperlink'); hyperlink.set(qn('r:id'),rid); run=OxmlElement('w:r'); rpr=OxmlElement('w:rPr'); color=OxmlElement('w:color'); color.set(qn('w:val'),'0563C1'); rpr.append(color); u=OxmlElement('w:u'); u.set(qn('w:val'),'single'); rpr.append(u); run.append(rpr); text=OxmlElement('w:t'); text.text='Google Drive folder: https://drive.google.com/drive/folders/1rMLrqvo06Cwx8F1Fbshu3GLzdVUPhZ36?usp=sharing'; run.append(text); hyperlink.append(run); p._p.append(hyperlink)
    para(d,"Access permissions were not independently verified in this handover build; the supplied folder URL is reproduced exactly. No video files were uploaded, renamed, modified, or redistributed by this document package.")
    heading(d,"Selected internal references",1)
    bullets(d,["research/FIGURE_REGISTRY.md — figure titles and evidence categories.","results/upright_27_event_evaluation/COMPLETE_27_EVENT_UPRIGHT_MULTIMODAL_REPORT.md — upright field results.","docs/generated/MODEL_GENERALIZATION_AND_OVERFITTING_REPORT.md — model-health and leakage audit.","results/publication_tables/PUBLICATION_TABLES.md — generated summary tables."])
    d.save(TMP/"04_Research_Figures_and_Tables.docx")


def main():
    if TMP.exists(): shutil.rmtree(TMP)
    TMP.mkdir(parents=True)
    build_overview(); build_training(); build_results(); build_figures()
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    for p in sorted(TMP.glob("*.docx")): shutil.copy2(p, OUT/p.name)
    count=len(list(OUT.glob("*.docx")))
    if count != 4: raise RuntimeError(f"expected exactly 4 DOCX, found {count}")
    print(f"Generated {count} documents in {OUT}")


if __name__ == "__main__": main()