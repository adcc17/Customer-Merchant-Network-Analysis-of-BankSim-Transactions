# Power BI dashboard

*Tiếng Việt: [README.vi.md](README.vi.md)*

Four pages, 1280 px wide, one per research question plus a robustness page:

| Page | Size | Content | Reference image |
|---|---|---|---|
| RQ1 | 1280 × 1211 | Where fraud is concentrated: merchant Pareto, category table, network position, customer curve | [preview_rq1.png](assets/preview_rq1.png) |
| RQ2 | 1280 × 1402 | Central and bridging merchants: map, "who they are" table, three two-group dot plots | [preview_rq2.png](assets/preview_rq2.png) |
| RQ3 | 1280 × 1423 | Communities: network, fraud rate by community, category matrix, tie strength by community | [preview_rq3.png](assets/preview_rq3.png) |
| Validation | 1280 × 1266 | Robustness table, the clean community across four versions, real result vs shuffles, limitations | [preview_validation.png](assets/preview_validation.png) |

The previews are mock-ups drawn by the asset scripts with the real numbers. They show the intended design; the Power BI pages match them up to a few pixels.

## How the dashboard is built

Everything static is drawn into one **background image per page** by the Python scripts in [scripts/](scripts/): titles, subtitles, panel frames, footnotes, legends, the small text under each card, the median bars of the dot plots and the labels of the bridges. Power BI holds only the data-driven parts: the big value of each card, the charts, tables and network images, placed at exact positions over the background.

Every number on a page is read from a CSV, and every sentence that states a result is checked with an `assert` before it is drawn. If the notebook results change, rerun the scripts and the pages follow.

| Folder | Content |
|---|---|
| `scripts/` | `make_rq1_assets.py` … `make_validation_assets.py` (backgrounds, images, dashboard CSVs, measures, previews), `make_pbip.py` (Power BI project), `network_layout.py`, `map_draw.py`, `paths.py` |
| `assets/` | `bg_*.png` page backgrounds, `img_*.png` network images, `preview_*.png` mock-ups, `theme_light.json` report theme |
| `data/` | CSV files made only for the dashboard (`*_dash.csv`, `rq3_dotplot.csv`, …) |
| `measures/` | DAX measures as TMDL scripts, one file per page |
| `pbip/` | Power BI project (text form of the report and of the semantic model) |
| `BankSim_dashboard.pbix` | The dashboard as built and presented |

## Three ways to open the dashboard

### A. Open the .pbix (quickest)
Open `BankSim_dashboard.pbix` in Power BI Desktop. The data are stored in the file, so the four pages appear at once.

The file was built on the author's machine: its queries point to `C:\Users\…\DA\…`, and its model still holds a few tables from earlier versions of the pages that no visual uses. To refresh it with your own run, use **Transform data → Data source settings → Change source** for each CSV, or use option B.

### B. Open the Power BI project (recommended to rebuild from your own run)
`pbip/BankSim.pbip` is the same report in text form (PBIR report + TMDL semantic model). Its model contains only the 13 tables the pages use, one relationship, and the measures of `measures/`. Every CSV path starts with the parameter `ProjectFolder`.

