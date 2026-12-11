# Is Bigger Always Better?
**Predicting concert revenue and sellout risk through historical box office data**

**Nezi' Le Chinchilla | University of San Diego | Fall 2026**  

BUAN / ECON 381, Dr. Levkoff  

Accountancy & Business Analytics | Knauss School of Business

How can concert promoters leverage historical box office performance to inform venue selection, forecast concert revenue, and assess sellout risk 90 days before an event?

- **Interactive activity:** `index.html` (one file; opens offline)
- **Live site:** _to be added after publication_

## Project motivation

My interest in the music industry comes from the mix of creative expression and business decision-making. As a student majoring in Accountancy and Business Analytics, I wanted to apply what I have learned in both fields to an industry I genuinely enjoy, while developing my skills in predictive modeling and financial forecasting.

Through this project, I wanted to better understand the relationship between artists, the venues they perform at, and the fans they attract. I was particularly interested in how historical concert data could help venues determine which artists to book, when to schedule performances, and how to make better use of their available capacity.

What I love about the music industry is that its success relies on people with very different areas of expertise. Artists are passionate about creating and sharing music, while venue operators and promoters work behind the scenes to bring those experiences to life. I want to use my background to help both artists and venues benefit financially from what they do best.

I am also interested in innovation within the music industry. As technology, consumer preferences, and listening habits change, I want to explore how businesses can adapt to new trends and challenge traditional ways of operating. I hope to use my analytical skills not only to understand past performance but also to recognize new opportunities and contribute to how the industry evolves.

## Project overview
This interactive predictive analytics experience places the reader in the role of a concert promoter evaluating historical box office evidence. The two tasks forecast gross concert revenue and assess the likelihood of a reported sellout. The dashboard combines statistical explanations, interactive model comparisons and business interpretation. It supports decision-making rather than identifying an optimal venue or estimating profit.

