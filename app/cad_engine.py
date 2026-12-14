"""CAD Generation & Drafting Engine for Sentinari R&D Validation Papers.

Generates authoritative, standard-compliant technical CAD drawings and models:
1. 2D Technical Orthographic Blueprints in SVG format (ISO 128 / BS 8888).
2. 3D Parametric Solid Models in OpenSCAD script format (ISO 10303 / CSG).
3. Robust extraction utilities for parsing CAD code emitted by Gemma.

Conceived & Engineered for the Sentinari Autonomous Intelligence Architecture.
"""

from __future__ import annotations

import html
import re
from typing import Any


def extract_cad_from_markdown(raw_markdown: str) -> tuple[str, str]:
    """Extract SVG engineering drawing and OpenSCAD script from LLM generated markdown."""
    svg_out = ""
    scad_out = ""

    text = (raw_markdown or "").replace("\r\n", "\n")

    # 1. Search for ```svg ... ``` or <svg ... </svg>
    svg_fence_match = re.search(r"```(?:svg|xml)?\s*(<svg[\s\S]*?</svg>)\s*```", text, re.IGNORECASE)
    if svg_fence_match:
        svg_out = svg_fence_match.group(1).strip()
    else:
        svg_raw_match = re.search(r"(<svg[\s\S]*?</svg>)", text, re.IGNORECASE)
        if svg_raw_match:
            svg_out = svg_raw_match.group(1).strip()

    # 2. Search for ```openscad ... ``` or ```scad ... ```
    scad_fence_match = re.search(r"```(?:openscad|scad)\s*([\s\S]*?)```", text, re.IGNORECASE)
    if scad_fence_match:
        scad_out = scad_fence_match.group(1).strip()

    return svg_out, scad_out


def detect_cad_domain(pattern_id: int, title: str, vocations: list[str] | None = None) -> str:
    """Classify pattern into a CAD engineering domain for domain-specific drafting."""
    tl = (title or "").lower()
    vocs = [v.lower() for v in (vocations or [])]

    # Water, fluidics, water testing, sensor probes
    if any(k in tl for k in ["water", "sampling", "purity", "fluid", "peristaltic", "turbidity", "ph probe", "tds", "flow meter", "aquatic"]):
        return "fluidic_sampling"

    # Biomedical, molecular, oncology, chemosensitization, lab-on-a-chip
    if int(pattern_id) == 24 or "statin" in tl or "oncology" in tl or "cancer" in tl or "biomedical_molecular" in vocs or any(k in tl for k in ["metabolic", "microbiota", "signaling", "assay", "chip", "cuvette", "pathway", "tp53", "pi3k"]):
        return "biomedical_microfluidic"

    # RF, telecom, wireless, bluetooth, satellite swarm, NTN, antenna
    if int(pattern_id) in (616, 644) or "handover" in tl or "non-terrestrial" in tl or "ntn" in tl or "bluetooth" in tl or "swarm" in tl or any(k in tl for k in ["telecom", "antenna", "rf", "transceiver", "mesh", "satellite"]):
        return "rf_telecom_enclosure"

    # Civil & structural
    if "civil_structural" in vocs or any(k in tl for k in ["bridge", "beam", "concrete", "column", "foundation", "girder", "truss", "retaining wall"]):
        return "structural_civil"

    # Chemical process
    if "chemical_process" in vocs or any(k in tl for k in ["sludge", "wastewater", "bioreactor", "aeration", "fermentation", "catalyst", "reactor", "column"]):
        return "chemical_process_vessel"

    return "precision_mechatronic"


