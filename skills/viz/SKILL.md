---
name: viz
description: Rules for figures, charts, maps, and tables, and how to choose a tool (ggplot2, plotnine, plotly, Observable Plot, D3, Leaflet, mapgl, gt). Use when you make or change a figure, chart, map, or table in any language.
---

# Visualization

## Show the data

- Show the raw data with each summary. Do not show a summary alone.
  For a large sample where the points overlap, show the distribution, for example a violin plot, a raincloud plot, or a box plot with the points or a density.
- Do not use a bar chart with error bars for continuous data.
- Use bar charts only for counts, proportions, and totals. Do not use them for means.
- Put the sample size in each group label, for example `Group A (n = 24)`.
- Order the groups by a value that has a meaning, not by alphabetical order without a reason.
- Use a palette that is safe for color blindness. Give each group the same color in all figures.

## Color and text

- Give light colors a dark contour, so that marks have 3:1 contrast on a light background.
- Show each group with color and one more channel, for example shape.
- Label groups directly on the plot. Then remove the legend.
- Show the focus in a strong color. Make the other data grey or more transparent, but keep it visible.
- Use text colors that are different from data colors. Make the title, subtitle, and body text clearly different.
  A direct label can use a darker shade of its data color with 4.5:1 contrast to the background.
- Name the measure in the title or subtitle.
  - Put short units in the tick labels, for example `40 mm`, `$5`, or `20%`, or put the unit only on the top tick. Then remove the axis title.
  - Keep an axis title with the units when the figure is for a manuscript or a journal, when the unit is long, or when the axis uses a log scale.
- Test the palette for color vision deficiency. Also test the colors between the palette anchors.

## Theme and palette

Use the theme and palette that the project already has.
For a new project, let me choose the palette before you make the figures.

- Show the options as a preview page, not as a list of hex values.
  - Run [scripts/style-preview.py](scripts/style-preview.py). It shows each palette with three simulated color vision deficiencies and a sample chart.
  - [scripts/style-preview.html](scripts/style-preview.html) is the page with the default palettes and styles.
    After you change the defaults in the script, run it again with `--out` set to this file.
  - The page goes to `.superpowers/style/preview.html`. Open it with `open`.
  - To try a new palette, copy the script, add it to `PALETTES`, and check that its closest pair stays near 5 or more in each simulation.
- Offer these palettes, in this order:
  - Colorado (recommended): aspen `#E8C15A`, sunset `#E59A4E`, redrock `#C46A48`, sandstone `#E9CDAE`, pine `#2F5640`, lake `#5C9CC0`, ice `#A9D2E3`.
  - Garden: sky `#8CC7EA`, sage `#A3CDBA`, moss `#6E9E72`, wheat `#E9CF84`, clay `#EBA488`, lavender `#B7A4D6`, bark `#6B5544`.
  - Okabe-Ito pastel and Tol Light, for the strictest color vision needs.
- Use a minimal theme: a white background, few grid lines, and dark grey text (`theme_minimal()` in ggplot2 and plotnine).

## Choose the tool

| Need | R | Python | Web (React) |
|------|---|--------|-------------|
| Static figure | ggplot2 | plotnine, or seaborn and matplotlib | Observable Plot |
| Chart with hover only | plotly | plotly | Observable Plot |
| Chart with zoom, pan, or 3D | plotly | plotly | react-plotly.js |
| Custom interactive graphic | Not applicable | Not applicable | D3 |
| Interactive map | leaflet | folium | react-leaflet |
| Large or 3D interactive map | mapgl | pydeck | maplibre-gl |
| Table | gt | great_tables | Not applicable |

- Start with a static figure. Make a figure interactive only when both of these are true:
  - the reader needs hover, zoom, or filter;
  - the output is HTML (Quarto HTML, Shiny, or a web app).
- On the web, use Observable Plot first, then plotly, then D3.
  - Use plotly only when the reader needs zoom, pan, or 3D.
  - Use D3 only when Observable Plot and plotly cannot make the graphic.
  - Examples: a custom layout, linked views, or custom transitions.
- Give each figure alt text that tells the main result.

## Reference files

Read the file for the tool that you use:

- [references/r.md](references/r.md): ggplot2 distributions, layers, labels, and tables.
- [references/grammar-style.md](references/grammar-style.md): ggplot2 and plotnine themes, color, text, fonts, and export.
- [references/python.md](references/python.md): plotnine, seaborn, plotly, and great_tables.
- [references/web.md](references/web.md): Observable Plot, plotly.js, and D3 in React.
