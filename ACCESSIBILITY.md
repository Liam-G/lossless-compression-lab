# Accessibility

The report is meant to be read by anyone, including people using a screen reader, high zoom, or a dark theme.

## What is in place

- **Every image has alt text**: all 71 figures drawn in light and dark versions, and all 257 other Markdown
  images (checked December 6, 2026). For the 71 figures, the alt text states the result shown, not only the
  chart type.
- **Exact numbers in text form.** Charts in the project pages are followed by tables with the exact bytes, and
  the chapters give their results in tables as well as in figures.
- **Light and dark versions.** Those 71 figures switch with the reader's theme through `<picture>` elements.
- **A summary first.** Chapters 1 to 6 open with a short table: target, hypothesis, prediction, result.

## Supported environments

GitHub's web interface, in light and dark themes. The pages are plain Markdown and also read in other Markdown
viewers, where the figures appear in their light version.

## Known limitations

- **Chart colors have not been tested** for color-vision deficiencies.
- **Formulas are written in LaTeX** and rendered by GitHub. How well a screen reader reads them depends on
  GitHub's math rendering.
- **Some tables are wide** and scroll sideways on narrow screens.
- **Older generated figures in the project pages** use a shared alt text ("Delivered size by profile and input")
  that is less specific than the report figures.

## Reporting a barrier

Open a [public issue](https://github.com/Liam-G/lossless-compression-lab/issues/new/choose) that names the page and what got in the way. Barriers are fixed like
any wrong number.