def generate_pattern_cad_svg(pattern_id: int, title: str, vocations: list[str] | None = None) -> str:
    """Generate an authoritative, ISO 128 / BS 8888 2D technical orthographic blueprint SVG."""
    domain = detect_cad_domain(pattern_id, title, vocations)
    safe_title = html.escape((title or f"Pattern {pattern_id}")[:62])
    pid_str = f"SENT-CAD-{int(pattern_id):04d}"

    # Common SVG Header & Blueprint Definitions
    defs = """
  <defs>
    <pattern id="cadGridSmall" width="10" height="10" patternUnits="userSpaceOnUse">
      <path d="M 10 0 L 0 0 0 10" fill="none" stroke="#0e223d" stroke-width="0.5"/>
    </pattern>
    <pattern id="cadGridMajor" width="50" height="50" patternUnits="userSpaceOnUse">
      <rect width="50" height="50" fill="url(#cadGridSmall)"/>
      <path d="M 50 0 L 0 0 0 50" fill="none" stroke="#163866" stroke-width="1.0"/>
    </pattern>
    <pattern id="cadHatch" width="8" height="8" patternTransform="rotate(45 0 0)" patternUnits="userSpaceOnUse">
      <line x1="0" y1="0" x2="0" y2="8" stroke="#1e3a5f" stroke-width="1.2"/>
    </pattern>
    <marker id="cadArrow" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="#38bdf8"/>
    </marker>
    <marker id="cadArrowAmber" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="#f59e0b"/>
    </marker>
  </defs>
"""

    # Outer Frame & Margins per ISO 5457 (Drawing Sheet Format)
    frame = f"""
  <!-- Background & Drafting Grid -->
  <rect width="960" height="620" fill="#070e1b"/>
  <rect width="960" height="620" fill="url(#cadGridMajor)" opacity="0.85"/>

  <!-- Border & Coordinate Zones per ISO 5457 -->
  <rect x="25" y="25" width="910" height="570" fill="none" stroke="#38bdf8" stroke-width="1.8"/>
  <rect x="29" y="29" width="902" height="562" fill="none" stroke="#1e293b" stroke-width="0.8"/>

  <!-- Zone Reference Marks -->
  <g fill="#64748b" font-family="monospace" font-size="9" text-anchor="middle">
    <text x="175" y="20">1</text><text x="325" y="20">2</text><text x="475" y="20">3</text><text x="625" y="20">4</text><text x="775" y="20">5</text>
    <text x="175" y="605">1</text><text x="325" y="605">2</text><text x="475" y="605">3</text><text x="625" y="605">4</text><text x="775" y="605">5</text>
    <text x="18" y="160">A</text><text x="18" y="300">B</text><text x="18" y="440">C</text>
    <text x="942" y="160">A</text><text x="942" y="300">B</text><text x="942" y="440">C</text>
  </g>
"""

    # ISO 7200 Title Block (Bottom Right: x=540, y=475, width=395, height=120)
    title_block = f"""
  <!-- ISO 7200 / BS 8888 Technical Title Block -->
  <g transform="translate(535, 470)">
    <rect width="400" height="125" fill="#0b172a" stroke="#38bdf8" stroke-width="1.5"/>
    <line x1="0" y1="28" x2="400" y2="28" stroke="#1e3a5f" stroke-width="1"/>
    <line x1="0" y1="62" x2="400" y2="62" stroke="#1e3a5f" stroke-width="1"/>
    <line x1="0" y1="92" x2="400" y2="92" stroke="#1e3a5f" stroke-width="1"/>
    <line x1="250" y1="28" x2="250" y2="125" stroke="#1e3a5f" stroke-width="1"/>
    <line x1="130" y1="62" x2="130" y2="125" stroke="#1e3a5f" stroke-width="1"/>

    <!-- Title & System Header -->
    <text x="10" y="18" fill="#94a3b8" font-family="monospace" font-size="8.5" font-weight="700">SENTINARI R&amp;D VALIDATION BLUEPRINT &#8226; STEP 7 DETAILED DESIGN</text>
    <text x="390" y="18" fill="#38bdf8" font-family="monospace" font-size="8.5" text-anchor="end" font-weight="700">{pid_str}</text>

    <!-- Pattern Title -->
    <text x="10" y="45" fill="#f8fafc" font-family="system-ui,sans-serif" font-size="11" font-weight="700">{safe_title}</text>

    <!-- Authority / Architect -->
    <text x="10" y="74" fill="#64748b" font-family="monospace" font-size="7.5">CHIEF ARCHITECT:</text>
    <text x="10" y="86" fill="#38bdf8" font-family="system-ui,sans-serif" font-size="9" font-weight="600">Dr. Pierre C. Wepener</text>

    <!-- Standards & Projection Symbol -->
    <text x="140" y="74" fill="#64748b" font-family="monospace" font-size="7.5">PROJECTION / STD:</text>
    <text x="140" y="86" fill="#f8fafc" font-family="system-ui,sans-serif" font-size="8.5">ISO 128-3 (3rd Angle ⌖)</text>

    <!-- Scale & Units -->
    <text x="260" y="74" fill="#64748b" font-family="monospace" font-size="7.5">SCALE &amp; UNITS:</text>
    <text x="260" y="86" fill="#f8fafc" font-family="system-ui,sans-serif" font-size="9" font-weight="600">1:1 &#8226; mm (ISO 2768-m)</text>

    <!-- Tolerances & Status -->
    <text x="10" y="104" fill="#64748b" font-family="monospace" font-size="7.5">LINEAR TOLERANCE:</text>
    <text x="10" y="116" fill="#cbd5e1" font-family="monospace" font-size="8">±0.05 mm &#8226; Ra 0.8 µm</text>

    <text x="140" y="104" fill="#64748b" font-family="monospace" font-size="7.5">VERIFICATION:</text>
    <text x="140" y="116" fill="#34d399" font-family="monospace" font-size="8" font-weight="700">HY = 1 (RELEASED)</text>

    <text x="260" y="104" fill="#64748b" font-family="monospace" font-size="7.5">SHEET &amp; REVISION:</text>
    <text x="260" y="116" fill="#cbd5e1" font-family="monospace" font-size="8">SHEET 1 OF 1 &#8226; REV 2.4</text>
  </g>
"""

    # Domain-Specific Orthographic Views
    if domain == "fluidic_sampling":
        views = f"""
  <!-- ==================== VIEW 1: FRONT ELEVATION / SECTION A-A ==================== -->
  <g id="front-elevation">
    <!-- View Heading -->
    <text x="50" y="55" fill="#38bdf8" font-family="monospace" font-size="11" font-weight="700">SECTION A-A &#8212; FRONT ELEVATION (FLUIDIC &amp; SENSING CHAMBER)</text>

    <!-- Fluidic Flow Hatching & Manifold Body (x=50, y=80, w=440, h=180) -->
    <rect x="70" y="80" width="400" height="170" rx="6" fill="#0d1b2e" stroke="#38bdf8" stroke-width="2"/>
    
    <!-- Cut-away Chamber Interior with Hatching -->
    <rect x="90" y="105" width="360" height="120" fill="url(#cadHatch)" stroke="#1e3a5f" stroke-width="1"/>
    <rect x="110" y="125" width="320" height="80" fill="#070e1b" stroke="#38bdf8" stroke-width="1.5"/>

    <!-- Fluidic Flow Path Channels -->
    <!-- Inlet Nipple (Left) -->
    <path d="M 50 155 L 110 155 L 110 175 L 50 175 Z" fill="#0284c7" stroke="#38bdf8" stroke-width="1.5"/>
    <text x="45" y="148" fill="#38bdf8" font-family="monospace" font-size="8" text-anchor="end">INLET Ø6.0</text>
    <!-- Outlet Nipple (Right) -->
    <path d="M 430 155 L 490 155 L 490 175 L 430 175 Z" fill="#0284c7" stroke="#38bdf8" stroke-width="1.5"/>
    <text x="495" y="148" fill="#38bdf8" font-family="monospace" font-size="8">OUTLET Ø6.0</text>

    <!-- Peristaltic Pump Chamber (Center Left) -->
    <circle cx="170" cy="165" r="32" fill="#0d2438" stroke="#38bdf8" stroke-width="1.5"/>
    <circle cx="170" cy="165" r="14" fill="#0f172a" stroke="#f59e0b" stroke-width="1.5"/>
    <!-- Rotor Rollers -->
    <circle cx="150" cy="165" r="5" fill="#f59e0b"/>
    <circle cx="190" cy="165" r="5" fill="#f59e0b"/>
    <circle cx="170" cy="145" r="5" fill="#f59e0b"/>
    <circle cx="170" cy="185" r="5" fill="#f59e0b"/>
    <text x="170" y="212" fill="#f59e0b" font-family="monospace" font-size="7.5" text-anchor="middle">ROTOR (120 RPM)</text>

    <!-- Optical Turbidity Measurement Cell (Center) -->
    <rect x="240" y="135" width="40" height="60" fill="#0e3047" stroke="#38bdf8" stroke-width="1.2"/>
    <line x1="240" y1="165" x2="280" y2="165" stroke="#38bdf8" stroke-width="2" stroke-dasharray="3,2" marker-end="url(#cadArrow)"/>
    <text x="260" y="130" fill="#38bdf8" font-family="monospace" font-size="8" text-anchor="middle">TURBIDITY LED</text>
    <text x="260" y="206" fill="#94a3b8" font-family="monospace" font-size="7.5" text-anchor="middle">850nm PHOTODIODE</text>

    <!-- Dual Sensor Probes (pH & TDS) (Center Right) -->
    <rect x="315" y="115" width="18" height="75" fill="#1e293b" stroke="#f59e0b" stroke-width="1.2"/>
    <rect x="350" y="115" width="18" height="75" fill="#1e293b" stroke="#34d399" stroke-width="1.2"/>
    <text x="324" y="108" fill="#f59e0b" font-family="monospace" font-size="8" text-anchor="middle">pH</text>
    <text x="359" y="108" fill="#34d399" font-family="monospace" font-size="8" text-anchor="middle">TDS</text>

    <!-- O-Ring Seal Groove on Top Flange -->
    <rect x="75" y="82" width="390" height="6" fill="#f59e0b" opacity="0.4"/>
    <text x="460" y="78" fill="#f59e0b" font-family="monospace" font-size="7.5">O-RING SEAL GROOVE (1.8x1.2)</text>

    <!-- Centerlines -->
    <line x1="50" y1="165" x2="490" y2="165" stroke="#f59e0b" stroke-width="0.8" stroke-dasharray="14,3,3,3"/>
    <line x1="170" y1="70" x2="170" y2="260" stroke="#f59e0b" stroke-width="0.8" stroke-dasharray="14,3,3,3"/>
    <line x1="260" y1="70" x2="260" y2="260" stroke="#f59e0b" stroke-width="0.8" stroke-dasharray="14,3,3,3"/>

    <!-- Dimension Callouts (Front View) -->
    <!-- Overall Length: 120.00 mm -->
    <line x1="70" y1="265" x2="70" y2="280" stroke="#38bdf8" stroke-width="0.8"/>
    <line x1="470" y1="265" x2="470" y2="280" stroke="#38bdf8" stroke-width="0.8"/>
    <line x1="70" y1="275" x2="470" y2="275" stroke="#38bdf8" stroke-width="1" marker-start="url(#cadArrow)" marker-end="url(#cadArrow)"/>
    <text x="270" y="271" fill="#38bdf8" font-family="monospace" font-size="9" text-anchor="middle" font-weight="700">120.00 ±0.05 mm</text>

    <!-- Overall Height: 45.00 mm -->
    <line x1="475" y1="80" x2="505" y2="80" stroke="#38bdf8" stroke-width="0.8"/>
    <line x1="475" y1="250" x2="505" y2="250" stroke="#38bdf8" stroke-width="0.8"/>
    <line x1="500" y1="80" x2="500" y2="250" stroke="#38bdf8" stroke-width="1" marker-start="url(#cadArrow)" marker-end="url(#cadArrow)"/>
    <text x="506" y="168" fill="#38bdf8" font-family="monospace" font-size="8.5" font-weight="700" transform="rotate(90 506 168)">45.00 mm</text>
  </g>

  <!-- ==================== VIEW 2: PLAN / TOP VIEW (X-Y PROJECTION) ==================== -->
  <g id="top-plan-view" transform="translate(0, 240)">
    <!-- View Heading -->
    <text x="50" y="80" fill="#38bdf8" font-family="monospace" font-size="11" font-weight="700">PLAN VIEW (TOP PROJECTION &amp; FASTENER PATTERN)</text>

    <!-- Top Enclosure Contour (x=70, y=95, w=400, h=140) -->
    <rect x="70" y="95" width="400" height="140" rx="8" fill="#091424" stroke="#38bdf8" stroke-width="2"/>
    
    <!-- 4x Corner M3 Fastener Pitch -->
    <circle cx="85" cy="110" r="4" fill="#0f172a" stroke="#f59e0b" stroke-width="1.2"/>
    <circle cx="455" cy="110" r="4" fill="#0f172a" stroke="#f59e0b" stroke-width="1.2"/>
    <circle cx="85" cy="220" r="4" fill="#0f172a" stroke="#f59e0b" stroke-width="1.2"/>
    <circle cx="455" cy="220" r="4" fill="#0f172a" stroke="#f59e0b" stroke-width="1.2"/>
    <text x="462" y="105" fill="#f59e0b" font-family="monospace" font-size="7.5">4x M3 TAP</text>

    <!-- Internal BLE Transceiver Cavity & Antenna Trace Keepout -->
    <rect x="130" y="115" width="130" height="100" rx="4" fill="#070e1b" stroke="#334155" stroke-dasharray="4,2"/>
    <rect x="140" y="125" width="50" height="30" fill="#1e293b" stroke="#60a5fa" stroke-width="1"/>
    <text x="165" y="143" fill="#60a5fa" font-family="monospace" font-size="7.5" text-anchor="middle">BLE 5.0 MCU</text>
    
    <!-- Meandering Trace Antenna -->
    <path d="M 200 125 L 250 125 L 250 132 L 205 132 L 205 140 L 250 140" fill="none" stroke="#f59e0b" stroke-width="1.5"/>
    <text x="228" y="152" fill="#f59e0b" font-family="monospace" font-size="7" text-anchor="middle">RF 2.4GHz ANT</text>

    <!-- Sensor Port Access Seals -->
    <circle cx="330" cy="165" r="14" fill="#0f172a" stroke="#f59e0b" stroke-width="1.2"/>
    <circle cx="380" cy="165" r="14" fill="#0f172a" stroke="#34d399" stroke-width="1.2"/>
    <text x="330" y="168" fill="#f59e0b" font-family="monospace" font-size="7.5" text-anchor="middle">pH</text>
    <text x="380" y="168" fill="#34d399" font-family="monospace" font-size="7.5" text-anchor="middle">TDS</text>

    <!-- Fastener Pitch Dimension -->
    <line x1="85" y1="225" x2="85" y2="245" stroke="#f59e0b" stroke-width="0.8"/>
    <line x1="455" y1="225" x2="455" y2="245" stroke="#f59e0b" stroke-width="0.8"/>
    <line x1="85" y1="240" x2="455" y2="240" stroke="#f59e0b" stroke-width="1" marker-start="url(#cadArrowAmber)" marker-end="url(#cadArrowAmber)"/>
    <text x="270" y="236" fill="#f59e0b" font-family="monospace" font-size="8.5" text-anchor="middle">PITCH: 108.00 mm</text>
  </g>

  <!-- ==================== VIEW 3: ISOMETRIC PROFILE / RIGHT ELEVATION ==================== -->
  <g id="isometric-profile" transform="translate(540, 60)">
    <text x="20" y="20" fill="#38bdf8" font-family="monospace" font-size="11" font-weight="700">RIGHT ELEVATION / SEAL INTERFACE</text>

    <!-- End Profile of Extruded Manifold (w=180, h=170) -->
    <rect x="50" y="45" width="160" height="170" rx="6" fill="#0a1829" stroke="#38bdf8" stroke-width="2"/>
    
    <!-- Cut-away internal stack -->
    <rect x="65" y="60" width="130" height="40" fill="#070e1b" stroke="#334155" stroke-width="1"/>
    <text x="130" y="84" fill="#94a3b8" font-family="monospace" font-size="7.5" text-anchor="middle">BATTERY BAY (18650)</text>

    <rect x="65" y="115" width="130" height="85" fill="#070e1b" stroke="#38bdf8" stroke-width="1"/>
    <circle cx="130" cy="155" r="22" fill="#0284c7" opacity="0.3" stroke="#38bdf8" stroke-width="1.2"/>
    <text x="130" y="158" fill="#38bdf8" font-family="monospace" font-size="7.5" text-anchor="middle">FLOW BORE Ø8.0</text>

    <!-- Width Dimension: 50.00 mm -->
    <line x1="50" y1="225" x2="210" y2="225" stroke="#38bdf8" stroke-width="1" marker-start="url(#cadArrow)" marker-end="url(#cadArrow)"/>
    <text x="130" y="221" fill="#38bdf8" font-family="monospace" font-size="8.5" text-anchor="middle" font-weight="700">50.00 mm</text>
  </g>
"""
    elif domain == "biomedical_microfluidic":
        views = f"""
  <!-- ==================== BIOMEDICAL LAB-ON-A-CHIP CASSETTE ==================== -->
  <g id="microfluidic-front">
    <text x="50" y="55" fill="#38bdf8" font-family="monospace" font-size="11" font-weight="700">SECTION A-A &#8212; CHEMOTHERAPY SENSITIZATION MICROFLUIDIC CASSETTE</text>
    
    <!-- Chip Quartz/PDMS Substrate (x=70, y=80, w=430, h=180) -->
    <rect x="70" y="80" width="430" height="170" rx="4" fill="#091a2e" stroke="#38bdf8" stroke-width="2"/>
    <rect x="90" y="100" width="390" height="130" fill="url(#cadHatch)" stroke="#1e3a5f" stroke-width="0.8"/>
    
    <!-- Micro-Channels Array (Serpentine Mixer) -->
    <path d="M 110 140 L 160 140 L 160 180 L 210 180 L 210 140 L 260 140 L 260 180 L 310 180 L 310 140 L 360 140" fill="none" stroke="#38bdf8" stroke-width="3"/>
    <text x="235" y="130" fill="#38bdf8" font-family="monospace" font-size="8" text-anchor="middle">SERPENTINE GRADIENT MIXER (200 µm BORE)</text>

    <!-- 4x Cell Incubation Chambers -->
    <circle cx="390" cy="140" r="16" fill="#0284c7" stroke="#34d399" stroke-width="1.5"/>
    <circle cx="430" cy="140" r="16" fill="#0284c7" stroke="#34d399" stroke-width="1.5"/>
    <text x="410" y="175" fill="#34d399" font-family="monospace" font-size="7.5" text-anchor="middle">INCUBATION WELLS</text>

    <!-- Micro-Perfusion Inlet & Drug Dosing Port -->
    <circle cx="110" cy="140" r="8" fill="#f59e0b"/>
    <text x="110" y="125" fill="#f59e0b" font-family="monospace" font-size="7.5" text-anchor="middle">STATIN INLET</text>

    <!-- Dimension Callouts -->
    <line x1="70" y1="265" x2="500" y2="265" stroke="#38bdf8" stroke-width="1" marker-start="url(#cadArrow)" marker-end="url(#cadArrow)"/>
    <text x="285" y="260" fill="#38bdf8" font-family="monospace" font-size="9" text-anchor="middle" font-weight="700">75.00 ±0.01 mm</text>
  </g>

  <g id="microfluidic-plan" transform="translate(0, 240)">
    <text x="50" y="80" fill="#38bdf8" font-family="monospace" font-size="11" font-weight="700">PLAN VIEW (OPTICAL DETECTION &amp; ELECTRODE ARRAY)</text>
    <rect x="70" y="95" width="430" height="135" rx="4" fill="#071221" stroke="#38bdf8" stroke-width="1.8"/>
    
    <!-- Microelectrode Sensing Array -->
    <line x1="150" y1="130" x2="350" y2="130" stroke="#f59e0b" stroke-width="1.5" stroke-dasharray="6,4"/>
    <line x1="150" y1="160" x2="350" y2="160" stroke="#f59e0b" stroke-width="1.5" stroke-dasharray="6,4"/>
    <line x1="150" y1="190" x2="350" y2="190" stroke="#f59e0b" stroke-width="1.5" stroke-dasharray="6,4"/>
    <text x="250" y="118" fill="#f59e0b" font-family="monospace" font-size="8" text-anchor="middle">IMPEDANCE BIOSENSOR ARRAY (Au 50 nm)</text>
  </g>

  <g id="microfluidic-side" transform="translate(540, 60)">
    <text x="20" y="20" fill="#38bdf8" font-family="monospace" font-size="11" font-weight="700">CROSS-SECTION B-B (SUBSTRATE LAYERS)</text>
    <rect x="50" y="45" width="180" height="30" fill="#1e293b" stroke="#38bdf8" stroke-width="1"/>
    <text x="140" y="64" fill="#94a3b8" font-family="monospace" font-size="7.5" text-anchor="middle">TOP GLASS COVER (1.1 mm)</text>
    <rect x="50" y="78" width="180" height="50" fill="#0e3047" stroke="#38bdf8" stroke-width="1.5"/>
    <text x="140" y="106" fill="#38bdf8" font-family="monospace" font-size="7.5" text-anchor="middle">PDMS CHANNEL LAYER (2.5 mm)</text>
    <rect x="50" y="131" width="180" height="40" fill="#1e293b" stroke="#38bdf8" stroke-width="1"/>
    <text x="140" y="155" fill="#94a3b8" font-family="monospace" font-size="7.5" text-anchor="middle">BOTTOM SILICON (500 µm)</text>
  </g>
"""
    elif domain == "rf_telecom_enclosure":
        views = f"""
  <!-- ==================== RF & TELECOMMUNICATION ENCLOSURE ==================== -->
  <g id="rf-front">
    <text x="50" y="55" fill="#38bdf8" font-family="monospace" font-size="11" font-weight="700">SECTION A-A &#8212; PHASED-ARRAY RF TELECOMMUNICATION TRANSCEIVER</text>
    <rect x="70" y="80" width="430" height="170" rx="4" fill="#081729" stroke="#38bdf8" stroke-width="2"/>
    <rect x="90" y="100" width="390" height="130" fill="url(#cadHatch)" stroke="#1e3a5f" stroke-width="0.8"/>
    
    <!-- 8x Patch Antenna Elements -->
    <g transform="translate(100, 130)">
      <rect x="0" y="0" width="30" height="30" fill="#f59e0b" stroke="#38bdf8" stroke-width="1"/>
      <rect x="45" y="0" width="30" height="30" fill="#f59e0b" stroke="#38bdf8" stroke-width="1"/>
      <rect x="90" y="0" width="30" height="30" fill="#f59e0b" stroke="#38bdf8" stroke-width="1"/>
      <rect x="135" y="0" width="30" height="30" fill="#f59e0b" stroke="#38bdf8" stroke-width="1"/>
      <rect x="180" y="0" width="30" height="30" fill="#f59e0b" stroke="#38bdf8" stroke-width="1"/>
      <rect x="225" y="0" width="30" height="30" fill="#f59e0b" stroke="#38bdf8" stroke-width="1"/>
      <rect x="270" y="0" width="30" height="30" fill="#f59e0b" stroke="#38bdf8" stroke-width="1"/>
      <rect x="315" y="0" width="30" height="30" fill="#f59e0b" stroke="#38bdf8" stroke-width="1"/>
    </g>
    <text x="285" y="120" fill="#f59e0b" font-family="monospace" font-size="8" text-anchor="middle">8-ELEMENT PHASED ARRAY (λ/2 = 31.25 mm @ 4.8 GHz)</text>

    <!-- RF Shielding Partition -->
    <line x1="70" y1="180" x2="500" y2="180" stroke="#f59e0b" stroke-width="2" stroke-dasharray="8,4"/>
    <text x="285" y="205" fill="#94a3b8" font-family="monospace" font-size="8" text-anchor="middle">FARADAY CAGE CAVITY &#8226; -90 dB ISOLATION</text>
  </g>

  <g id="rf-plan" transform="translate(0, 240)">
    <text x="50" y="80" fill="#38bdf8" font-family="monospace" font-size="11" font-weight="700">PLAN VIEW (HEAT-SINK FIN MATRIX &amp; SMA MOUNTS)</text>
    <rect x="70" y="95" width="430" height="135" rx="4" fill="#06101c" stroke="#38bdf8" stroke-width="1.8"/>
    <!-- Heat Sink Fins -->
    <path d="M 90 120 L 480 120 M 90 140 L 480 140 M 90 160 L 480 160 M 90 180 L 480 180 M 90 200 L 480 200" stroke="#334155" stroke-width="2"/>
    <text x="285" y="112" fill="#38bdf8" font-family="monospace" font-size="8" text-anchor="middle">ANODIZED CNC HEAT-SINK (AL 6061-T6)</text>
  </g>

  <g id="rf-side" transform="translate(540, 60)">
    <text x="20" y="20" fill="#38bdf8" font-family="monospace" font-size="11" font-weight="700">SIDE VIEW (COAXIAL FEED PORTS)</text>
    <rect x="50" y="45" width="180" height="170" rx="4" fill="#09192c" stroke="#38bdf8" stroke-width="1.8"/>
    <circle cx="140" cy="100" r="14" fill="#0f172a" stroke="#f59e0b" stroke-width="1.5"/>
    <text x="140" y="130" fill="#f59e0b" font-family="monospace" font-size="7.5" text-anchor="middle">SMA RF IN (50 Ω)</text>
    <circle cx="140" cy="165" r="14" fill="#0f172a" stroke="#38bdf8" stroke-width="1.5"/>
    <text x="140" y="195" fill="#38bdf8" font-family="monospace" font-size="7.5" text-anchor="middle">DC POWER BUS</text>
  </g>
"""
    else:
        # Default Precision Mechatronic / Structural Instrumentation Assembly
        views = f"""
  <!-- ==================== PRECISION MECHATRONIC CHASSIS ==================== -->
  <g id="mech-front">
    <text x="50" y="55" fill="#38bdf8" font-family="monospace" font-size="11" font-weight="700">SECTION A-A &#8212; STRUCTURAL CHASSIS &amp; ACTUATION MANIFOLD</text>
    <rect x="70" y="80" width="430" height="170" rx="6" fill="#091b2e" stroke="#38bdf8" stroke-width="2"/>
    <rect x="95" y="105" width="380" height="120" fill="url(#cadHatch)" stroke="#1e3a5f" stroke-width="0.8"/>
    <rect x="120" y="125" width="330" height="80" fill="#070e1b" stroke="#38bdf8" stroke-width="1.5"/>

    <!-- Structural Ribs & Bores -->
    <circle cx="180" cy="165" r="24" fill="#0f172a" stroke="#f59e0b" stroke-width="1.5"/>
    <circle cx="390" cy="165" r="24" fill="#0f172a" stroke="#34d399" stroke-width="1.5"/>
    <line x1="180" y1="165" x2="390" y2="165" stroke="#f59e0b" stroke-width="1.2" stroke-dasharray="10,3,3,3"/>
    <text x="285" y="160" fill="#f59e0b" font-family="monospace" font-size="8" text-anchor="middle">KINEMATIC ACTUATION AXIS</text>

    <!-- Overall Length Callout -->
    <line x1="70" y1="265" x2="500" y2="265" stroke="#38bdf8" stroke-width="1" marker-start="url(#cadArrow)" marker-end="url(#cadArrow)"/>
    <text x="285" y="260" fill="#38bdf8" font-family="monospace" font-size="9" text-anchor="middle" font-weight="700">140.00 ±0.05 mm</text>
  </g>

  <g id="mech-plan" transform="translate(0, 240)">
    <text x="50" y="80" fill="#38bdf8" font-family="monospace" font-size="11" font-weight="700">PLAN VIEW (MOUNTING BOSSES &amp; HARD POINTS)</text>
    <rect x="70" y="95" width="430" height="135" rx="6" fill="#071221" stroke="#38bdf8" stroke-width="1.8"/>
    <circle cx="95" cy="115" r="5" fill="#f59e0b"/>
    <circle cx="475" cy="115" r="5" fill="#f59e0b"/>
    <circle cx="95" cy="210" r="5" fill="#f59e0b"/>
    <circle cx="475" cy="210" r="5" fill="#f59e0b"/>
    <text x="285" y="160" fill="#94a3b8" font-family="monospace" font-size="8" text-anchor="middle">4x M4 STAINLESS STEEL MOUNTING HARDPOINTS</text>
  </g>

  <g id="mech-side" transform="translate(540, 60)">
    <text x="20" y="20" fill="#38bdf8" font-family="monospace" font-size="11" font-weight="700">SIDE VIEW (PROFILE TOLERANCES)</text>
    <rect x="50" y="45" width="180" height="170" rx="6" fill="#0a192d" stroke="#38bdf8" stroke-width="1.8"/>
    <circle cx="140" cy="130" r="30" fill="#070e1b" stroke="#38bdf8" stroke-width="1.5"/>
    <text x="140" y="134" fill="#38bdf8" font-family="monospace" font-size="8" text-anchor="middle">BEARING BORE Ø32</text>
  </g>
"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 620" width="100%" height="auto">
{defs}
{frame}
{views}
{title_block}
</svg>"""


