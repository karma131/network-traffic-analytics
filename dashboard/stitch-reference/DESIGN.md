---
name: Cyber Defense Telemetry System
colors:
  surface: '#f8f9ff'
  surface-dim: '#cbdbf5'
  surface-bright: '#f8f9ff'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#eff4ff'
  surface-container: '#e5eeff'
  surface-container-high: '#dce9ff'
  surface-container-highest: '#d3e4fe'
  on-surface: '#0b1c30'
  on-surface-variant: '#45464d'
  inverse-surface: '#213145'
  inverse-on-surface: '#eaf1ff'
  outline: '#76777d'
  outline-variant: '#c6c6cd'
  surface-tint: '#565e74'
  primary: '#000000'
  on-primary: '#ffffff'
  primary-container: '#131b2e'
  on-primary-container: '#7c839b'
  inverse-primary: '#bec6e0'
  secondary: '#0051d5'
  on-secondary: '#ffffff'
  secondary-container: '#316bf3'
  on-secondary-container: '#fefcff'
  tertiary: '#000000'
  on-tertiary: '#ffffff'
  tertiary-container: '#00201d'
  on-tertiary-container: '#0c9488'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#dae2fd'
  primary-fixed-dim: '#bec6e0'
  on-primary-fixed: '#131b2e'
  on-primary-fixed-variant: '#3f465c'
  secondary-fixed: '#dbe1ff'
  secondary-fixed-dim: '#b4c5ff'
  on-secondary-fixed: '#00174b'
  on-secondary-fixed-variant: '#003ea8'
  tertiary-fixed: '#89f5e7'
  tertiary-fixed-dim: '#6bd8cb'
  on-tertiary-fixed: '#00201d'
  on-tertiary-fixed-variant: '#005049'
  background: '#f8f9ff'
  on-background: '#0b1c30'
  surface-variant: '#d3e4fe'
typography:
  display-lg:
    fontFamily: Space Grotesk
    fontSize: 40px
    fontWeight: '700'
    lineHeight: 48px
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Space Grotesk
    fontSize: 32px
    fontWeight: '600'
    lineHeight: 40px
    letterSpacing: -0.01em
  headline-md:
    fontFamily: Space Grotesk
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
    letterSpacing: -0.01em
  headline-sm:
    fontFamily: Space Grotesk
    fontSize: 20px
    fontWeight: '600'
    lineHeight: 28px
  body-lg:
    fontFamily: Inter
    fontSize: 18px
    fontWeight: '400'
    lineHeight: 28px
  body-md:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  body-md-medium:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '500'
    lineHeight: 24px
  data-mono-lg:
    fontFamily: JetBrains Mono
    fontSize: 20px
    fontWeight: '600'
    lineHeight: 26px
    letterSpacing: -0.01em
  data-mono-md:
    fontFamily: JetBrains Mono
    fontSize: 15px
    fontWeight: '500'
    lineHeight: 22px
  label-caps:
    fontFamily: JetBrains Mono
    fontSize: 12px
    fontWeight: '600'
    lineHeight: 16px
    letterSpacing: 0.06em
  caption:
    fontFamily: Inter
    fontSize: 13px
    fontWeight: '400'
    lineHeight: 18px
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  gutter: 1.5rem
  gutter-dense: 1rem
  margin: 2rem
  margin-stage: 2.5rem
  space-xs: 0.25rem
  space-sm: 0.5rem
  space-md: 1rem
  space-lg: 1.5rem
  space-xl: 2rem
  space-2xl: 3rem
---

## Brand & Style

This design system establishes an executive-grade, mission-critical network security operations aesthetic engineered specifically for high-stakes intelligence presentation and projector display clarity. Moving decisively away from the cliché, illegible "hacker neon on black" tropes, it adopts a scientific, high-fidelity Swiss-inspired information architecture rooted in precision engineering and statistical rigor.

The visual atmosphere balances authoritative command with absolute optical clarity:
- **Tone & Demeanor**: Analytical, forensic, resolute, institutional.
- **Design Philosophy**: High-Contrast Architectural Modernism. Structural framing uses deep navy command headers anchoring into a clean, sunlit telemetry canvas that prevents eye fatigue while preserving legibility from across a conference room or command center floor.
- **Cognitive Clarity**: Dense telemetry arrays, network flow logs, and intrusion vectors from the CIC-IDS2017 schema are organized into rigid dimensional modules, prioritizing rapid anomaly detection, incident triage, and forensic cross-referencing.

## Colors

