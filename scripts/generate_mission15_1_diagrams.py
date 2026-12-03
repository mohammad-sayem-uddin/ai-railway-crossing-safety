"""Create publication-oriented Mission 15.1 conceptual diagrams.

SVG files are the editable masters. PNGs are Chromium-rendered derivatives for
Word compatibility. This script contains no experimental measurements.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/figures/mission15_1"
CHROME = Path.home() / "Library/Caches/ms-playwright/chromium-1243/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"

CSS = """
<style>
.bg{fill:#fff}.title{font:700 30px Arial,sans-serif;fill:#102A43}.subtitle{font:400 15px Arial,sans-serif;fill:#52606D}.lane{fill:#F5F8FB;stroke:#CBD5E1;stroke-width:2}.laneTitle{font:700 17px Arial,sans-serif;fill:#243B53;letter-spacing:1px}.box{fill:#fff;stroke:#356D9D;stroke-width:2}.boxTeal{fill:#F0FBFA;stroke:#178A87;stroke-width:2}.boxBlue{fill:#EEF6FF;stroke:#2F75B5;stroke-width:2}.boxAmber{fill:#FFF8E8;stroke:#C78A16;stroke-width:2}.boxRed{fill:#FFF2F0;stroke:#C64B46;stroke-width:2}.boxGray{fill:#F5F7FA;stroke:#829AB1;stroke-width:2}.h{font:700 16px Arial,sans-serif;fill:#102A43}.t{font:400 13px Arial,sans-serif;fill:#243B53}.small{font:400 11px Arial,sans-serif;fill:#52606D}.tiny{font:400 10px Arial,sans-serif;fill:#52606D}.arrow{fill:none;stroke:#356D9D;stroke-width:2.5;marker-end:url(#arrow)}.arrowTeal{fill:none;stroke:#178A87;stroke-width:2.5;marker-end:url(#arrowTeal)}.arrowRed{fill:none;stroke:#C64B46;stroke-width:2.5;stroke-dasharray:7 5;marker-end:url(#arrowRed)}.dashed{stroke-dasharray:7 5}.state{fill:#fff;stroke:#315A7D;stroke-width:2.5}.stateClosed{fill:#EEF6FF;stroke:#2F75B5;stroke-width:2.5}.stateFault{fill:#FFF2F0;stroke:#C64B46;stroke-width:2.5}.guard{font:700 11px Arial,sans-serif;fill:#7B341E}.legend{fill:#F8FAFC;stroke:#CBD5E1;stroke-width:1.5}.mono{font:400 11px Menlo,monospace;fill:#334E68}
</style>
"""


def svg1() -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="930" viewBox="0 0 1600 930">
<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#356D9D"/></marker><marker id="arrowTeal" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#178A87"/></marker><marker id="arrowRed" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#C64B46"/></marker></defs>{CSS}
<rect class="bg" width="1600" height="930"/><text class="title" x="70" y="55">V3 four-layer multimodal crossing-protection architecture</text><text class="subtitle" x="70" y="83">Two physical camera viewpoints · horn-specific audio support · causal fail-closed control</text>
<rect class="lane" x="50" y="120" width="330" height="660" rx="16"/><rect class="lane" x="410" y="120" width="350" height="660" rx="16"/><rect class="lane" x="790" y="120" width="350" height="660" rx="16"/><rect class="lane" x="1170" y="120" width="380" height="660" rx="16"/>
<text class="laneTitle" x="80" y="160">1 · SENSORS</text><text class="laneTitle" x="440" y="160">2 · PERCEPTION</text><text class="laneTitle" x="820" y="160">3 · CAUSAL EVIDENCE</text><text class="laneTitle" x="1200" y="160">4 · CONTROL OUTPUT</text>
<rect class="boxBlue" x="80" y="205" width="270" height="100" rx="12"/><text class="h" x="100" y="238">Physical front camera</text><text class="t" x="100" y="264">Approach / front viewpoint</text><text class="small" x="100" y="286">Video frames + source PTS</text>
<rect class="boxBlue" x="80" y="350" width="270" height="100" rx="12"/><text class="h" x="100" y="383">Physical back camera</text><text class="t" x="100" y="409">Passage / departure viewpoint</text><text class="small" x="100" y="431">Video frames + source PTS</text>
<rect class="boxAmber" x="80" y="510" width="270" height="105" rx="12"/><text class="h" x="100" y="543">Microphone / audio track</text><text class="t" x="100" y="569">Train-horn evidence only</text><text class="small" x="100" y="592">1.0 s window · 0.5 s hop</text>
<rect class="boxGray" x="80" y="665" width="270" height="72" rx="12"/><text class="h" x="100" y="696">Source provenance</text><text class="small" x="100" y="718">Health, availability, orientation, PTS</text>
<rect class="box" x="450" y="220" width="270" height="125" rx="12"/><text class="h" x="470" y="253">YOLOv8n detector</text><text class="t" x="470" y="280">Classes: front · side · rear</text><text class="small" x="470" y="303">Confidence ≥ 0.35; upright frames</text><text class="small" x="470" y="324">Side is a class, not a camera</text>
<rect class="boxTeal" x="450" y="390" width="270" height="110" rx="12"/><text class="h" x="470" y="423">CompactTrainHornCNN</text><text class="t" x="470" y="450">Horn probability</text><text class="small" x="470" y="474">Frozen detector threshold 0.37</text>
<rect class="boxGray" x="450" y="545" width="270" height="125" rx="12"/><text class="h" x="470" y="578">Source + temporal filters</text><text class="t" x="470" y="605">Freshness · persistence · health</text><text class="small" x="470" y="629">Vision confirmation: 2 frames</text><text class="small" x="470" y="650">Audio confirmation: 0.75, k=2 (F6)</text>
<rect class="boxAmber" x="830" y="215" width="270" height="125" rx="12"/><text class="h" x="850" y="248">Evidence fusion</text><text class="t" x="850" y="275">F6: front L1 OR back</text><text class="t" x="850" y="296">side/rear L1 OR audio</text><text class="small" x="850" y="320">Exploratory selected rule; frozen weights</text>
<rect class="boxTeal" x="830" y="385" width="270" height="120" rx="12"/><text class="h" x="850" y="418">Occupancy verifier</text><text class="t" x="850" y="445">OCCUPIED / CLEAR / UNKNOWN</text><text class="small" x="850" y="469">Missing or contradictory → hold closed</text><text class="small" x="850" y="489">No physical sensor in 27-event corpus</text>
<rect class="boxGray" x="830" y="550" width="270" height="112" rx="12"/><text class="h" x="850" y="583">V3 causal FSM</text><text class="t" x="850" y="610">11 CrossingStates + Rule IDs</text><text class="small" x="850" y="634">Source faults and EOF fail safe</text>
<rect class="boxRed" x="1205" y="215" width="310" height="105" rx="12"/><text class="h" x="1225" y="248">Warning / virtual gate closing</text><text class="t" x="1225" y="276">Decision-driven software replay</text><text class="small" x="1225" y="298">Not a certified actuator</text>
<rect class="boxBlue" x="1205" y="375" width="310" height="120" rx="12"/><text class="h" x="1225" y="408">Passage supervision</text><text class="t" x="1225" y="435">TRAIN_PRESENT / CROSSING_OCCUPIED</text><text class="small" x="1225" y="459">Back positive departure evidence</text><text class="small" x="1225" y="480">No disappearance-only clearance</text>
<rect class="boxTeal" x="1205" y="550" width="310" height="112" rx="12"/><text class="h" x="1225" y="583">Conditional opening</text><text class="t" x="1225" y="610">Rear confirmed + occupancy CLEAR</text><text class="small" x="1225" y="634">Clearance dwell + healthy sources</text>
<rect class="boxRed" x="1205" y="705" width="310" height="52" rx="12"/><text class="h" x="1225" y="738">FAULT_FAIL_SAFE → CLOSED</text>
<path class="arrow" d="M350 255 H450"/><path class="arrow" d="M350 400 H450"/><path class="arrow" d="M350 560 H450"/><path class="arrow" d="M350 700 H420 V600 H450"/>
<path class="arrow" d="M720 280 H830"/><path class="arrow" d="M720 445 H790 V270 H830"/><path class="arrow" d="M720 605 H790 V300 H830"/><path class="arrowTeal" d="M1100 275 H1205"/><path class="arrowTeal" d="M1100 445 H1205"/><path class="arrow" d="M1100 605 H1160 V430 H1205"/><path class="arrowTeal" d="M1100 445 H1160 V605 H1205"/><path class="arrowRed" d="M1100 605 H1160 V731 H1205"/>
<rect class="legend" x="55" y="815" width="1490" height="75" rx="10"/><text class="small" x="80" y="842">Solid paths = baseline evidence flow · teal = clearance/opening guard · red = fail-safe/hold-closed path ·</text><text class="small" x="80" y="865">Audio supports presence/clearance dwell; it does not independently certify an empty crossing. Reopening was not completed in the real 27-event recordings.</text>
</svg>'''


def svg2() -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900" viewBox="0 0 1600 900"><defs><marker id="arrow" markerWidth="12" markerHeight="12" refX="10" refY="6" orient="auto"><path d="M0,0 L12,6 L0,12 z" fill="#356D9D"/></marker></defs>{CSS}<rect class="bg" width="1600" height="900"/><text class="title" x="70" y="55">Two-camera crossing concept · spatial observation, not a measured site survey</text><text class="subtitle" x="70" y="83">Conceptual layout only — exact distances, angles, and blind-spot boundaries were not measured in the 27-event corpus</text>
<rect x="90" y="145" width="1420" height="640" rx="20" fill="#F7FAFC" stroke="#CBD5E1" stroke-width="2"/>
<rect x="115" y="325" width="1370" height="230" fill="#DDE5EC" stroke="#829AB1" stroke-width="2"/><rect x="115" y="390" width="1370" height="100" fill="#596A7A"/><path d="M115 410 H1485 M115 470 H1485" stroke="#E6EEF5" stroke-width="10"/><path d="M115 397 H1485 M115 483 H1485" stroke="#233B53" stroke-width="6"/>
<rect x="635" y="145" width="330" height="640" fill="#EAF1F7" stroke="#356D9D" stroke-width="2"/><text class="h" x="700" y="205">ROAD CROSSING</text><text class="small" x="692" y="230">conflict / occupancy region</text><rect x="625" y="300" width="350" height="24" rx="12" fill="#C78A16"/><text class="h" x="713" y="293">BARRIER / GATE</text>
<path d="M700 350 V530 M900 350 V530" stroke="#FFFFFF" stroke-width="6" stroke-dasharray="12 10"/><path d="M160 270 H560" class="arrow"/><text class="h" x="180" y="240">TRAIN APPROACH</text><text class="small" x="180" y="260">front-view observation region</text><path d="M1430 620 H1040" class="arrow"/><text class="h" x="1190" y="675">TRAIN DEPARTURE</text><text class="small" x="1190" y="696">back-view observation region</text>
<g transform="translate(180 205)"><circle cx="0" cy="0" r="28" fill="#2F75B5"/><path d="M-12 -8 L18 0 L-12 8 z" fill="#fff"/><text class="h" x="-80" y="-48">FRONT CAMERA</text><text class="small" x="-80" y="-28">physical viewpoint</text></g><path d="M208 205 Q400 250 635 330" fill="none" stroke="#2F75B5" stroke-width="3" stroke-dasharray="10 8" marker-end="url(#arrow)"/>
<g transform="translate(1390 675)"><circle cx="0" cy="0" r="28" fill="#178A87"/><path d="M12 -8 L-18 0 L12 8 z" fill="#fff"/><text class="h" x="-110" y="-48">BACK CAMERA</text><text class="small" x="-110" y="-28">physical viewpoint</text></g><path d="M1362 675 Q1200 620 965 545" fill="none" stroke="#178A87" stroke-width="3" stroke-dasharray="10 8" marker-end="url(#arrow)"/>
<rect class="boxBlue" x="165" y="610" width="330" height="100" rx="12"/><text class="h" x="185" y="642">Front view</text><text class="t" x="185" y="668">YOLO front/side/rear classes</text><text class="small" x="185" y="690">Approach evidence; source PTS</text>
<rect class="boxTeal" x="1085" y="205" width="330" height="100" rx="12"/><text class="h" x="1105" y="237">Back view</text><text class="t" x="1105" y="263">YOLO side/rear departure evidence</text><text class="small" x="1105" y="285">Does not certify clearance alone</text>
<rect class="boxAmber" x="1010" y="720" width="430" height="52" rx="10"/><text class="small" x="1030" y="752">No dedicated side camera · no physical occupancy sensor in 27 events</text>
<rect class="legend" x="115" y="805" width="1370" height="58" rx="10"/><text class="small" x="140" y="830">Conceptual observation regions are illustrative. Recorded evidence used two physical camera viewpoints; `side` is a detector class.</text><text class="small" x="140" y="850">Camera-time calibration exists only for a supported subset and is not equivalent to hardware genlock or measured safety-zone geometry.</text>
</svg>'''


def state_box(x, y, w, h, name, gate, cls="state"):
    return f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="14"/><text class="h" x="{x+18}" y="{y+31}">{name}</text><text class="small" x="{x+18}" y="{y+55}">Gate: {gate}</text>'


def svg3() -> str:
    # Exact CrossingState enum values and principal allowed transitions from state_machine.py.
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="1080" viewBox="0 0 1800 1080"><defs><marker id="arrow" markerWidth="11" markerHeight="11" refX="10" refY="5" orient="auto"><path d="M0,0 L11,5 L0,10 z" fill="#356D9D"/></marker><marker id="red" markerWidth="11" markerHeight="11" refX="10" refY="5" orient="auto"><path d="M0,0 L11,5 L0,10 z" fill="#C64B46"/></marker></defs>{CSS}<rect class="bg" width="1800" height="1080"/><text class="title" x="70" y="55">V3 causal gate-control state machine</text><text class="subtitle" x="70" y="83">Eleven implemented CrossingStates · conditional reopening · fail-closed handling</text>
{state_box(90,180,255,100,'IDLE','OPEN')}{state_box(430,180,255,100,'TRAIN_APPROACHING','OPEN')}{state_box(770,180,255,100,'WARNING','OPEN')}{state_box(1110,180,255,100,'GATE_CLOSING','CLOSING')}{state_box(1450,180,255,100,'TRAIN_PRESENT','CLOSED','stateClosed')}
{state_box(1450,425,255,100,'CROSSING_OCCUPIED','CLOSED','stateClosed')}{state_box(1110,650,255,100,'TRAIN_DEPARTING','CLOSED','stateClosed')}{state_box(770,650,255,100,'REAR_CONFIRMED','CLOSED','stateClosed')}{state_box(430,650,255,100,'CROSSING_CLEAR','CLOSED','stateClosed')}{state_box(90,650,255,100,'GATE_OPENING','OPENING','boxTeal')}{state_box(90,430,255,100,'FAULT_FAIL_SAFE','CLOSED','stateFault')}
<path class="arrow" d="M345 230 H430"/><text class="guard" x="355" y="215">L1 evidence</text><path class="arrow" d="M685 230 H770"/><text class="guard" x="695" y="215">2-frame confirm</text><path class="arrow" d="M1025 230 H1110"/><text class="guard" x="1035" y="215">warning dwell</text><path class="arrow" d="M1365 230 H1450"/><text class="guard" x="1375" y="215">close command</text><path class="arrow" d="M1575 280 V425"/><text class="guard" x="1590" y="360">side/back presence</text><path class="arrow" d="M1450 475 H1365 V700"/><text class="guard" x="1370" y="490">departure evidence</text><path class="arrow" d="M1110 700 H1025"/><text class="guard" x="1040" y="685">rear confirmed</text><path class="arrowTeal" d="M770 700 H685"/><text class="guard" x="705" y="685">occupancy CLEAR</text><path class="arrowTeal" d="M430 700 H345"/><text class="guard" x="350" y="685">dwell + healthy sources</text><path class="arrowTeal" d="M90 700 V280"/><text class="guard" x="105" y="480">opening complete</text>
<path class="arrowRed" d="M430 480 H345"/><text class="guard" x="360" y="465">source fault / EOF</text><path class="arrowRed" d="M770 230 Q720 480 345 480"/><path class="arrowRed" d="M1450 475 Q1300 480 345 480"/><path class="arrowRed" d="M770 700 Q650 560 345 480"/>
<path class="arrowRed" d="M430 700 Q260 590 345 280"/><text class="guard" x="160" y="600">new train / contradiction</text>
<rect class="legend" x="70" y="850" width="1660" height="155" rx="12"/><text class="h" x="95" y="882">Guard semantics</text><text class="small" x="95" y="908">• Front vision can initiate warning/closure after causal confirmation. Audio is supporting evidence; optional audio wake-up is configuration-dependent.</text><text class="small" x="95" y="932">• Departure/rear evidence does not authorize opening by itself. Opening requires affirmative occupancy CLEAR, healthy required sources, no contradiction, and clearance dwell.</text><text class="small" x="95" y="956">• UNKNOWN, MISSING, STALE, CONTRADICTORY occupancy, source loss, EOF during passage, or a new train interrupts clearance and holds the gate closed.</text><text class="small" x="95" y="980">• Reopening is a conditional software capability. Complete verified automatic close-and-reopen cycles were not demonstrated in the real 27-event recordings.</text>
</svg>'''


def svg2_clean() -> str:
    """More spacious camera geometry with labels kept off routed arrows."""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900" viewBox="0 0 1600 900"><defs><marker id="arrow" markerWidth="12" markerHeight="12" refX="10" refY="6" orient="auto"><path d="M0,0 L12,6 L0,12 z" fill="#356D9D"/></marker></defs>{CSS}<rect class="bg" width="1600" height="900"/><text class="title" x="70" y="55">Two-camera crossing concept · spatial observation, not a measured site survey</text><text class="subtitle" x="70" y="83">Conceptual layout only — exact distances, angles, and blind-spot boundaries were not measured in the 27-event corpus</text>
<rect x="90" y="145" width="1420" height="640" rx="20" fill="#F7FAFC" stroke="#CBD5E1" stroke-width="2"/>
<rect x="115" y="325" width="1370" height="230" fill="#DDE5EC" stroke="#829AB1" stroke-width="2"/><rect x="115" y="390" width="1370" height="100" fill="#596A7A"/><path d="M115 410 H1485 M115 470 H1485" stroke="#E6EEF5" stroke-width="10"/><path d="M115 397 H1485 M115 483 H1485" stroke="#233B53" stroke-width="6"/>
<rect x="635" y="145" width="330" height="640" fill="#EAF1F7" stroke="#356D9D" stroke-width="2"/><text class="h" x="710" y="205">ROAD CROSSING</text><text class="small" x="700" y="230">conflict / occupancy region</text><rect x="625" y="300" width="350" height="24" rx="12" fill="#C78A16"/><text class="h" x="713" y="285">BARRIER / GATE</text>
<path d="M150 270 H570" class="arrow"/><text class="h" x="160" y="218">TRAIN APPROACH</text><text class="small" x="160" y="240">front-view observation region</text>
<path d="M1450 620 H1030" class="arrow"/><text class="h" x="1190" y="675">TRAIN DEPARTURE</text><text class="small" x="1190" y="696">back-view observation region</text>
<g transform="translate(190 270)"><circle cx="0" cy="0" r="28" fill="#2F75B5"/><path d="M-12 -8 L18 0 L-12 8 z" fill="#fff"/></g><text class="h" x="145" y="330">FRONT CAMERA</text><text class="small" x="145" y="350">physical viewpoint</text><path d="M218 270 Q400 290 635 350" fill="none" stroke="#2F75B5" stroke-width="3" stroke-dasharray="10 8" marker-end="url(#arrow)"/>
<g transform="translate(1410 620)"><circle cx="0" cy="0" r="28" fill="#178A87"/><path d="M12 -8 L-18 0 L12 8 z" fill="#fff"/></g><text class="h" x="1285" y="575">BACK CAMERA</text><text class="small" x="1285" y="595">physical viewpoint</text><path d="M1382 620 Q1200 600 965 540" fill="none" stroke="#178A87" stroke-width="3" stroke-dasharray="10 8" marker-end="url(#arrow)"/>
<rect class="boxBlue" x="165" y="610" width="330" height="100" rx="12"/><text class="h" x="185" y="642">Front view</text><text class="t" x="185" y="668">YOLO front/side/rear classes</text><text class="small" x="185" y="690">Approach evidence; source PTS</text>
<rect class="boxTeal" x="1085" y="205" width="330" height="100" rx="12"/><text class="h" x="1105" y="237">Back view</text><text class="t" x="1105" y="263">YOLO side/rear departure evidence</text><text class="small" x="1105" y="285">Does not certify clearance alone</text>
<rect class="boxAmber" x="1010" y="720" width="430" height="52" rx="10"/><text class="small" x="1030" y="752">No dedicated side camera · no physical occupancy sensor in 27 events</text>
<rect class="legend" x="115" y="805" width="1370" height="58" rx="10"/><text class="small" x="140" y="830">Conceptual observation regions are illustrative. Recorded evidence used two physical camera viewpoints; `side` is a detector class.</text><text class="small" x="140" y="850">Camera-time calibration exists only for a supported subset and is not equivalent to hardware genlock or measured safety-zone geometry.</text>
</svg>'''


def svg3_clean() -> str:
    """Routed 11-state diagram: guards and fail-safe edges never cross state boxes."""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="1080" viewBox="0 0 1800 1080"><defs><marker id="arrow" markerWidth="11" markerHeight="11" refX="10" refY="5" orient="auto"><path d="M0,0 L11,5 L0,10 z" fill="#356D9D"/></marker><marker id="teal" markerWidth="11" markerHeight="11" refX="10" refY="5" orient="auto"><path d="M0,0 L11,5 L0,10 z" fill="#178A87"/></marker><marker id="red" markerWidth="11" markerHeight="11" refX="10" refY="5" orient="auto"><path d="M0,0 L11,5 L0,10 z" fill="#C64B46"/></marker></defs>{CSS}<rect class="bg" width="1800" height="1080"/><text class="title" x="70" y="55">V3 causal gate-control state machine</text><text class="subtitle" x="70" y="83">Eleven implemented CrossingStates · conditional reopening · fail-closed handling</text>
{state_box(115,180,245,100,'IDLE','OPEN')}{state_box(445,180,245,100,'TRAIN_APPROACHING','OPEN')}{state_box(775,180,245,100,'WARNING','OPEN')}{state_box(1105,180,245,100,'GATE_CLOSING','CLOSING')}{state_box(1435,180,245,100,'TRAIN_PRESENT','CLOSED','stateClosed')}
{state_box(1435,430,245,100,'CROSSING_OCCUPIED','CLOSED','stateClosed')}{state_box(1105,700,245,100,'TRAIN_DEPARTING','CLOSED','stateClosed')}{state_box(775,700,245,100,'REAR_CONFIRMED','CLOSED','stateClosed')}{state_box(445,700,245,100,'CROSSING_CLEAR','CLOSED','stateClosed')}{state_box(115,700,245,100,'GATE_OPENING','OPENING','boxTeal')}{state_box(115,440,245,100,'FAULT_FAIL_SAFE','CLOSED','stateFault')}
<path class="arrow" d="M360 230 H445"/><text class="guard" x="370" y="215">L1 evidence</text><path class="arrow" d="M690 230 H775"/><text class="guard" x="700" y="215">2-frame confirm</text><path class="arrow" d="M1020 230 H1105"/><text class="guard" x="1030" y="215">warning dwell</text><path class="arrow" d="M1350 230 H1435"/><text class="guard" x="1360" y="215">close command</text>
<path class="arrow" d="M1557 280 V430"/><text class="guard" x="1575" y="360">side/back presence</text><path class="arrow" d="M1435 480 H1385 V750 H1350"/><text class="guard" x="1360" y="465">departure evidence</text><path class="arrow" d="M1105 750 H1020"/><text class="guard" x="1030" y="735">rear confirmed</text><path class="arrowTeal" d="M775 750 H690"/><text class="guard" x="700" y="735">occupancy CLEAR</text><path class="arrowTeal" d="M445 750 H360"/><text class="guard" x="370" y="735">dwell + healthy sources</text><path class="arrowTeal" d="M237 700 V280"/><text class="guard" x="250" y="490">opening complete</text>
<path class="arrowRed" d="M115 490 H55 V130 H775 V180"/><text class="guard" x="70" y="115">source fault / EOF / contradiction</text><path class="arrowRed" d="M1680 480 H1740 V930 H55 V490"/><text class="guard" x="1280" y="915">any active state → hold CLOSED</text><path class="arrowRed" d="M775 800 V860 H55 V490"/><text class="guard" x="570" y="850">new train interrupts clearance</text>
<rect class="legend" x="70" y="960" width="1660" height="90" rx="12"/><text class="small" x="95" y="987">Opening requires affirmative occupancy CLEAR, healthy required sources, no contradiction, and clearance dwell. UNKNOWN / MISSING / STALE occupancy holds closed.</text><text class="small" x="95" y="1011">Audio supports presence and clearance dwell; optional audio wake-up is configuration-dependent. Reopening is conditional and was not completed in the real 27-event recordings.</text><text class="small" x="95" y="1035">Dashed red routes are fail-safe/interrupt paths; solid blue/teal routes are nominal causal transitions.</text>
</svg>'''


def write(name: str, content: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/f"{name}.svg").write_text(content, encoding="utf-8")
    png = OUT/f"{name}.png"
    if not CHROME.exists():
        raise FileNotFoundError(f"Chromium not found: {CHROME}")
    subprocess.run([str(CHROME), "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", f"--screenshot={png}", "--window-size=1800,1100", f"file://{OUT/(name+'.svg')}"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def publication_svg(kind: str) -> str:
    """Manually laid out, large-type artboards; no auto-layout or experimental data."""
    import html

    elements = []
    def text(x, y, value, size=22, weight=400, fill="#17324D", anchor="start"):
        elements.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{html.escape(value)}</text>')
    def rect(x,y,w,h,fill="#FFFFFF",stroke="#366687",dash=False):
        elements.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="{fill}" stroke="{stroke}" stroke-width="2"'+(' stroke-dasharray="7 5"' if dash else '')+'/>')
    def path(d,color="#366687",dash=False,arrow=True):
        elements.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2.5"'+(' stroke-dasharray="7 5"' if dash else '')+(f' marker-end="url(#{"teal" if color=="#167A78" else "red" if color=="#B64D39" else "navy"})"' if arrow else '')+'/>')
    def block(x,y,w,h,title,lines=(),color="#366687",fill="#FFFFFF",size=22):
        rect(x,y,w,h,fill,color); text(x+16,y+34,title,size,700)
        for i,line in enumerate(lines): text(x+16,y+66+i*27,line,20)
    title = {"architecture":"Multimodal system architecture", "crossing":"Two-camera railway crossing concept", "fsm":"V3 causal gate-control state machine"}[kind]
    text(38,45,title,32,700)
    if kind=="architecture":
        text(38,78,"Two physical cameras · horn-specific acoustic evidence · software gate replay",21,fill="#536779")
        for x,w,label in [(28,235,"SENSING"),(283,270,"PERCEPTION"),(573,285,"TEMPORAL EVIDENCE"),(878,294,"FUSION / CONTROL")]:
            rect(x,112,w,535,"#F7F9FB","#D5DFE6"); text(x+15,147,label,20,700)
        block(43,182,205,160,"Physical cameras",["Front viewpoint","Back viewpoint","Video frames / PTS"],fill="#EDF4FA")
        block(298,182,240,160,"YOLOv8n",["Upright video frames","front · side · rear","Object classes only"],fill="#EDF4FA")
        block(588,182,255,160,"Visual confirmation",["2-frame confirmation","Presence persistence","Source health / PTS"],fill="#EDF4FA")
        block(43,410,205,152,"Audio recording",["Microphone / track","Train-horn input"],color="#167A78",fill="#F0F8F7")
        block(298,410,240,190,"Horn processing",["Natural log-Mel","CompactTrainHornCNN","Horn probability"],color="#167A78",fill="#F0F8F7",size=22)
        block(588,410,255,190,"Audio confirmation",["Detector threshold .37","F6 hysteresis .75, k=2","Supports presence","Never certifies CLEAR"],color="#167A78",fill="#F0F8F7")
        block(893,182,264,160,"Rule-based late fusion",["Visual + horn evidence","F6: exploratory rule","Frozen model weights"],fill="#EDF4FA",size=21)
        block(893,410,264,190,"V3 causal FSM",["Warning → gate closing","Passage / rear evidence","Clearance checks","Conditional opening"],color="#167A78",fill="#F0F8F7")
        path('M248 260 H298'); path('M538 260 H588'); path('M843 245 H893')
        path('M248 485 H298',"#167A78"); path('M538 485 H588',"#167A78")
        # Audio-to-fusion uses an empty intercolumn gutter, not another block.
        path('M843 490 H867 V290 H893',"#167A78")
        path('M1025 342 V410'); text(1040,385,"decisions",18)
        rect(28,685,1144,110,"#FFF9EE","#B98628")
        text(48,716,"OPENING GUARD — independent clearance evidence required",22,700)
        text(48,746,"Rear confirmed + occupancy CLEAR + healthy sources + quiet clearance dwell.",21)
        text(48,775,"27-event corpus: no physical occupancy sensor; complete reopening was not demonstrated.",20)
        text(38,837,"Conceptual V3 integration. Unknown clearance or critical faults → hold closed / FAULT_FAIL_SAFE.",20,fill="#536779")
        height=870
    elif kind=="crossing":
        text(38,78,"Illustrative viewpoints and viewing areas — not surveyed positions or measured detection zones",21,fill="#536779")
        # Track crossing horizontal; vehicle flow top-to-bottom. Train travels right.
        rect(480,125,240,535,"#E9EEF3","#BAC8D3")
        for x in (500,700): path(f'M{x} 138 V647',"#FFFFFF",True,False)
        text(600,163,"ROAD",22,700,anchor="middle")
        rect(50,300,1100,175,"#EEF2F5","#C6D1D9")
        for x in range(65,1150,28):
            elements.append(f'<path d="M{x} 312 V461" stroke="#CBD5DC" stroke-width="8"/>')
        for y in (340,435): path(f'M50 {y} H1150',"#617B8E",False,False)
        # Unmeasured viewing areas: deliberately dashed and lightly filled.
        elements.append('<path d="M485 255 L75 282 L75 495 Z" fill="#E0EEF9" fill-opacity=".55" stroke="#3C7097" stroke-dasharray="8 6" stroke-width="2"/>')
        elements.append('<path d="M715 520 L1130 285 L1130 495 Z" fill="#DDF1EE" fill-opacity=".55" stroke="#167A78" stroke-dasharray="8 6" stroke-width="2"/>')
        # Flat top-down train, in the track corridor, not a photograph.
        for i,x in enumerate((215,300,385)):
            rect(x,354,76,68,"#FFFFFF","#294F6C")
            rect(x+9,363,58,18,"#DCE7EF","#B6C8D6")
            if i: path(f'M{x-9} 389 H{x}',arrow=False)
        elements.append('<path d="M470 354 H524 L550 376 V402 L524 422 H470 Z" fill="#366687" stroke="#17324D" stroke-width="2"/>')
        rect(483,365,31,15,"#EDF4FA","#B6C8D6")
        path('M820 227 H1095'); text(820,208,"Rail travel direction",22,700)
        text(195,545,"Approaching / passing train",22,700)
        # Actual two roles, illustrative locations near crossing, opposite views.
        for x,y,color,side in [(455,245,"#366687","left"),(745,530,"#167A78","right")]:
            rect(x-25,y-15,42,30,color,color)
            if side=="left": elements.append(f'<path d="M{x-25} {y-10} L{x-42} {y-19} V{y+19} L{x-25} {y+10} Z" fill="{color}"/>')
            else: elements.append(f'<path d="M{x+17} {y-10} L{x+34} {y-19} V{y+19} L{x+17} {y+10} Z" fill="{color}"/>')
        text(235,175,"FRONT CAMERA",24,700); text(235,204,"Looks toward approach",21)
        path('M423 245 H180'); text(795,560,"BACK CAMERA",24,700); text(795,588,"Looks toward departure",21)
        path('M785 530 H1100',"#167A78")
        # Proposed barrier is explicitly not a field actuator.
        path('M475 280 H720',"#B98628",False,False); text(600,688,"Conceptual barrier location",21,700,anchor="middle")
        text(600,717,"Gate actuation evaluated in simulation only",20,anchor="middle")
        rect(28,754,1144,105,"#F7F9FB","#D5DFE6")
        text(48,784,"Two camera viewpoints only. front / side / rear are YOLO classes, not three cameras.",21)
        text(48,815,"Dashed areas show illustrative viewing directions; no exact distance, angle, or clearance boundary is asserted.",19)
        text(48,844,"Back-camera disappearance is not independent crossing-clear evidence. No physical occupancy sensor was recorded.",19)
        height=885
    else:
        text(38,78,"Principal V3 path; guards numbered below. Opening is conditional, not a demonstrated field outcome.",21,fill="#536779")
        coords=[(80,150),(350,150),(620,150),(890,150),(890,350),(620,350),(350,350),(80,350),(80,550),(350,550)]
        names=['IDLE','TRAIN_APPROACHING','WARNING','GATE_CLOSING','TRAIN_PRESENT','CROSSING_OCCUPIED','TRAIN_DEPARTING','REAR_CONFIRMED','CROSSING_CLEAR','GATE_OPENING']
        gates=['OPEN','OPEN','OPEN','CLOSING','CLOSED','CLOSED','CLOSED','CLOSED','CLOSED','OPENING']
        for (x,y),name,gate in zip(coords,names,gates):
            rect(x,y,230,105,"#F0F8F7" if name=='GATE_OPENING' else '#F4F7FA')
            text(x+15,y+39,name,19 if len(name)>15 else 21,700)
            text(x+15,y+76,f'Gate: {gate}',20)
        routes=['M310 203 H350','M580 203 H620','M850 203 H890','M1005 255 V350','M890 403 H850','M620 403 H580','M350 403 H310','M195 455 V550','M310 603 H350']
        for i,route in enumerate(routes):
            path(route)
        for x,y,label in [(330,186,'G1'),(600,186,'G2'),(870,186,'G3'),(1025,307,'G4'),(870,386,'G5'),(600,386,'G6'),(330,386,'G7'),(215,510,'G8'),(330,586,'G9')]: text(x,y,label,18,700,anchor='middle')
        # Return path routed in the clear left perimeter, not through FAULT.
        path('M465 655 V690 H38 V130 H195 V150',"#167A78")
        text(635,597,"Any active state: critical fault / EOF",20,fill="#B64D39")
        path('M805 610 V640',"#B64D39",True)
        rect(665,640,330,83,"#FFF4F0","#B64D39"); text(682,672,'FAULT_FAIL_SAFE',22,700); text(682,701,'Gate: CLOSED; guarded recovery',20)
        rect(28,755,1144,268,"#F7F9FB","#D5DFE6")
        text(48,787,"TRANSITION GUARDS / ACTIONS",22,700)
        legends=[('G1  First approach evidence','G6  Positive departure evidence'),('G2  Approach confirmation (2 frames)','G7  Rear confirmation'),('G3  Warning dwell → close command','G8  Occupancy CLEAR + healthy sources'),('G4  Closing stroke completed','G9  Quiet clearance dwell satisfied'),('G5  Side / back train-presence evidence','Opening complete → IDLE (teal return)')]
        for i,(a,b) in enumerate(legends): text(48,820+i*30,a,20); text(635,820+i*30,b,20)
        text(48,988,'Unknown occupancy → remain CLOSED. Audio holds clearance dwell; new train interrupts opening.',20)
        text(38,1064,'Summary, not exhaustive: self-loops and configuration-dependent interrupts are specified in the V3 engine source.',19,fill='#536779')
        height=1095
    defs='<defs>'+''.join(f'<marker id="{key}" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0L8 4L0 8Z" fill="{color}"/></marker>' for key,color in [('navy','#366687'),('teal','#167A78'),('red','#B64D39')])+'</defs>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{height}" viewBox="0 0 1200 {height}" font-family="Arial, sans-serif"><rect width="100%" height="100%" fill="white"/>{defs}'+''.join(elements)+'</svg>'


if __name__ == "__main__":
    write("fig01_v3_multimodal_architecture", publication_svg("architecture"))
    write("fig03_v3_two_camera_crossing_concept", publication_svg("crossing"))
    write("fig06_v3_causal_gate_state_machine", publication_svg("fsm"))
    print(f"Wrote editable SVG and PNG masters under {OUT}")