1. Run the pipeline (`python reproduce.py` at the repository root), so that `outputs/` and `powerbi/data/` exist.
2. Open `pbip/BankSim.pbip` with a recent Power BI Desktop. If your version asks for it, enable in *File → Options → Preview features*: **Power BI Project (.pbip) save option**, **Store semantic model using TMDL format** and **Store reports using enhanced metadata format (PBIR)**.
3. *Home → Transform data → Edit parameters* → set `ProjectFolder` to the folder of the cloned repository, **ending with a backslash**, for example `C:\Users\me\banksim-fraud-network\`.
4. *Home → Refresh*. Compare each page with its preview image.

`python powerbi/scripts/make_pbip.py` regenerates the semantic model from the CSV files and the measure files, copies the latest backgrounds into the report, and checks that every field used by a visual exists in the model. `reproduce.py` runs it for you.

### C. Build the report by hand
Follow the steps below. They give the exact positions and settings of the built dashboard, taken from its report definition.

---

## Building the report by hand

### 0. Before you start
- Run the pipeline (`python reproduce.py`), or at least the notebook and the four `make_*_assets.py` scripts.
- Power BI Desktop with the **TMDL view** (recent versions have it).
- *View → Themes → Browse for themes* → `powerbi/assets/theme_light.json`.

### 1. Load the data
*Home → Get data → Text/CSV*, one file at a time, then **Load**. Keep the file name as the table name.

| Table | File |
|---|---|
| `dataset_summary` | `outputs/tables/dataset_summary.csv` |
| `rq1_merchant_concentration` | `outputs/tables/rq1_merchant_concentration.csv` |
| `rq1_customer_concentration` | `outputs/tables/rq1_customer_concentration.csv` |
| `rq1_category_dash` | `powerbi/data/rq1_category_dash.csv` |
| `rq2_cards_dash`, `rq2_who_dash`, `rq2_groups_dash` | `powerbi/data/` |
| `rq3_cards_dash`, `rq3_dotplot`, `rq3_matrix_dash`, `rq3_tiestrength_dash` | `powerbi/data/` |
| `val_clean_dash`, `val_perm_dash` | `powerbi/data/` |

Then, in *Transform data* (Power Query):
- `val_perm_dash[gap_label]` and `rq2_who_dash[rank_label]`: data type **Text** (Power BI guesses a number).
- `rq1_merchant_concentration[category]` holds codes such as `es_health`. Turn them into the names used by the category table: *Advanced Editor*, add a step after the last one:

```
CategoryNames = [es_sportsandtoys = "Sports & Toys", es_health = "Health", es_wellnessandbeauty = "Wellness & Beauty",
    es_travel = "Travel", es_hotelservices = "Hotel Services", es_leisure = "Leisure", es_home = "Home", es_hyper = "Hyper",
    es_otherservices = "Other Services", es_tech = "Tech", es_barsandrestaurants = "Bars & Restaurants",
    es_fashion = "Fashion", es_transportation = "Transportation", es_food = "Food", es_contents = "Contents"],
#"Category names" = Table.TransformColumns(#"Changed Type",
    {{"category", each Record.FieldOrDefault(CategoryNames, _, _), type text}})
```
(add a comma after the previous step, and return `#"Category names"` after `in`).

### 2. Measures (TMDL view)
Open **TMDL view**, start a new tab, paste the whole content of one file, click **Apply**. Repeat for each file:

| File | Adds |
|---|---|
| `measures/rq1_measures.tmdl` | KPI and sub-line measures of the 6 RQ1 cards; Pareto, category and customer measures; the calculated column `rq1_category_dash[Category Name]` |
| `measures/rq2_measures.tmdl` | `RQ2 Big Links`, `RQ2 Big Ties`, `RQ2 Big Bridging`, `RQ2 Who Category Color` |
| `measures/rq3_measures.tmdl` | `RQ3 Big …` (4 cards), matrix cell and font colours, `RQ3 Dot Color`, `RQ3 Tie Dot Color` |
| `measures/validation_measures.tmdl` | `Val B Label`, `Val C Color` |

The big values of the cards on RQ2, RQ3 are text read from `*_cards_dash.csv`, so they change by themselves when the CSV changes.

### 3. Model
*Model view*: delete every relationship Power BI created by itself (it often links `merchant` or `category` columns). Create **one** relationship:

- `rq1_merchant_concentration[category]` (many) → `rq1_category_dash[Category Name]` (one), cross-filter **Single**.

It lets a click on a row of the RQ1 category table filter the Pareto chart. All other tables stay unrelated, so a click never changes a total.

**Sort by column** (select the column → *Column tools → Sort by column*):

| Table | Column | Sort by |
|---|---|---|
| `rq1_category_dash` | `category_label` | `sort_order` |
| `rq2_who_dash` | `rank_label` | `row_order` |
| `rq2_groups_dash` | `group` | `group_order` |
| `rq3_dotplot` | `cluster_nonfraud` | `cluster_order` |
| `rq3_matrix_dash` | `category_label` / `cluster_label` | `category_order` / `cluster_order` |
| `val_clean_dash` | `version` / `series` | `version_order` / `series_order` |
| `val_perm_dash` | `gap_label` | `gap_order` |

**Column formats** (*Column tools → Format*): percentage, 1 decimal for every `fraud_rate` column; `rq1_customer_concentration[pct_customers]` percentage, 0 decimals; `rq2_who_dash[tie_strength]` 1 decimal, `rq2_who_dash[bridge_score]` 2 decimals; `val_clean_dash[share]` percentage, 0 decimals.

