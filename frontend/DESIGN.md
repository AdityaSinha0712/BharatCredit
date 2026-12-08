---
name: "BharatCredit Institutional Ledger"
description: "High-trust Swiss financial ledger design system for Indian MSME underwriting, Reserve Bank compliance, and Kannada bilingual workflows."
---

## Overview

BharatCredit embodies the precision of a Swiss financial ledger paired with Reserve Bank of India regulatory clarity and institutional Indian fintech discipline. Built for both rural Karnataka facilitators on tablets and senior PSU bank credit officers evaluating statutory compliance, the interface prioritizes calm authority, tactile paper-and-ink legibility, and zero visual noise.

## Colors

The palette rests on warm archival paper (`#F7F6F2`) and crisp ledger white (`#FFFFFF`) bounded by `#DDD9CE` hairline borders. Deep Reserve Forest Green (`#0B5D4B`) signals sovereign trust, verified compliance, and primary actions. Archival Ochre (`#9A4D06` on `#FEF7E6`) marks statutory warnings, policy-date shifts, and Udyam/DIC hand-offs. Editorial Crimson (`#B42318` on `#FEF3F2`) is strictly reserved for consent revocation, disqualifications, and risk alerts.

```yaml
colors:
  background: "#F7F6F2"
  on-background: "#111D29"
  surface: "#FFFFFF"
  on-surface: "#111D29"
  surface-subtle: "#F2F0EA"
  on-surface-subtle: "#52606D"
  muted: "#52606D"
  outline: "#DDD9CE"
  outline-strong: "#C5C0B3"
  primary: "#0B5D4B"
  on-primary: "#FFFFFF"
  primary-container: "#ECF6F3"
  on-primary-container: "#0B5D4B"
  warning: "#9A4D06"
  on-warning: "#FFFFFF"
  warning-container: "#FEF7E6"
  on-warning-container: "#7A3E06"
  warning-border: "#F3D9A4"
  danger: "#B42318"
  on-danger: "#FFFFFF"
  danger-container: "#FEF3F2"
  on-danger-container: "#B42318"
  danger-border: "#FECDCA"
```

## Typography

UI copy uses **IBM Plex Sans** (400, 500, 600, 700) for crisp institutional hierarchy. Kannada script uses **Noto Sans Kannada** with a generous `1.65` line-height ratio so conjuncts never clip. Financial amounts, circular IDs, ratios, and GSTINs use **IBM Plex Mono** with `tabular-nums` alignment. All icons are rendered as crisp `1.5px` stroke monochrome outline inline SVGs; do not use icon fonts or emojis.

```yaml
typography:
  headline-lg:
    fontFamily: "IBM Plex Sans"
    fontSize: 22px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: -0.3px
  headline-md:
    fontFamily: "IBM Plex Sans"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 22px
    letterSpacing: -0.1px
  headline-sm:
    fontFamily: "IBM Plex Sans"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0px
  body-lg:
    fontFamily: "IBM Plex Sans"
    fontSize: 15px
    fontWeight: 400
    lineHeight: 22px
    letterSpacing: 0px
  body-md:
    fontFamily: "IBM Plex Sans"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 20px
    letterSpacing: 0px
  body-sm:
    fontFamily: "IBM Plex Sans"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 19px
    letterSpacing: 0px
  label-lg:
    fontFamily: "IBM Plex Sans"
    fontSize: 13px
    fontWeight: 600
    lineHeight: 18px
    letterSpacing: 0px
  label-md:
    fontFamily: "IBM Plex Sans"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.1px
  label-sm:
    fontFamily: "IBM Plex Sans"
    fontSize: 11px
    fontWeight: 600
    lineHeight: 15px
    letterSpacing: 0.3px
  mono-md:
    fontFamily: "IBM Plex Mono"
    fontSize: 13px
    fontWeight: 500
    lineHeight: 18px
    letterSpacing: 0px
    fontFeature: "'tnum' 1"
  mono-sm:
    fontFamily: "IBM Plex Mono"
    fontSize: 11px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.2px
    fontFeature: "'tnum' 1"
  kannada-lg:
    fontFamily: "Noto Sans Kannada"
    fontSize: 15px
    fontWeight: 500
    lineHeight: 25px
    letterSpacing: 0px
  kannada-md:
    fontFamily: "Noto Sans Kannada"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 23px
    letterSpacing: 0px
```

## Layout & Spacing

Desktop layouts use a 12-column grid centered at `1360px` max-width with `24px` gutters (`3` columns sticky left operational rail, `9` columns stacked workspace modules). Spacing follows a strict `4px` base grid.

```yaml
spacing:
  xs: 4px
  sm: 8px
  md: 12px
  lg: 16px
  xl: 24px
  2xl: 32px
```

## Elevation & Depth

Flat archival ledger depth: cards sit on `#FFFFFF` over `#F7F6F2` paper with `1px solid #DDD9CE` hairline borders and at most a `0 1px 2px rgba(15, 23, 42, 0.04)` micro-shadow. No heavy drop shadows, no glassmorphism, no backdrop blurs, and no gradients.

## Shapes

Sharp institutional geometry: `6px` radius for cards and panels, `4px` for inputs, buttons, and compliance badges, `0px` for table dividers and ledger rows, and `9999px` strictly for the circular Push-to-Talk microphone button.

```yaml
rounded:
  none: 0px
  sm: 4px
  DEFAULT: 6px
  md: 6px
  full: 9999px
```

## Motion & Micro-interaction

Crisp, mechanical state transitions. Interactive controls respond in `120ms`; expandable accordions and drawers settle in `180ms`. Nothing loops decoratively.

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: ease-out
  panel-expand:
    duration: 180ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
```

## Voice & Content Strategy

Authoritative, plain-spoken, and transparent. Use exact Indian currency formatting (`₹3,00,000` / `₹3.0L`), verbatim statutory circular IDs (`PIB PRID 2334976`, `RBI/2025-26/206`), and explicit synthetic-data / prototype disclosures. Action labels name concrete regulatory or workflow outcomes (`Approve Purpose Code 103 Fetch`, `Revoke Consent & Delete My Data`).

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Table** → `@components/table.html` — `table-standard`, `table-interactive`, `table-selectable`

## Do's and Don'ts

- **Do** use `1px solid #DDD9CE` hairline borders, `6px` card radius, `4px` control radius, and `tabular-nums` on all figures.
- **Do** give all Kannada script `line-height: 1.65` (`kannada-lg` / `kannada-md`).
- **Don't** use purple/blue/cyan gradients, dark mode glassmorphism, glowing borders, stock illustrations, emojis, or `rounded-3xl` cards.
