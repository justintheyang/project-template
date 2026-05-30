# figures/

Polished publication figures. **One folder per figure.**

## Per-figure layout

```
figures/<fig_slug>/
├── <fig_slug>.afdesign      # editable composer (Affinity Designer 2 / Illustrator / Keynote / PowerPoint)
├── source/                  # raw panel inputs the composer links to
│   ├── *.pdf                # vector panels exported by chapter chunks (ggsave)
│   ├── *.png                # raster panels (screenshots, schematics)
│   └── README.md            # optional: one line per source — what it is and where it came from
├── <fig_slug>.pdf           # final vector export — for papers/posters
└── <fig_slug>.png           # final raster export — for slides
```

`<fig_slug>` is `fig<NN>_<short_descriptor>` — e.g. `fig01_condition_effect`. Zero-pad the number so figures sort in the order they appear in the manuscript.

## How a figure gets built

1. **Generate panels from an analysis chunk.** In the chapter chunk that produces the plot, save it to `figures/<fig_slug>/source/` *in addition to* rendering it inline:

   ```r
   p <- ggplot(...) + ...

   ggsave(
     here("figures/fig01_condition_effect/source/posterior_panel.pdf"),
     p, width = 4, height = 3, device = cairo_pdf
   )

   p   # also renders inline in the book
   ```

   Use `cairo_pdf` (or `device = "pdf"`) so the polished editor gets editable vector paths. Keep panels adjacent to the composer file — Affinity stores linked-image paths relative to the `.afdesign` and breaks if you move them apart.

2. **Compose in your editor.** Open `<fig_slug>.afdesign`, drag panels onto the canvas, mark them linked (Affinity: View → Resource Manager → "Make Linked"). Add typography, labels (a/b/c), annotations.

3. **Export.** From the composer, export `<fig_slug>.pdf` (vector, papers) and `<fig_slug>.png` (raster ~300dpi, slides).

When you re-run the analysis, the source panel rewrites. Reopen the composer and the linked panel updates — re-export to refresh the final PDF/PNG.

## App notes

- **Affinity Designer 2** — full linked-image support via Resource Manager. Stores paths relative to the `.afdesign` when the linked file sits adjacent to it.
- **Illustrator** — same workflow (Window → Links). Substitute `.ai` for `.afdesign`.
- **PowerPoint** — Insert → Pictures → Link to File works on Windows; flaky on macOS. Embed-and-re-import is the safer pattern.
- **Keynote** — no linked-image support. Always embeds. Replace via right-click → Replace Image when a panel changes.

## figures/ vs analyses/_book/

`analyses/_book/` is the rendered Quarto book (gitignored, `make render` regenerates). Figures inside it are inline chunk outputs.

`figures/<fig_slug>/` is the polished publication artifact (committed, referenced by papers and slide decks). Figures land here only after a manual polish pass through the composer — not automatically.