### 4. Pages
Create four pages named RQ1, RQ2, RQ3, Validation. For each page, *Format page*:
- **Canvas settings**: Type Custom, width 1280, height as in the table at the top; Vertical alignment Top.
- **Canvas background**: Image = `powerbi/assets/bg_<page>.png` (`bg_rq1.png`, `bg_rq2.png`, `bg_rq3.png`, `bg_validation.png`), Image fit **Fill**, Transparency **0%**. (The images are exactly 2 × the canvas size, so Fill does not distort them.)
- *View → Page view → Fit to width*.

For every visual below: *Format → General → Effects → Background* **Off**, *Title* **Off**, so the background image shows through. Positions are *General → Properties → Size and position*.

**Cards.** Use the **Card** visual (not *Card (classic)*). Callout value: Segoe UI Semibold, 24 pt, colour `#101828` unless stated, horizontal alignment **Center**; *Label* Off; *Outline* Off. The small text under each card is in the background image on RQ2, RQ3; on RQ1 it is a second card with the `Sub …` measure, 9 pt, colour `#667085`.

### 5. Page RQ1

| Visual | X | Y | W | H | Fields and settings |
|---|---|---|---|---|---|
| Card | 37 | 120 | 179 | 50 | `KPI Transactions` |
| Card | 243 | 122 | 179 | 50 | `KPI Fraud Transactions` |
| Card | 448 | 122 | 179 | 50 | `KPI Fraud Rate` |
| Card | 653 | 122 | 179 | 50 | `KPI Customers` |
| Card | 858 | 122 | 179 | 50 | `KPI Merchants` |
| Card | 1063 | 122 | 179 | 50 | `KPI Fraud Merchants` |
| Card (sub-line) | 38 / 243 / 448 / 653 / 1063 | 172 | 179 | 28 | `Sub Transactions`, `Sub Fraud Transactions`, `Sub Fraud Rate`, `Sub Customers`, `Sub Fraud Merchants`; 9 pt, `#667085` |
| Card (sub-line) | 845 | 170 | 205 | 28 | `Sub Merchants Range`; 8 pt, `#667085` |
| A. Line and clustered column chart | 44 | 346 | 696 | 267 | see below |
| B. Table | 780 | 362 | 462 | 295 | see below |
| C. Image | 314 | 753 | 426 | 414 | `assets/img_rq1_h0.png`, Image fit **Fit** |
| D. Line chart | 780 | 787 | 456 | 298 | see below |

**A. Merchant Pareto.** X-axis `rq1_merchant_concentration[rank]` (rename *Fraud rank*); Column y-axis `Pareto Fraud Count` (*Fraud transactions*); Line y-axis, in this order: `Pareto Cum Fraud` (*Cumulative share of fraud*), `Pareto Cum Tx` (*Cumulative share of transactions*), `Pareto Fraud Milestone`. Tooltips: `merchant`, `category`, `tx`, `fraud_rate`. Sort by `Pareto Fraud Count`, descending.
- X-axis: type **Continuous**, range 0.5–50.5, title *Fraud rank* (8 pt). Y-axis range 0–2000, title *Fraud transactions* (8 pt). Secondary y-axis range 0–1, title *Cumulative share* (8 pt).
- Columns: colour → *fx* → Field value → `Pareto Bar Color` (top 5 dark red, others light red).
- Lines: `Pareto Cum Fraud` `#344054`, width 2; `Pareto Cum Tx` `#3B6FE0`, width 2, **dashed**; `Pareto Fraud Milestone` width 0 with markers on, size 7, `#344054`. Markers off for the other series.
- Data labels on, but only for `Pareto Fraud Milestone` (position Above, `#344054`, bold).
- Analytics → X-axis constant lines at 5 and 10: `#98A2B3`, transparency 40%, width 1, position Behind.

**B. Category table.** Columns: `rq1_category_dash[category_label]` (*Category (merchants)*), `Cat Share of Fraud` (*% of all fraud*), `Cat Fraud Rate` (*Fraud rate*), `Cat Share of Tx` (*% of transactions*). Sort by *Category (merchants)* ascending (the sort-by column puts the largest share of fraud first).
- Values 8 pt; column headers 8 pt, text wrap Off; grid row padding 0. Category column aligned left.
- Data bars (*Cell elements*): `% of all fraud`: positive bar `#F5B5B7`, minimum 0, maximum highest value, axis `#FFFFFF`; `Fraud rate`: same with maximum **1**. No bar on `% of transactions`.
- Column widths 124 / 96 / 92 / 97.

