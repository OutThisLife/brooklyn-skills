# A whole paper

A paper is figures plus prose, tables, numbers and sources that all have to agree. Most revisions break one of those, so let the build keep them in step.

## One build, three sources

- **Numbers** come from a check script that prints every derived value. Prose and figures quote that output.
- **Figures** are drawn by a script as SVG with real text and embedded at build time.
- **Prose** is one HTML body file with figure slots.

One command runs the checks, draws the figures, builds the HTML and prints the PDF with headless Chrome.

## Number at build time

Give sections, tables, figures and sources short labels and let the build number them in order of appearance and fill in cross-references. Fail the build on a label that is cited and not defined.

## Draw the idea, not boxes

A flowchart of lettered boxes is the weakest figure in an engraved paper. If the text describes a loop, draw a ring; if it describes a part, draw the part. Number the stations and reuse those numbers in the table that explains them.

## Fit the text

SVG has no layout. Estimate a label's width as about half its font size per character and check it against its box. Keep labels off lines.

## Read the PDF

Render every page to an image after any change. Look for a page more than a third empty, a table header stranded at the bottom of a page, and a caption apart from its figure. Let only long tables split.

## Keep claims honest

State in the abstract what was run and what was not. After a rewrite, give a second reader the previous version and the sources, and have them check each changed claim and cross-reference.
