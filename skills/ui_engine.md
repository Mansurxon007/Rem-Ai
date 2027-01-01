# Adaptive UI, Color Principles & 3D Motion Engine (`wow` | `3d`)

Load this skill whenever the prompt contains `wow` (premium anti-template UI + color psychology + 2D motion) or `3d` (spatial CSS 3D / WebGL experiences).

## MODE 1: `wow` — 60-30-10 Color Principles & Purpose-Driven Motion
1. **60-30-10 Color System (Max 4–5 `:root` tokens):**
   - **60% Dominant Canvas:** Never sterile `#FFFFFF` or pitch `#000000`. Use tinted neutrals: warm alabaster/paper (`#EDEBE6`, `#F7F5F0`, `#E9E4DC`) or deep obsidian/espresso (`#0D0D0D`, `#11100F`, `#09090B`).
   - **30% Structure & Surface:** Soft ink (`#141414`, `#1D1F22`, `#F4F4F5`), hairline borders (`1px solid rgba(255,255,255,.10)` dark / `rgba(20,20,20,.12)` light), tinted shadows (`rgba(40,30,20,.45)`).
   - **10% Focal Accent:** One signature hue restricted to CTAs, active indicators, logo, and micro-states (<=5% in ultra-minimal editorial). Ban generic purple/blue SaaS gradients and default 3-card rows.

2. **Industry Color + Animation Matrix:**
   - **AI / SaaS / DevTool (Obsidian Monolith):** `#0D0D0D` / `#161616` / `#F4F4F5` / `#E2D9C7` or micro `#2563EB`. *Ease:* `cubic-bezier(0.16, 1, 0.3, 1)`. *Motion:* border glow, bento stagger, snap pills.
   - **Luxury / Fashion / Try-On (Modern Atelier):** `#E9E4DC` bone canvas, frosted glass (`backdrop-filter: blur(22px) saturate(1.5)`, `inset 0 1px 0 rgba(255,255,255,.7)`), `#1D1F22` ink, `#D4AF37` champagne/white edge. *Ease:* `cubic-bezier(0.2, 0.8, 0.2, 1)`. *Motion:* sheen sweep, scanline clip-path swap, slow 3-layer parallax.
   - **Editorial / Cinema / Archive (Paper & Cobalt):** `#EDEBE6` paper + SVG `feTurbulence` grain (`mix-blend-mode: multiply; opacity: .55`), `#141414` ink + `1px` rules, `#1F3FB0` cobalt or `#C86D51` terracotta. *Type:* serif display (`Newsreader`/`Instrument Serif`) + uppercase small-caps sans (`10.5px`, `tracking .09em`). *Motion:* text mask roll, FLIP `clip-path` sheet expand, SVG ink-bleed mask.
   - **Fintech / Medical / Enterprise (Swiss Trust):** `#FAFAFA` / `#FFFFFF` / `#09090B` / `#E4E4E7` / muted sage or cobalt. *Motion:* crisp `220–360ms`, tabular nums, micro-chart draws.
   - **Wellness / Eco / Architecture (Earth / Noir):** `#11100F` or `#F7F5F0`, `#1C1A18` cocoa, `#8A9A86` sage, `#8C857B` taupe. *Motion:* breath-paced `700–1100ms`, masked scale-down (`1.05 → 1.0`).

3. **Editorial & Interactive Craft Patterns:**
   - **Text Mask Roll:** Wrap dynamic labels in `overflow:hidden` and slide `translateY(±110%) → 0` via Web Animations API (no opacity fades).
   - **Sliding Pill Tabs:** Move one indicator element using `offsetWidth` + `translateX(offsetLeft)` on `resize` and `document.fonts.ready`.
   - **Scanline Clip-Path Reveal:** Stacked `cur`/`next` layers + glowing scan bar + screen-blended hairline grid swept with `clipPath: inset(...)`.
   - **SVG Ink-Bleed Reveal:** `<filter>` (`feTurbulence` + `feDisplacementMap`) masking expanding `<circle>` blobs.
   - **FLIP Modal Expansion:** Expand detail view from trigger's `getBoundingClientRect()` via `clipPath: inset(t r b l round 3px)` + matching rotation; reverse on close.
   - **Magnetic Cursor:** LERP ring + dot morphing via `document.elementsFromPoint()`, guarded by `@media (pointer:fine)`.
   - **Accessibility & Responsive:** Always honor `prefers-reduced-motion`; fluid `clamp()` / `min(vh,vw)` tokens; `<640px` single-col, `768px` 2-col, `1024px+` asymmetric; touch targets `>= 44px`.

## MODE 2: `3d` — Spatial CSS 3D & Interactive WebGL
1. **3-Layer Depth Parallax + Ghost Type:** Blurred backdrop → oversized stroked display word (`-webkit-text-stroke: 1px`) → interactive 3D stage.
2. **True CSS 3D Multi-Face Prisms (`preserve-3d`):** `perspective: 2200px`, `backface-visibility: hidden`, perpendicular spine/cover faces, dynamic per-frame `--shade` darkening overlay.
3. **Infinite 3D Arc & C1 Slot Parting:** Cloned items (`2–3×`), wrapped index `[-TOT/2, TOT/2)`, smooth-step parting `B(r) = Math.abs(r)>=1 ? Math.sign(r)*.5 : (r + Math.sin(Math.PI*r)/Math.PI)/2`, distance blur, pointer tilt, hover lift.
4. **Frame-Rate Independent Physics:** `dt = Math.min(.05, (now-last)/1000)`, damping `1 - Math.exp(-dt * rate)`, pointer drag + flick inertia + wheel accumulator + keyboard arrows, off-screen `visibility:hidden`.
5. **Performance:** Sprite-sheet atlas cropping via `% background-size` + `x/(W-w)*100%`, responsive auto-resize, reduced blur/particles on mobile.