**D. Customer curve.** X-axis `rq1_customer_concentration[pct_customers]` (*Share of customers*); Y-axis `Cust Cum Fraud`, `Cust Cum Tx`, `Cust Fraud Milestone`.
- X-axis range 0–1, title *Share of customers (ranked by fraud count)* (8 pt). Y-axis on, range 0–1, 8 pt, gridlines `#EEF0F4`, title *Cumulative share* (8 pt).
- Lines: `Cust Cum Fraud` `#344054`, width 2; `Cust Cum Tx` `#3B6FE0`, width 2, dashed; `Cust Fraud Milestone` width 0, markers size 7 `#344054`. Data labels only for `Cust Fraud Milestone`, Above, 8 pt.

**Edit interactions.** Select the table B → *Format → Edit interactions* → on the Pareto chart choose **Filter**. Clicking "Leisure (2)" then leaves 2 columns (ranks 5 and 11); the two lines and the 59% / 75% labels stay.

### 6. Page RQ2

| Visual | X | Y | W | H | Fields and settings |
|---|---|---|---|---|---|
| Card | 38 | 122 | 384 | 46 | `RQ2 Big Links` |
| Card | 448 | 122 | 384 | 46 | `RQ2 Big Ties` |
| Card | 858 | 122 | 384 | 46 | `RQ2 Big Bridging` |
| A. Image | 44 | 293 | 618 | 498 | `assets/img_rq2_map.png` |
| B. Table | 700 | 320 | 536 | 400 | see below |
| C1. Scatter chart | 44 | 963 | 387 | 300 | filter `panel` = degree; Y-axis 0–20 |
| C2. Scatter chart | 447 | 963 | 387 | 300 | filter `panel` = w_degree; Y-axis 0–70 |
| C3. Scatter chart | 849 | 963 | 387 | 300 | filter `panel` = betweenness; Y-axis 0–0.6 |