## Data
| | |
|---|---|
| Original | `2024_2025_MasterDocument.csv`, 7,776 rows x 14 columns |
| Source | [tour-data-capstone](https://github.com/cheeseinvert/tour-data-capstone), commit `64d7b1b`, which names [Touring Data](https://www.patreon.com/c/touringdata) as its source |
| Downloaded | 2026-12-09 |
| Final | `data/concert_data.csv`, 714 single shows x 16 columns, no missing values |
| Targets | `revenue` (regression); `sold_out`, reported at 100% of reported capacity (classification) |

All historical predictors use only reports that ended at least 90 days before the show. `venue_size` is the **venue's** historical maximum capacity (any artist), not the artist's and not the capacity of a proposed show. Full definitions and cleaning decisions are in [`codebook.md`](codebook.md).

**Redistribution permission has not been established.** The source repository has no license file. `raw/` is excluded by `.gitignore` until permission is confirmed. This safeguard does not cover the cleaned CSV or the observations embedded in `index.html`; confirm redistribution rights for all data before public deployment. The student reports instructor approval of the concert dataset; the original approval record remains to be located.

## Repository layout
```text
index.html               interactive activity
codebook.md              provenance, variables, cleaning, limitations
data_cleaning.py         original data to final 714 rows
data_reconciliation.md   rebuild and replication checks
prompt-log.md            AI prompt history
requirements.txt         Python packages
raw/                     original and intermediate source files (see permission note)
data/                    concert_data.csv, partition_indices.csv
scripts/                 replication.py, replication.R, partition.js, finalv_python.ipynb
finalv_python_results/   Python outputs
finalv_R_results/        R outputs and validation_results.csv
validation/              Python versus HTML baseline comparisons
```

## Running the scripts
Run every command **from the repository root**; the scripts use paths relative to the current folder.

**Replication overwrites the saved results** in `finalv_python_results/` and `finalv_R_results/`. To keep the committed evidence untouched, run in a copy of the repository, or restore it afterwards with `git checkout -- finalv_python_results finalv_R_results`.

### 1. Setup
Verified with Python 3.13.18 and R 4.3.3 on Linux.
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```
The R script uses base R only.

### 2. Rebuild the dataset (needs `raw/`)
```bash
python data_cleaning.py --compare data/concert_data.csv
```
Expected: `identical including row order: True` and `byte-identical: True`. It writes only to `out/`: the rebuilt CSV, step counts and every excluded US row with its reason.

### 3. Python replication
```bash
python scripts/replication.py
```
Expected last line: `Completed 129 configurations and 19 selections.` followed by a note on the method.

### 4. R replication and comparison (after Python)
```bash
Rscript scripts/replication.R
```
In RStudio, set the working directory to the repository root, then `source("scripts/replication.R")`.
Expected: `All R/Python comparisons passed: TRUE`.

### 5. Partition (optional, needs Node.js)
```bash
node scripts/partition.js
```
Prints the seed-10 split of the 714 rows. The saved assignments are in `data/partition_indices.csv`.

### Google Colab notebook
`scripts/finalv_python.ipynb` holds the Python replication plus a first cell that mounts Google Drive and changes to `/content/drive/My Drive/BUAN 381 Final Project`. Edit that path to the folder holding your copy of this repository. The notebook is saved without outputs.

## Method
Seed 10; 500 training and 214 holdout rows; five folds of 100. Seven regression and four classification models; 129 tuning configurations, 19 selections. Regression is selected by CV RMSE; classification by CV accuracy at a 0.50 threshold.

### Model candidates and tuning

- Regression: linear, quadratic, cubic and quartic polynomial regression, natural cubic spline, multiple linear regression and K-nearest neighbors (KNN).
- Classification: linear probability, logit, probit and CART classification tree.
- Tuning: Ridge and Lasso for applicable parametric models, spline knot count, KNN neighbor count and tree depth. The intercept is not penalized. Preprocessing is fitted within the training partition or fold. Holdout performance is reported after selection, not used to select models.

## Key findings

Default seed-10 results from the saved Python replication outputs:

| Regression model | CV RMSE (USD) | Holdout RMSE (USD) |
|---|---:|---:|
| Linear | 1,339,575 | 1,052,149 |
| Quadratic | 1,281,489 | 986,014 |
| Cubic | 1,209,955 | 969,119 |
| Quartic | 1,159,770 | 928,319 |
| Natural spline | 1,247,393 | 981,688 |
| Multiple linear | 1,255,530 | 882,966 |
| KNN | 1,087,471 | 722,024 |

KNN has the lowest baseline CV RMSE and retains five neighbors after tuning. Its CV RMSE is approximately 18.8% lower than simple linear regression.

| Baseline classification model | CV accuracy | CV AUC | Holdout accuracy | Holdout AUC |
|---|---:|---:|---:|---:|
| Linear probability | 63.2% | 0.6403 | 65.42% | 0.6604 |
| Logit | 63.8% | 0.6448 | 66.36% | 0.6641 |
| Probit | 63.2% | 0.6448 | 66.36% | 0.6644 |
| Classification tree | 62.8% | 0.6149 | 69.16% | 0.6496 |

Logit leads baseline CV accuracy; probit narrowly leads baseline pooled CV AUC before rounding. The tree's higher holdout accuracy does not justify selecting it retrospectively. Four tuned configurations tie at 65.2% CV accuracy and each achieves 64.49% holdout accuracy, equal to the holdout majority-class benchmark. These results indicate limited classification usefulness at the default threshold.

## Business implications

Historical venue capacity provides useful context for gross revenue forecasts, but larger venues do not guarantee higher profits or sellouts. Promoters can use revenue estimates as one input to budgeting and scenario planning, while recognizing substantial prediction error. Sellout scores should supplement, not replace, market research and artist-specific demand indicators. The data do not support causal conclusions, optimal venue selection or profitability estimates without additional cost and demand information.

## Validation
R versus Python, in `finalv_R_results/validation_results.csv`:

| Category | Passed | Failed |
|---|---|---|
| Baseline coefficients | 75 | 0 |
| Baseline metrics | 45 | 0 |
| Selected hyperparameter fields | 133 | 0 |
| Tuning coefficient fields | 2,010 | 0 |
| Tuning metric fields | 903 | 0 |
| **Total** | **3,166** | **0** |

Two numbers match when they agree to three significant digits, or differ by no more than 1e-8. A rerun on 2026-12-09 (Linux, versions above) again passed all 3,166.

Python versus HTML, in `validation/`: 75 baseline coefficients and 45 baseline metrics, all marked passed.

## Outstanding checks and limitations
**Not completed**
- **HTML tuning reconciliation.** The page's tuning configurations have not all been compared with the scripts. Only the baseline values above are covered.
- **Cross-validation aggregation.** The written project instructions say to average the K fold errors. The scripts compute each measure once from the pooled out-of-fold predictions.
  - Accuracy: the same as the fold average with five folds of 100.
  - RMSE: pooled RMSE equals the square root of the mean fold MSE for equal folds (the page cites this as the course lab's definition), but generally not the mean of the fold RMSEs.
  - AUC: pooled AUC is not the mean fold AUC.
  - Unequal folds, possible with other settings on the page, can also differ.
  - Whether this satisfies the instructor's requirement is unconfirmed, and its effect on selections has not been tested.

**Limitations**
- The split is random, not chronological: 188 of 214 holdout shows are by artists also in training. Performance may overstate generalization to future shows or new artists.
- How Touring Data collects the figures, and when each was published, is unknown. The 90-day rule therefore cannot guarantee a report was available at the cutoff.
- Only shows with both artist and venue history are kept, and reported box office data may favor successful shows.
- Genre is Unknown for 230 of 714 rows.
- Revenue is gross, not profit. Results are associations, not causal effects.

## AI-assisted development
Claude, ChatGPT and Gemini supported project planning, data preparation, implementation, explanation drafting and quality assurance. The student made project and modeling decisions and executed the Python and R replication workflows. See [`prompt-log.md`](prompt-log.md) for the consolidated record, including distinctions between verbatim prompts and summarized entries. AI-assisted checks are not a substitute for the outstanding acceptance tests listed above.

## References and acknowledgments
- [Touring Data](https://www.patreon.com/c/touringdata), upstream box office source.
- [tour-data-capstone](https://github.com/cheeseinvert/tour-data-capstone), source repository.
- Dr. Levkoff, BUAN / ECON 381 project instructions and course demonstrations.
