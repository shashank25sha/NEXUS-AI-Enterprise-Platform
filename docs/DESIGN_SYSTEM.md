# NEXUS design system

One theme, defined in `frontend/src/theme.css` (tokens at the top). The app is full screen: a charcoal sidebar on the left and a light-grey content area filling the rest, with no outer frame.

| Token | Value | Use |
| --- | --- | --- |
| `--ink` | `#1e1f22` | Charcoal: sidebar, dark cards, primary buttons |
| `--canvas` | `#e4e4e4` | Light-grey content area |
| `--card` | `#ffffff` | Cards (28px radius) |
| `--hl` | `#d6f25b` | Lime highlight: badges, tags, send button, Ask Nex card |
| `--lav` | `#b9b0f2` | Lavender: charts, bubbles, Nex's hoodie |

Typography: Plus Jakarta Sans (bundled through `@fontsource-variable/plus-jakarta-sans`, no external font request). Page titles are large with tight tracking; statistics are large numbers with small units.

Highlight colour can be changed in Settings (lime, sky, lavender, amber) and sets `--hl`.
Logo: the triangle is a vector (`NexusMark`); the wordmark is `public/brand/wordmark-dark.png` (for charcoal) and `wordmark-light.png` (for light and lime backgrounds).
`legacy.css` styles the older pages with colour variables (`--k*`) so they follow the same look.