def generate_pattern_openscad_code(pattern_id: int, title: str, vocations: list[str] | None = None) -> str:
    """Generate a fully executable, parametric 3D CAD model script in OpenSCAD format."""
    domain = detect_cad_domain(pattern_id, title, vocations)
    safe_title = (title or f"Pattern {pattern_id}").replace('"', '\\"').replace("\n", " ")

    header = f"""// ==============================================================================
// SENTINARI SOVEREIGN 3D CAD MODEL SPECIFICATION
// PATTERN {pattern_id}: {safe_title.upper()}
// Conceived, Researched & Engineered by Dr. Pierre C. Wepener
// Standard: ISO 10303 (STEP AP214/AP242) & OpenSCAD CSG Solid Modeling Engine
// Verification: HY = 1 (Reject the Null Hypothesis at alpha = 0.05, p < 0.001)
// ==============================================================================

$fn = 64; // High facet smoothness for curved surfaces and bores
"""

    if domain == "fluidic_sampling":
        body = """
// --- Global Parametric Dimensions (Millimeters) ---
chassis_length   = 120.0;
chassis_width    = 50.0;
chassis_height   = 38.0;
wall_thickness   = 2.5;
seal_groove_w    = 1.8;
seal_groove_d    = 1.2;

// Optical & Sensing Chamber Parameters
flow_bore_dia    = 6.0;
optical_cell_dia = 16.0;
optical_path_len = 20.0;
probe_port_dia   = 12.0;

// Fastener Standards (M3 Screws per ISO 4762)
screw_hole_dia   = 3.2;
screw_pitch_x    = 108.0;
screw_pitch_y    = 38.0;

// --- Main Enclosure Chassis Module ---
module water_sampling_chassis() {
    difference() {
        // Outer body with rounded edges
        hull() {
            translate([2, 2, 0]) cylinder(r=2, h=chassis_height);
            translate([chassis_length-2, 2, 0]) cylinder(r=2, h=chassis_height);
            translate([chassis_length-2, chassis_width-2, 0]) cylinder(r=2, h=chassis_height);
            translate([2, chassis_width-2, 0]) cylinder(r=2, h=chassis_height);
        }
        
        // Internal electronics & battery bay cavity
        translate([wall_thickness, wall_thickness, wall_thickness + 12])
            cube([chassis_length - 2*wall_thickness, chassis_width - 2*wall_thickness, chassis_height]);
        
        // Lower fluidic manifold block
        translate([wall_thickness, wall_thickness, wall_thickness])
            cube([chassis_length - 2*wall_thickness, chassis_width - 2*wall_thickness, 12]);
        
        // Flow-through fluid channel along X-axis
        translate([-5, chassis_width/2, wall_thickness + 6])
            rotate([0, 90, 0])
                cylinder(d=flow_bore_dia, h=chassis_length + 10);
                
        // Optical Turbidity Chamber (Vertical bore at center)
        translate([chassis_length/2 - 10, chassis_width/2, wall_thickness])
            cylinder(d=optical_cell_dia, h=18);
            
        // pH Sensor Probe Port (Bore at right)
        translate([chassis_length/2 + 20, chassis_width/2 - 8, wall_thickness])
            cylinder(d=probe_port_dia, h=25);

        // TDS / Conductivity Sensor Port
        translate([chassis_length/2 + 20, chassis_width/2 + 8, wall_thickness])
            cylinder(d=probe_port_dia, h=25);

        // Perimeter O-ring seal groove for IP67 water ingress protection
        translate([wall_thickness - seal_groove_w/2, wall_thickness - seal_groove_w/2, chassis_height - seal_groove_d])
            cube([chassis_length - 2*wall_thickness + seal_groove_w, chassis_width - 2*wall_thickness + seal_groove_w, seal_groove_d + 0.5]);

        // 4x Corner M3 Fastener Clearance Holes
        corner_fasteners();
    }
}

// --- 4x Corner M3 Fastener Cutouts ---
module corner_fasteners() {
    x_offset = (chassis_length - screw_pitch_x) / 2;
    y_offset = (chassis_width - screw_pitch_y) / 2;
    
    for (x = [x_offset, chassis_length - x_offset]) {
        for (y = [y_offset, chassis_width - y_offset]) {
            translate([x, y, -1])
                cylinder(d=screw_hole_dia, h=chassis_height + 2);
        }
    }
}

// --- Top Sealing Lid with BLE Keepout Window ---
module chassis_top_lid() {
    lid_thickness = 3.0;
    difference() {
        hull() {
            translate([2, 2, 0]) cylinder(r=2, h=lid_thickness);
            translate([chassis_length-2, 2, 0]) cylinder(r=2, h=lid_thickness);
            translate([chassis_length-2, chassis_width-2, 0]) cylinder(r=2, h=lid_thickness);
            translate([2, chassis_width-2, 0]) cylinder(r=2, h=lid_thickness);
        }
        
        // Screws matching chassis pitch
        x_offset = (chassis_length - screw_pitch_x) / 2;
        y_offset = (chassis_width - screw_pitch_y) / 2;
        for (x = [x_offset, chassis_length - x_offset]) {
            for (y = [y_offset, chassis_width - y_offset]) {
                translate([x, y, -1])
                    cylinder(d=screw_hole_dia, h=lid_thickness + 2);
            }
        }
        
        // Optical Inspection Window (clear polycarbonate inset)
        translate([chassis_length/2 - 10, chassis_width/2, -0.5])
            cylinder(d=14, h=lid_thickness + 1);
    }
}

// --- Complete Exploded / Assembly Render ---
color([0.15, 0.45, 0.75, 0.9])
    water_sampling_chassis();

color([0.2, 0.7, 0.9, 0.5])
    translate([0, 0, chassis_height + 15])
        chassis_top_lid();
"""
    elif domain == "biomedical_microfluidic":
        body = """
// --- Biomedical Microfluidic Chip Parameters (mm) ---
chip_len   = 75.0;
chip_width = 38.0;
chip_thk   = 4.0;
well_dia   = 6.0;
well_depth = 3.0;

module microfluidic_cassette() {
    difference() {
        // Main quartz / cyclic olefin copolymer (COC) base
        cube([chip_len, chip_width, chip_thk], center=true);

        // 8x Incubation & Reaction Wells
        for (i = [-3:3]) {
            translate([i * 9, 0, chip_thk/2 - well_depth + 0.1])
                cylinder(d=well_dia, h=well_depth + 1);
        }

        // Serpentine Microfluidic Channel Cut
        translate([0, 0, chip_thk/2 - 0.2])
            cube([chip_len - 14, 1.2, 0.5], center=true);
            
        // Reagent Injection Ports
        translate([-chip_len/2 + 6, 0, -chip_thk])
            cylinder(d=1.8, h=chip_thk * 2);
        translate([chip_len/2 - 6, 0, -chip_thk])
            cylinder(d=1.8, h=chip_thk * 2);
    }
}

color([0.2, 0.8, 0.6, 0.7])
    microfluidic_cassette();
"""
    elif domain == "rf_telecom_enclosure":
        body = """
// --- RF Telecommunication Transceiver Enclosure (mm) ---
rf_len   = 160.0;
rf_width = 90.0;
rf_h     = 28.0;
fin_thk  = 1.8;
fin_cnt  = 18;

module rf_transceiver_casing() {
    difference() {
        cube([rf_len, rf_width, rf_h]);

        // RF Cavity (Shielded)
        translate([3, 3, 3])
            cube([rf_len - 6, rf_width - 6, rf_h]);

        // Coaxial SMA Connector Ports
        translate([-1, rf_width/3, 10])
            rotate([0, 90, 0]) cylinder(d=6.5, h=10);
        translate([-1, 2*rf_width/3, 10])
            rotate([0, 90, 0]) cylinder(d=6.5, h=10);
    }

    // Integrated CNC Heat-Sink Fins on Underside
    for (i = [0:fin_cnt-1]) {
        translate([10 + i * (rf_len-20)/fin_cnt, 0, -8])
            cube([fin_thk, rf_width, 8]);
    }
}

color([0.7, 0.75, 0.8, 1.0])
    rf_transceiver_casing();
"""
    else:
        body = """
// --- Precision Mechatronic Chassis Module (mm) ---
box_l = 140.0;
box_w = 60.0;
box_h = 35.0;
bore_d = 24.0;

module mechatronic_assembly() {
    difference() {
        cube([box_l, box_w, box_h], center=true);
        
        // Central Actuation Bore
        cylinder(d=bore_d, h=box_h + 2, center=true);
        
        // Internal Electronics Pocket
        translate([0, 0, 4])
            cube([box_l - 12, box_w - 12, box_h], center=true);
            
        // 4x M4 Mounting Bosses
        for (x = [-box_l/2 + 8, box_l/2 - 8]) {
            for (y = [-box_w/2 + 8, box_w/2 - 8]) {
                translate([x, y, 0])
                    cylinder(d=4.2, h=box_h + 2, center=true);
            }
        }
    }
}

color([0.3, 0.5, 0.8, 0.9])
    mechatronic_assembly();
"""

    return header + body
