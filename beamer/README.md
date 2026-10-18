# Quiznight 2026 (Beamer)

This is a minimal Beamer reimplementation of the earlier Torino-inspired theme (Torino itself is not required). It keeps `realhats` Santa hats and supports compiling individual category files and the complete presentation.

## Build

From the project root:

```sh
mkdir -p build
pdflatex -interaction=nonstopmode -halt-on-error -output-directory=build main.tex
pdflatex -interaction=nonstopmode -halt-on-error -output-directory=build categories/schaetzen.tex
```

The master PDF is `build/main.pdf`; the standalone category PDF is `build/schaetzen.pdf`.

## Populate Schätzen

Edit the `\EstimateQuestion{question}{numeric answer and units}` calls at the end of `categories/schaetzen.tex`. Keep sources and additional notes in LaTeX comments. The Linear and Log rounds are populated from the root README.md and end with `\EstimateRender{Linear}` and `\EstimateRender{Log}`, respectively.

Each round has a subsection announcement: Runde 1 (Linear) and Runde 2 (Log). An empty overview follows and reveals one numbered question per click, keeping earlier questions visible. Counters align with the first line of each question. Two slides per question follow: the question, then the question in a smaller font with its numeric answer and units. Sources and additional notes are not rendered. Question totals are calculated separately for each round; the current rounds contain eight and nine questions.

**Editing guidance for Codex:** Do not modify the shared theme or category macros when only filling quiz content. Escape LaTeX special characters such as `%` and `&`; add maths using standard LaTeX. Keep overview questions short (ideally one line). Check PDF for overfull boxes after populating real questions.

## Structure

- `preamble.tex`: typography, colors, shared branding and section-title macros.
- `main.tex`: presentation entry point; includes category modules.
- `categories/schaetzen.tex`: self-contained category entry point, content, and rendering logic.

Later categories can implement their own layout and macros while sharing `preamble.tex`.
