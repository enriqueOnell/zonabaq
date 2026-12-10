---
name: "ZonaBQuilla — Material 3 Civic GIS"
description: "Calm, high-legibility Material Design 3 light-mode system for preventive territorial risk management in Barranquilla, Colombia."
---

## Overview

ZonaBQuilla is a civic-tech and GIS disaster risk management platform for Barranquilla, Colombia. The design system pairs **Google Material Design 3 (M3)** structure with an airy, calm light-mode palette so municipal officials and citizens can inspect flood and landslide risk without visual fatigue.

The interface prioritizes **progressive disclosure**, **generous whitespace** (minimum 24px outer padding, 16px–20px card gaps, 56px table rows), and **tonal surface contrast** (`surface` vs `surface-container-low` vs `surface-container-lowest`) over heavy borders or dense text walls.

## Colors

The system uses a clean M3 Light Mode surface hierarchy anchored by **Deep Civic Blue** (`#1D4ED8`) for primary actions and active navigation states, with **Soft Blue** (`#DBEAFE`) for active containers and segmented pills.

Semantic risk colors (`Crítico`, `Alto`, `Medio`, `Bajo`) are reserved strictly for status pills, progress indicators, and map markers—never for decorative backgrounds or large surface fills.

```yaml
colors:
  primary: "#1D4ED8"
  on-primary: "#FFFFFF"
  primary-container: "#DBEAFE"
  on-primary-container: "#1E3A8A"
  secondary: "#35437B"
  on-secondary: "#FFFFFF"
  secondary-container: "#E0E7FF"
  on-secondary-container: "#1E293B"
  surface: "#F8FAFC"
  surface-container-lowest: "#FFFFFF"
  surface-container-low: "#F1F5F9"
  surface-container: "#E2E8F0"
  surface-container-high: "#CBD5E1"
  on-surface: "#0F172A"
  on-surface-variant: "#475569"
  outline: "#64748B"
  outline-variant: "#CBD5E1"
  risk-critical: "#DC2626"
  on-risk-critical: "#FFFFFF"
  risk-critical-container: "#FEF2F2"
  on-risk-critical-container: "#991B1B"
  risk-high: "#EA580C"
  on-risk-high: "#212121"
  risk-high-container: "#FFF7ED"
  on-risk-high-container: "#9A3412"
  risk-medium: "#CA8A04"
  on-risk-medium: "#2F2F2F"
  risk-medium-container: "#FEFCE8"
  on-risk-medium-container: "#854D0E"
  risk-low: "#16A34A"
  on-risk-low: "#272727"
  risk-low-container: "#F0FDF4"
  on-risk-low-container: "#166534"
```

## Typography

**Plus Jakarta Sans** provides crisp, modern geometric headings and KPI numerals, paired with **Roboto** for highly legible Spanish UI labels, table cells, and body copy. All numeric figures, percentages, and tabular metrics use `tabular-nums` (`font-feature: "tnum" 1`).

```yaml
typography:
  display-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 36px
    fontWeight: 700
    lineHeight: 44px
    letterSpacing: -0.5px
    fontFeature: '"tnum" 1'
  display-lg-mobile:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 36px
    letterSpacing: -0.25px
    fontFeature: '"tnum" 1'
  headline-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 36px
    letterSpacing: -0.25px
    fontFeature: '"tnum" 1'
  headline-md:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 24px
    fontWeight: 600
    lineHeight: 32px
    letterSpacing: 0px
    fontFeature: '"tnum" 1'
  title-large:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 22px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: 0px
  title-medium:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: 0.1px
  title-small:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0.1px
  body-lg:
    fontFamily: "Roboto"
    fontSize: 16px
    fontWeight: 400
    lineHeight: 24px
    letterSpacing: 0.15px
  body-md:
    fontFamily: "Roboto"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 20px
    letterSpacing: 0.2px
  body-sm:
    fontFamily: "Roboto"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 16px
    letterSpacing: 0.25px
  label-lg:
    fontFamily: "Roboto"
    fontSize: 14px
    fontWeight: 500
    lineHeight: 20px
    letterSpacing: 0.1px
  label-md:
    fontFamily: "Roboto"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.4px
  label-sm:
    fontFamily: "Roboto"
    fontSize: 11px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.4px
```

## Layout & Spacing

Desktop views use a fluid workspace for the GIS map canvas (occupying at least 65% of the viewport) and a centered `1200px` max-width single-column container for the Prevention Plan and Early Warning views. Outer padding is at least `24px`, card grids maintain `16px` to `20px` gaps, and data table rows use `56px` height for effortless scanning.

```yaml
spacing:
  xs: 4px
  sm: 8px
  md: 16px
  lg: 20px
  xl: 24px
  2xl: 32px
```

## Elevation & Depth

Hierarchy relies primarily on **M3 Tonal Surface Contrast** (`surface` `#F8FAFC` base, `surface-container-low` `#F1F5F9` sidebars and secondary wells, `surface-container-lowest` `#FFFFFF` elevated cards). Only floating map controls, legends, and the right-hand M3 Side Sheet (`elevation 3`) use soft ambient shadows (`0 8px 24px -4px rgba(15, 23, 42, 0.08)`).

## Shapes

Corner radii follow M3 shape tokens strictly: `28px` (`xl`) for M3 Side Sheets and Dialogs, `16px` (`lg`) for M3 Cards and containers, `12px` (`md`) for outlined inputs and selects, and `9999px` (`full`) for Segmented Buttons, Filter Chips, Status Pills, and FABs.

```yaml
rounded:
  xs: 4px
  sm: 8px
  md: 12px
  lg: 16px
  xl: 28px
  full: 9999px
```

## Motion & Micro-interaction

Transitions are calm, responsive, and understated. Interactive state changes (tabs, chips, segmented buttons) complete in `150ms` using `cubic-bezier(0.2, 0, 0, 1)`, while the right M3 Side Sheet slides and fades in over `250ms`.

```yaml
motion:
  state-change:
    duration: 150ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  sheet-enter:
    duration: 250ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
```

## Voice & Content Strategy

All copy is written in clear, plain **Colombian Spanish** suitable for municipal risk engineers and citizens.
- **No legal clutter:** Never show privacy disclaimers, legal notices, or compliance banners.
- **Progressive disclosure:** Keep KPI cards to 1 bold figure and 1 short label; reveal property-level details only inside the M3 Side Sheet on click.
- **Concise labels:** Use sentence case for descriptions and concise action verbs (`Simular Envío de Alertas (ZI-04)`, `Centrar`).

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Chip** → `@components/chip.html` — `chip-action`, `chip-input`, `chip-with-icon`
- **Table** → `@components/table.html` — `table-standard`, `table-interactive`, `table-selectable`
- **Tabs** → `@components/tabs.html` — `tabs-horizontal`, `tabs-with-icon`
