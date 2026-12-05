# IRODA design system · The Lab Notebook

`IRODA / DESIGN SYSTEM / v2.0`

Use this guide for new or revised IRODA web UI, documentation, benchmark reports, slides, announcements and contributor communications.

[Magyar](design-system.hu.md) · [CSS tokens](design/tokens.css) · [Mark](design/mark.svg) · [Visual specimen](design/specimen.en.png) · [Specimen source](design/specimen.html)

**Version 2.0 · 5 December 2026** [Changelog](#07--changelog)

## 01 / Identity

IRODA is an open-source Hungarian enterprise benchmark for AI models and agents working on Hungarian-language business tasks. *Enterprise* names the audience and intended use, not the coverage, so claim only what the published cases support. The name stands for *Intelligent Reasoning for Office Decisions and Actions*. Spell it out once in introductory copy. The Lab Notebook presents the benchmark the way a careful experimenter keeps notes. White squared paper carries the page, headings are handwritten and marked with a highlighter, the reading text is a quiet serif, and the ideas are sketched in pencil. One red circle marks the word that matters, and a spectrum pencil stroke underlines the few links a reader should follow.

![The Lab Notebook specimen with the IRODA mark, the palette, the typefaces, the three steps of a trial and the outcome labels](design/specimen.en.png)

- **Use the mark with IRODA.** The folded sheet and its three lines refer to the starting records, task execution and verification. The last line and the fold are in pen. Use the supplied SVG at 32–48 px next to the IRODA wordmark in the serif face at weight 700 and .06em tracking. Keep at least one quarter of the mark’s width clear around the lockup. Use the mark alone from 24 px for favicons and avatars. Set empty alt text when the adjacent wordmark already gives the name. Do not recolor or stretch the mark, or add shadows or text to it. Its own ink background lets it work on light and dark surfaces.
- **Annotate in pen.** Write section indices as short handwritten notes in pen above the heading, such as `methodology / verification` or `01 / run modes`, set in lowercase and tilted by `tilt-note`. Use indices as wayfinding, with a descriptive heading beneath. In plain text and Markdown, keep the mono form `IRODA / METHODOLOGY`.
- **Mark one thing per view.** A page has one circled word, in its main heading. Each section heading sits on a highlighter stroke. The spectrum stroke is reserved for the key links of a view, step numbers and the final caption of a sketch. If everything is marked, nothing is.

## 02 / Foundations

Use the `--iroda-*` tokens for web work, and keep color codes out of stylesheets. For print, slides and other tools, copy the same values. Version 2.x has one light palette, because pencil and highlighter only read on white paper. [CSS tokens](design/tokens.css)

| Role | Foreground | Background |
| --- | --- | --- |
| Body and secondary text | Ink `#25282E` (`ink`) or muted `#636872` (`muted`) | Paper `#FFFFFF` (`paper`) with grid lines `#E3EBF6` (`grid`) every 26 px (`grid-size`) |
| Links, notes, step numbers, highlighted values | Pen `#C8254F` (`pen`) | Paper and grid |
| The circled word | Circle `#E5383F` (`circle`), at 32 px or larger, with a rough ellipse in the same color | Paper and grid |
| Section headings | Ink | Highlighter `#FFE872` (`highlight`) on the lower 45% of the line |
| Key links and step numbers | Spectrum `#FF8A2A` → `#FF4A4A` → `#FF4D8D` → `#D43DD0` → `#7A4DFF` → `#3A78FF` (`spectrum`, `spectrum-1`–`6`) as a 7 px pencil stroke or as large handwritten text | Paper |
| Lines | Ink pencil at 2.4 px (`pen-width`) for drawn boxes and sketches, hair `#D5D9DF` (`hair`) for separators and table rows | The surface of the line |

**Measured contrast.** The table shows the lowest value among the permitted pairs. Text crosses the grid lines, so text pairs are also measured against the grid color. The [tests](../tests/test_docs.py) recompute these from the tokens.

| Pair | Ratio | Requirement |
| --- | --- | --- |
| Muted on grid | 4.66:1 | 4.5:1 |
| Pen on grid | 4.56:1 | 4.5:1 |
| Ink on highlighter | 11.98:1 | 4.5:1 |
| Circle on grid | 3.52:1 | 3:1, large text only |
| Ink on hair | 10.42:1 | 3:1 |

Circle red reaches only 4.23:1 on white, so use it for the circled word and drawings, never for body text or links. Do not put pen on the highlighter, where its contrast is 4.44:1. `hair` and `grid` are decorative, so do not use them for control boundaries or data.

**Type.** Use Caveat for the display title, section headings, notes, captions and key links. Use Newsreader for reading text, tables and forms. Use the system mono face for case IDs, hashes, commands and status labels. Use tabular numerals for values that share a column. Check all fonts with “Árvíztűrő tükörfúrógép”. The site loads Caveat and Newsreader from Google Fonts with the fallbacks in the tokens.

| Level | Token | Size | Style |
| --- | --- | --- | --- |
| Display | `type-display` | 54–116 px | Caveat 700, line height `leading-display`, tilted by `tilt-display`, centered |
| Section heading | `type-section` | 36–52 px | Caveat 700 on the highlighter, centered, sentence case |
| Note and small heading | `type-note` | 32 px | Caveat 700. Notes are in pen. |
| Body | `type-body` | 19 px | Newsreader 400, line height `leading-body`, measure up to 720 px (`measure`), left-aligned |
| Secondary | `type-small` | 15 px | Newsreader, muted |
| Index, version, case ID, hash, code | `type-label` | 13–14 px | Mono, line height `leading-label` |

**Paper, pencil and space.** Draw the grid on the page background, never inside a sheet or a code block. Work on a 4 px base with the `space-*` steps: 8 px within a label group, 16 px between rows, 26 px inside sheets (one grid square) and 64–84 px between major sections. Draw boxes with an ink border of `pen-width` on a pseudo-element behind the content, roughened by the shared SVG filter (`feTurbulence`, base frequency .035, two octaves, seed 7, displacement 3.2). Never apply the filter to text. Sheets use `radius-sheet`, and badges and small controls use `radius-pill`. Cap the content at 1080 px (`container`) with 20 px side gutters, 16 px on narrow screens. Center headings, figures and fact rows, and left-align paragraphs. Tilt sheets by at most .6° and remove the tilt on narrow screens. Stack columns below 760 px without changing the reading order.

**Accessibility.** Target WCAG 2.2 AA. Maintain 4.5:1 for ordinary text and 3:1 for large text and meaningful control boundaries against adjacent colors, including the grid. Use a visible 2 px pen focus outline with 3 px offset, and 6 px around the key links. Test keyboard order, zoom and reflow at 320 CSS px. Design standalone controls around 44 × 44 CSS px targets (`target`). Pair color with text or a shape. Hide sketches from assistive technology only when a caption or paragraph next to them says the same thing. Label inputs, icon-only actions and data graphics. [WCAG 2.2](https://www.w3.org/TR/WCAG22/)

**Motion.** Motion shows how the benchmark works. It never decorates. The signature movements are a pencil line that draws and a row that gets checked. Keep to existing tokens, and use `motion-draw` (800 ms) for a line that draws and `motion-feedback` (150 ms) for hover changes such as a thicker spectrum stroke. Play once when the element comes into view, then hold the end state, so a still frame carries the full message. Anything that moves for more than 5 seconds needs a visible pause control. With reduced motion, or without JavaScript, show a static state with the same message and no lost content. Reserve the space up front so nothing shifts. Timelines are a pure function of time and are scrubbable. Don't use looping or moving backgrounds, parallax, scroll-jacking, particles, glow or motion blur.

## 03 / UI patterns

| Pattern | Anatomy and behavior |
| --- | --- |
| Masthead | Skip link, mark, IRODA wordmark with a short descriptor, quiet serif navigation and a handwritten language switch whose current language sits on the highlighter. Use `lang`, `hreflang` and `aria-current` as appropriate. |
| Hero | Centered and close to a full screen: the handwritten display question with one circled word, a handwritten subtitle in muted, one paragraph of context, the author line with the version and date, then up to three key links. |
| Section header | Handwritten pen note as the index, the heading on the highlighter, then one paragraph of context. One primary action per section. Leave the period off the heading. |
| Key links | Large Caveat link text with an optional 29 px icon and a 7 px spectrum pencil stroke beneath. The stroke thickens on hover. Use them for the few links a reader should follow, never in running text. |
| Sketch | Up to three pencil drawings side by side, each with a handwritten caption and a circled step number. The last caption may use the spectrum. Draw with `pen-width` ink, use pen for what changes, and keep labels short. |
| Notes | A definition list laid out as a two-column grid: the term as a handwritten pen note, the value in serif beneath. One column on narrow screens. |
| Pencil box | A sheet with a drawn ink border and 26 px padding, for options of equal rank side by side, such as the two benchmark modes. A slight opposite tilt on each box is allowed. |
| Pinned sheet | The live case file: one trial played once on a pencil-bordered sheet held by a strip of highlighter tape. Tool calls, then the grader's checks, then the outcome labels. Label it “Illustrative example”, use real tool names, and give screen readers a text summary. Never present it as a measured result. |
| Fact row | Up to four real, sourced numbers in Newsreader 600 at section size, alternating ink and pen, with a muted caption under each. No illustrative or estimated figures, and include the limits too, such as the number of cases. |
| Disclosure | Native `details` and `summary` with a handwritten pen label. Keep the essential content visible while closed. |
| Code block | A white sheet with a pencil border, mono type and wrapping lines. It carries commands only. |
| Fields and controls | Persistent serif field label, optional help and a specific inline error. Small controls are pills with an ink border and handwritten text, and turn highlighter on hover. Use native buttons for operations and links for navigation. Underline links in prose. |
| Records and tables | Serif table on white with a 1.5 px ink rule above and below, a thin ink rule under the header and hair rules between rows. Use real table headers and a caption. Keep identifiers copyable, align numbers right, show units in column headers and announce sorting changes. Keep wide tables in a labeled scroll region. |
| Loading, empty and failed | Say what is loading. Explain why a view is empty if known and offer the relevant next step; an empty result area is a dashed pencil sheet. For failures, name what failed and give a recovery action when one exists. Preserve usable data if only part of a view fails. Announce meaningful asynchronous updates. |
| Footer | An ink rule, then the IRODA wordmark, short descriptor, license link and a mono status label, centered. |

Use the outcome colors as ink/fill pairs with a 1.5 px border in the ink color. Include the label even when an icon is present. [CSS tokens](design/tokens.css)

| Meaning | Label | Pair | Ink / fill |
| --- | --- | --- | --- |
| Grader returned `C` | Correct | `correct` | `#315443` / `#E0EADC` |
| Grader returned `I` | Incorrect | `incorrect` | `#8D3029` / `#F6DFD9` |
| Run error or unfinished trial | Run error / Incomplete | `attention` | `#68480F` / `#F5E8C9` |
| Publication or roadmap state, unavailable value | Preview / Available / Coming soon / Planned / Unavailable | `neutral` | `#636872` / `#EEF0F3` |

Keep outcome badges distinct from roadmap labels. Show “Unavailable” for a missing value and “0” for a measured zero. Preserve the underlying score and run state.

## 04 / Voice and localization

Write like a colleague’s lab notes: plain, specific and checkable. Start with what the reader can do, what changed, or what was observed. Use concrete verbs and sentence case in Hungarian and English titles, labels and descriptors. Keep one claim per sentence when reporting results. Expand an acronym at first use for a general audience. Use `IRODA` in both languages and distinguish the project from its fictional office, Rézrigó Élelmiszer-nagykereskedelmi Kft.

| English | Magyar |
| --- | --- |
| Open-source Hungarian enterprise benchmark | Nyílt forráskódú magyar nagyvállalati benchmark |
| Model benchmark | Modellbenchmark |
| Agent benchmark | Agentbenchmark |
| Benchmark preview | A benchmark előzetese |
| View the run log | Futtatási napló megtekintése |
| The run stopped before grading. View the run log for details. | A futtatás a pontozás előtt leállt. A részleteket a futtatási naplóban találod. |
| No published results yet. | Még nincsenek közzétett eredmények. |

- Publish Hungarian and English versions of project pages, core documentation and release materials with matching claims and links to the corresponding language. In Hungarian, use natural phrasing and direct informal second person for instructions. Preserve double accents and Hungarian quotation marks („…”).
- Keep case IDs, code, machine-readable timestamps and MCP identifiers verbatim. Benchmark prompts and MCP identifiers stay Hungarian. Label any translated prompt excerpt as a translation for readers.
- Localize dates, separators and currency for display. For example, `2026. november 8.` and `1 250 Ft` in Hungarian, `8 November 2026` and `HUF 1,250` in English. Use nonbreaking grouping spaces in Hungarian and retain ISO dates in exported data.

### Glossary

Use one word per concept, so claims and published results stay comparable across languages.

| English | Magyar | Meaning and use |
| --- | --- | --- |
| enterprise benchmark, business task | nagyvállalati benchmark, üzleti feladat | The project's positioning. Keep *office* for the simulated office and the MCP tools, as in *office tools* and *office reference date*. |
| case | feladat | The benchmark unit, with a stable ID. In Hungarian, use *eset* where the text also discusses business task records or names a `kind`, as in *olvasási eset*. |
| starter case | mintafeladat | The two public cases with published expected results. |
| follow-up task, task record | követési feladat, feladatrekord | A business record in the database `feladat` table. |
| Inspect task | Inspect-feladat | `model_benchmark` or `agent_benchmark`. |
| model mode, agent mode | modellmód, agentmód | The two ways to run. Use *model benchmark* and *agent benchmark* when reporting results. |
| trial | próbálkozás | One execution of a case on a fresh database copy. Avoid *attempt*. |
| run | futtatás | A complete `inspect eval` execution. As an adjective in Hungarian, use *futtatási*: run error, log, settings. Keep *futási* for runtime things: runtime, trial database. |
| evaluation | kiértékelés | A graded run with a model, as opposed to the local tests. |
| grader | pontozó | The deterministic checker. Use *scorer* only for the Inspect API name. |
| correct, incorrect | helyes, helytelen | A graded outcome (`C`, `I`). Keep *error*, and Hungarian *hiba* and *hibás*, for run errors. |
| incomplete | befejezetlen | A trial left without a score. |
| seed | seed, kiinduló adatbázis | The versioned `data/seed.db`. In Hungarian, write *kiinduló adatbázis (seed)* at first use. |
| hash | lenyomat | A SHA-256 value. A Docker image *digest* keeps its name. |
| reference date | fordulónap | The office's simulated current date. |
| agent, reference agent | agent, referencia-agent | Hungarian text does not translate this as *ügynök*. |
| read tool, write tool | olvasóeszköz, íróeszköz | MCP tools. For modes, use read-only mode and writable session. |

## 05 / Reports and communications

| Material | Structure |
| --- | --- |
| README or docs | One-sentence purpose, status, runnable next step and related references. Prefer selectable code and short headings. |
| Release note, announcement or email | Name the release or change in the title. Open with the reader-facing change, state its scope, then give one next action. Link to the release or supporting artifact. In email, put key text in the message body. |
| Slides, social cards and print | Use squared paper, the mark with the wordmark, a handwritten title with at most one circled word and one sketch, chart or set of key points. Add the version or source in a pen note. Include the claim and key figures in surrounding text or alt text when exporting an image. |
| Results page or report | Lead with what ran and what was scored. Separate model and agent modes. Show eligible denominators, scored counts, errors and incomplete trials. Include case/seed versions, exact model and agent configuration, date and a reproducibility link. Follow the [measurement methodology](methodology.en.md). |

Use directly labeled horizontal bars or a compact table for comparisons. Start bar axes at zero. Show counts alongside percentages, identify the denominator and distinguish missing trials from incorrect answers. Use the same scale for comparable panels, and add accessible text or a table with the same values. Mark specimen data as illustrative. Describe the coverage of public starter cases before drawing conclusions about performance.

**Chart colors.** Draw bars by hand: an ink outline at 1.6 px through the shared rough filter, muted or hair fills for the comparison series, and a pen fill for the highlighted series. Put values above the bars in serif, and the change against a baseline as a handwritten pen note. Cut a bar that runs past the chart with a visible break and keep the real value above it. For an outcome breakdown, use the outcome ink colors and separate adjacent segments with a 2 px paper gap. Show model and agent modes in separate panels rather than separating them by color. Give every segment a direct text label.

### Copy examples

**Release announcement**

> **IRODA benchmark preview**
>
> Run two public starter cases against a simulated Hungarian office. One checks a structured answer. The other checks whether the agent creates the requested follow-up without changing existing records.
>
> Run the starter cases.

Link the final line to the run guide. For a social card, keep the title and the first sentence on the card and put the scope and link in the post.

**Run summary**

> **MODEL / STARTER CASES · ILLUSTRATIVE**
>
> Of 10 scheduled trials, 8 received a score. Six were correct and two were incorrect, for 75% accuracy among scored trials. One trial ended in a run error and one was incomplete.

Follow the summary with case-level results and the run configuration. Name the denominator beside the metric wherever it appears.

### Markdown

Use the notebook structure in plain Markdown. The renderer supplies the palette and typography, including GitHub's dark mode, so use readable text labels for all states and do not rely on background color. Keep heading anchors stable when reformatting existing documents.

Open every document with these items, in this order:

1. The heading. On the project README, the supplied mark sits above it, and the project name and headline stay selectable text.
2. A short mono document label, such as `IRODA / METHODOLOGY`. Versioned material includes the version: `IRODA / DATASET / v0.1.0`.
3. One sentence on what the document is for.
4. A link row: the language counterpart first, then related documents, separated by ` · `.

| Element | Rule |
| --- | --- |
| Language pairs | Name standalone documents `name.hu.md` and `name.en.md`. The exceptions are `README.md` (Hungarian) with `README.en.md`, and `ADATLEIRAS.md` with `DATASET.md`. `CONTRIBUTING.md` and `AGENTS.md` carry both languages in one file, with the Hungarian part under `## Magyar`, including its own label and the commands. |
| Code block | Use a `~~~sh` fence with a language tag. Include only the command, without printed output or `$`. Mark values to fill in with a descriptive placeholder. |
| Source link | Put it at the end of the paragraph as standalone text: `[Measurement methodology](methodology.en.md)`. Separate several links with ` · `. |
| Prompt excerpt | Use a labeled quotation with a link to the source. Mark English text as a translation. |
| Checks and outcomes | Use a table with text status labels. |

## 06 / Applying and changing the system

1. Start from this guide and the supplied assets. Every site page loads the same tokens and mark from `site/dist/`, and the stylesheet uses only `--iroda-*` tokens. After updating the canonical assets, refresh the deployed copies from the repository root with `cp docs/design/tokens.css docs/design/mark.svg site/dist/`, then run `node site/og/render.js` to redraw the share images and the specimens. Keep `tokens.css` before `style.css` on every page.
2. Review the smallest and widest layouts, long Hungarian labels, focus order, reduced motion, all relevant UI states and any exported or printed version. Verify that labels and claims agree across languages. `uv run --locked pytest tests/test_docs.py` checks the contrast pairs, document structure, language pair parity, relative links and the token copy.
3. Update both guides, the relevant token or asset, and the changelog in the same change when introducing a shared rule. A new rule or token raises the minor version. Raise the major version when an existing token's value or meaning changes in a way that requires reworking earlier material. Keep versioned reports traceable to their benchmark configuration and design-system version.

## 07 / Changelog

| Version | Date | Change |
| --- | --- | --- |
| 2.0 | 5 December 2026 | The Lab Notebook replaces the Case File: squared paper, Caveat and Newsreader, pen, circle, highlighter and spectrum. New palette and type tokens replace the surface, copper, ledger and rule tokens. New patterns: hero, key links, sketch, notes, pencil box, pinned sheet and hand-drawn charts. The mark is recolored in ink and pen. The specimen is rendered from HTML. |
| 1.2 | 8 November 2026 | Motion rules, live case file pattern and the `motion-draw` token. |
| 1.1 | 8 November 2026 | Glossary, document structure and language pair rules. Token names, measured contrast, chart colors and new UI patterns. New tokens: `rule-on-ledger`, `leading-*`, `tracking-*`. Bilingual specimen and automated checks. Enterprise positioning, fact row. |
| 1.0 | 8 November 2026 | First release. |