**B. Who they are.** Columns from `rq2_who_dash`, in order: `rank_label` (*#*), `category_display` (*Category*), `links` (*Links*), `tie_strength` (*Tie strength*), `bridge_score` (*Bridge score*), `fraud_rate` (*Fraud rate*), all *Don't summarize*. Sort by *#* ascending (1 … 10, then "–" Bars & Restaurants). Values 10 pt; headers 10 pt; row padding 6; data bar on *Fraud rate*: `#F5B5B7`, minimum 0, maximum 1, axis `#FFFFFF`.

**C. Three dot plots** (build C1, then copy it twice). From `rq2_groups_dash`: Values `point_id` (*Don't summarize*; without it all dots merge into one), X-axis `x` (Sum), Y-axis `y` (Sum), Legend `group`, Tooltips `merchant`, `category_label`, `fraud_rate`. Visual-level filter `panel`.
- Marker colours: *No fraud* `#98A2B3`, *Has fraud* `#D92D20`; circles; marker size −20 (bubble size slider at its default small size).
- X-axis range 0.4–2.6, axis Off, title Off. Y-axis On (8 pt, `#98A2B3`), title Off, range as in the table. Gridlines On for C1 and C2, **Off** for C3 (the betweenness gridlines are drawn in the background under the median bars). Legend Off, data labels Off.
- The median bars, the "No fraud / Has fraud" labels and the bridge labels are in the background and are positioned for these exact plot areas: keep the positions, sizes and axis ranges.

**Edit interactions.** For each scatter and the table: set **None** on the other visuals of the page (the three scatters share one table).

### 7. Page RQ3

| Visual | X | Y | W | H | Fields and settings |
|---|---|---|---|---|---|
| Card | 38 | 122 | 282 | 50 | `RQ3 Big Communities` |
| Card | 346 | 122 | 282 | 50 | `RQ3 Big Fraud`, colour `#3B6FE0` |
| Card | 653 | 122 | 282 | 50 | `RQ3 Big Category` |
| Card | 960 | 122 | 282 | 50 | `RQ3 Big Ties`, colour `#3B6FE0` |
| A. Image | 44 | 348 | 516 | 389 | `assets/img_rq3_network.png` |
| B. Scatter chart | 616 | 323 | 620 | 330 | see below |
| D. Matrix | 44 | 879 | 706 | 459 | see below |
| E. Scatter chart | 790 | 879 | 446 | 420 | see below |

**B. Fraud rate by community.** From `rq3_dotplot`: Values `merchant`, X-axis `x_jitter` (Sum), Y-axis `fraud_rate` (Sum), Tooltips `category`, `tx`, `fraud` (*Category*, *Transactions*, *Fraud transactions*). Legend empty.
- Markers: colour → *fx* → Field value → `RQ3 Dot Color` (Low grey, Mild light purple, High-A purple, High-B dark purple, outside the network light grey); circles, marker size −20.
- X-axis range **0.5–5.45**, Off. Y-axis range **−0.1 to 1**, 8 pt, title Off, gridlines On. Legend Off.

**D. Category × community.** From `rq3_matrix_dash`: Rows `category_label` (*Category*), Columns `cluster_label`, Values `n_merchants` (Sum). Sort rows by *Category* ascending.
- Cell elements: background colour → *fx* → Field value → `RQ3 Matrix Cell Color`; font colour → `RQ3 Matrix Font Color`. Values 9 pt, centred; column headers 10 pt, centred; row headers 10 pt, left.
- Row and column subtotals **On** (as built); horizontal and vertical gridlines on, weight 1.

**E. Tie strength by community.** From `rq3_tiestrength_dash`: Values `merchant`, X-axis `x` (Sum), Y-axis `w_degree` (Sum), Tooltips `category_label`, `w_degree`, `fraud_rate`.
- Markers: colour → *fx* → Field value → `RQ3 Tie Dot Color` (red = has fraud, grey = none); marker size −20.
- X-axis range 0.4–4.6, Off. Y-axis range 0–70, title Off, **gridlines Off** (drawn in the background under the median bars).

**Edit interactions.** Set **None** between B, D and E.

### 8. Page Validation

| Visual | X | Y | W | H | Fields and settings |
|---|---|---|---|---|---|
| B. Clustered bar chart | 41 | 677 | 536 | 336 | see below |
| C. Clustered column chart | 620 | 645 | 616 | 316 | see below |

Panels A (robustness table) and D (limitations) are part of the background.

**B. The clean community in four versions.** From `val_clean_dash`: Y-axis `version`, X-axis `share` (Sum), Legend `series`. Sort by `version` ascending.
- Colours: *Clean community* `#98A2B3`, *All other communities* `#D92D20`.
- X-axis range 0–1.3 (room for the labels), axis Off. Y-axis On, label colour `#101828`.
- Data labels On; *Values → Value* = measure `Val B Label` ("1 of 17 (6%)"); position Outside end. Legend On, position Top.

**C. Real result vs shuffles.** From `val_perm_dash`: X-axis `gap_label`, Y-axis `count` (Sum). Sort by `gap_label` ascending.
- Columns: colour → *fx* → Field value → `Val C Color` (the real gap in red).
- X-axis type Categorical, title Off. Y-axis range 0–7000, display units **None**, title Off, gridlines On. Data labels display units None.
- The red "Real gap" marker is in the background, above the last column.

**Edit interactions.** Set **None** between B and C.

### 9. Check against the previews

| Page | Check |
|---|---|
| RQ1 | Cards 594,643 · 7,200 · 1.21% · 4,112 · 50 · 30; Pareto labels 59% (rank 5) and 75% (rank 10); table row "Leisure (2)": 6.6% · 95.0% · 0.08% |
| RQ2 | Cards No evidence · Hint only · No evidence; table row 1 "Transportation (bridge)" 19 · 19.8 · 0.48 · 0.0%; 19 grey and 25 red dots per plot |
| RQ3 | Cards 4 · Differ · Partly · By community; 50 dots in B; in E, Low 17 dots (1 red), Mild 9 (6 red), High-A and High-B 9 red each |
| Validation | Bars 1 of 17 / 1 of 18 / 1 of 16 / 1 of 16 against 24 of 27 / 29 of 32 / 21 of 25 / 24 of 28; 8 columns, the last (83) red |

If a median bar or a label in the background does not sit on the dots, a visual has moved or its axis range differs: check its position and axis range against the tables above.

## After changing the analysis
Rerun `python reproduce.py`. Then, in Power BI: replace the four page backgrounds and the three network images with the new files (or, with the PBIP, simply reopen it: `make_pbip.py` has already copied them), and *Refresh*.