The palette is anchored in an authoritative deep-navy structural foundation with strict chromatic segmentation for forensic telemetry and intrusion severity states.

### Core Canvas & Structure
- **Command Header Shell**: `#0F172A` (Slate 900) grounding the global app bar, shifting to `#1E293B` (Slate 800) for tactical contextual sub-headers and active navigation states.
- **Telemetry Canvas**: `#F8FAFC` (Slate 50), providing an ultra-clean, neutral backdrop with zero chromatic vibration under direct projector illumination.
- **Card Surface & Inspection Panels**: `#FFFFFF` (Pure White) with subtle bounding borders in `#E2E8F0` (Slate 200) to separate data tiles cleanly from the canvas.

### Semantic Telemetry Palette
- **Total Network Traffic (Primary Metric)**: Royal Blue `#2563EB` (Blue 600) — communicates baseline volume, protocol flows, and volumetric aggregate bandwidth.
- **Benign Baseline**: Forest Teal `#0D9488` (Teal 600) — signals verified legitimate traffic, standard socket handshakes, and baseline heuristic profiles.
- **Suspicious Anomaly / Protocol Warning**: Vivid Flame `#EA580C` (Orange 600) — highlights statistical outliers, port scans, and threshold triggers requiring analyst verification.
- **Malicious Intrusion / Critical Breach**: Signal Crimson `#DC2626` (Red 600) — reserved exclusively for confirmed attack signatures (DDoS, Botnet, Infiltration, Brute Force, Web Attacks).

### Neutral Data Layers
- **Primary Typography**: Deep Navy `#0F172A` (Slate 900) for headers; `#1E293B` (Slate 800) for standard analytical body and table data.
- **Secondary Telemetry & Axis Labels**: `#64748B` (Slate 500) and `#475569` (Slate 600) to maintain crisp WCAG AAA contrast ratios on pure white tiles.

## Typography

The typographic hierarchy prioritizes rapid spatial scanning under auditorium and presentation lighting conditions.

1. **Space Grotesk (Display & Section Headings)**: Provides a sharp, authoritative, technical character with geometric precision. Scales gracefully without ink traps or optical muddiness on distant screens.
2. **Inter (Body, Descriptions, Primary UI Controls)**: Serves as the high-legibility workhorse. Body text enforces a strict minimum baseline of `16px` (`body-md`) with robust `24px` line heights to prevent visual crowding during analytical briefings.
3. **JetBrains Mono (Telemetry Streams, IP/Port Routing, Metrics, Metadata)**: Enforces tabular alignment across timestamps, byte counts, flow durations, and heuristic confidence scores. Tabular figures align strictly down column margins for instant delta comprehension.

## Layout & Spacing

The system is calibrated for a widescreen **1920x1080 (16:9)** presentation baseline, utilizing an enterprise-grade 12-column fixed/fluid hybrid grid model:

- **Global Shell**: A persistent `72px` primary command header at `#0F172A`, paired with an optional secondary `48px` filter utility bar at `#1E293B`.
- **Canvas Stage**: Framed with an outer margin of `2.5rem` (`40px`), ensuring content clears projector bezel margins and keystoning distortion.
- **Grid Architecture**: 12 symmetrical columns bounded by `1.5rem` (`24px`) gutters. High-density tabular sections leverage `gutter-dense` (`16px`) to maximize horizontal metric visibility without compromising readability.
- **Component Padding Scale**: Internal card paddings conform to a strict 8pt base grid: `space-md` (`16px`) for micro-widgets and metric stat-badges, `space-lg` (`24px`) for full analytical cards, and `space-xl` (`32px`) for top-tier comparative stage sections.

## Elevation & Depth

Visual hierarchy relies on crisp, architectural separation rather than heavy, blurred shadows that wash out on projector displays.

- **Level 0 (Canvas Base)**: `#F8FAFC` flat surface.
- **Level 1 (Telemetry Cards & Tables)**: Pure White (`#FFFFFF`) surface framed by a hairline structural border: `1px solid #E2E8F0`. Shadows are crisp and tight: `0 1px 3px 0 rgba(15, 23, 42, 0.05), 0 1px 2px -1px rgba(15, 23, 42, 0.05)`.
- **Level 2 (Hovered Cards & Interactive Controls)**: Surface remains pure white, border steps up to `#CBD5E1`, with a clean elevation lift: `0 4px 6px -1px rgba(15, 23, 42, 0.07), 0 2px 4px -2px rgba(15, 23, 42, 0.05)`.
- **Level 3 (Inspection Flyouts, Context Overlays, Popovers)**: `#FFFFFF` backdrop with `1px solid #94A3B8`, elevated by a clear floating drop shadow: `0 20px 25px -5px rgba(15, 23, 42, 0.1), 0 8px 10px -6px rgba(15, 23, 42, 0.06)`.
- **Level 4 (Global Modals & Alert Takeovers)**: Framed with high-contrast `2px solid #0F172A` borders and an assertive overlay backdrop: `rgba(15, 23, 42, 0.60)` backdrop blur `4px`.

