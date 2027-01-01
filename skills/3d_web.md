# 3D Web Experience Skill (WebGL & CSS 3D)

Use for `3d` websites, interactive product try-ons, 3D shelves/carousels, configurators, and spatial portfolios.

## Choose the Right 3D Engine
- **WebGL / Three.js / R3F:** Complex geometry, custom GLSL shaders, real-time lighting, PBR materials, particles. Auto-resize camera/renderer, dispose GPU resources, cap DPR (`Math.min(devicePixelRatio, 2)`), lower particles on mobile.
- **Zero-WebGL CSS 3D (`preserve-3d`):** Instant-loading editorial shelves, cards, books, apparel try-ons, lookbooks at locked 60fps.

## Proven CSS 3D Patterns
- **Extruded Prism Geometry:** `perspective: 2200px`, `transform-style: preserve-3d`, `backface-visibility: hidden`, perpendicular faces (`translateZ(d/2)` spine, `rotateY(90deg) translateZ(ws/2)` cover).
- **Dynamic Face Shading:** Per-frame CSS var `--shade` (`::after { background:#000; opacity:var(--shade) }`) darkening faces as they turn away from light.
- **Smooth-Step Parting:** `B(r) = Math.abs(r)>=1 ? Math.sign(r)*.5 : (r + Math.sin(Math.PI*r)/Math.PI)/2` for seamless infinite shelf opening.
- **Exponential Damping Loop:** `dt = Math.min(.05, (now-last)/1000); k = 1 - Math.exp(-dt * rate);` with periodic modulo renormalization.
- **Unified Input:** Pointer drag with flick inertia (`pos - flick * 3.2`), debounced wheel accumulator, arrow keys, `Enter`/`Escape`.
- **Atlas Cropping:** Single high-res sprite sheet cropped via `% background-size` and `x/(W-w)*100%` position.
- **Transitions & Polish:** FLIP `clipPath` sheet expansion from `getBoundingClientRect()`, SVG `feTurbulence` ink-bleed reveal, clip-path scanline swap, `@media (pointer:fine)` magnetic cursor, `prefers-reduced-motion` guard.