## Shapes

The design system enforces a precise, geometric shape language (`roundedness: 1` — Soft / Crisp Architectural).

- **Standard Containers & Cards**: `0.25rem` (`4px`) or `0.375rem` (`6px`) corner radius. This delivers razor-sharp visual delineation, maximizing usable pixel area for dense data charts and tabular flow logs.
- **Form Inputs & Standard Buttons**: `0.25rem` (`4px`) roundedness to preserve structured technical cohesion.
- **Pill Filter Chips & Severity Status Badges**: Exceptionally pill-shaped (`9999px`) to create an immediate morphological distinction between informational labels/toggles and structural content cards.
- **Node-Link Visualizations**: Network topology circular nodes with `1.5px` high-contrast outer rings (`#0F172A`) for distinct source-destination mapping.

## Components

### Buttons & Interactive Triggers
- **Primary Action (Execute Query, Export Capture)**: Solid `#0F172A` background, pure white text (`Inter 16px Medium`), `4px` corner radius, `12px 20px` padding. Focus states feature a distinct `2px` ring in `#2563EB` with `2px` white offset.
- **Secondary Action (Filter Modifier, Time Range Selection)**: `#FFFFFF` background, `1px solid #CBD5E1`, `#1E293B` text. Hover shifts background to `#F1F5F9`.
- **Critical Action (Isolate Host, Block Flow)**: Solid `#DC2626` background, `#FFFFFF` text. Hover transitions to `#B91C1C`.

### Telemetry Filter Chips
- **Structure**: Pill-shaped (`rounded-full`), `6px 14px` padding, `13px` font size.
- **Default State**: Background `#FFFFFF`, border `1px solid #E2E8F0`, text `#475569`.
- **Active Telemetry State (Total Traffic)**: Background `#EFF6FF`, border `1.5px solid #2563EB`, text `#1D4ED8`, leading indicator dot `6px` solid `#2563EB`.
- **Active Attack State (e.g., "DDoS / PortScan")**: Background `#FEF2F2`, border `1.5px solid #DC2626`, text `#B91C1C`, leading indicator dot `6px` solid `#DC2626`.

### Cards & Telemetry Tiles
- **Construction**: Crisp `#FFFFFF` container, `1px solid #E2E8F0` border, `24px` internal padding.
- **Card Header**: Upper-left uppercase label in `label-caps` (`JetBrains Mono`, 12px, `#64748B`), bold numeric metric in `data-mono-lg` (`20px` to `28px`), and upper-right contextual time/delta pill badge.

### Data Tables & Split-Test Comparison Matrix
- **Layout**: Dense tabular layout designed for CIC-IDS2017 protocol parameters (Flow Duration, Total Fwd Packets, Bwd Packet Length Mean, Flow IAT Std).
- **Header Row**: `#F8FAFC` background, `1px solid #E2E8F0` top and bottom lines, `label-caps` text in `#475569`.
- **Rows**: Alternating rows remain white with clean `1px solid #F1F5F9` dividers. Text rendered in `data-mono-md` (`15px`).
- **Differential Cells**: In comparative model testing, positive baseline variances highlight in `#F0FDF4` (text `#15803D`), anomalous divergence highlights in `#FEF2F2` (text `#B91C1C`).

### Interactive Inspection Flyout Panels
- **Position & Dimensions**: Right-aligned overlay sheet, width `520px`, full stage height, anchored under the command header.
- **Backdrop**: Translucent `#0F172A` at 20% opacity.
- **Content**: Deep-dive packet dissector, hexadecimal payload preview in `JetBrains Mono 13px`, flow statistical breakdown, and heuristic rule trace.

### Tooltip Callouts & Topology Overlays
- **Tooltip**: High-contrast inverted dark container (`#0F172A`), `6px` padding horizontal, `8px` vertical, text `#F8FAFC` in `13px` Inter, with an acute directional arrow.
- **Node-Link Graph Overlay**: Radial link trees rendered on pure white canvas; edge connections colored semantically: Blue `#2563EB` for benign links, Crimson `#DC2626` with pulsing animated stroke for active malicious intrusion vectors.