# Data cleaning reconciliation (2026-12-09)

## Result
**The cleaning script reproduces the project's final dataset exactly: the rebuilt file is byte-identical to `data/concert_data.csv`.**
SHA-256: 29d76d8268889d21fc0221c9abb57520063ed85e43c555ca59afe8b82d5c0d18

| Check | Result |
|---|---|
| Rows x columns | 714 x 16 in both |
| Column names and order | Same |
| Row identities (date, artist, venue, city) | 0 only in one file; 0 duplicates |
| Values in the other 12 columns | 0 differences |
| Missing values | 0 in both |
| Row order | Same |
| Data embedded in `index.html` vs `data/concert_data.csv` | Same 714 x 16 values |
| `data/partition_indices.csv` vs `scripts/partition.js`, seed 10 | Same (500 train, 214 holdout, 5 folds) |
| Rebuilt US file vs repository's `us_only_with_states.csv` | Same |
| `finalv_R_results/validation_results.csv` | 3,166 rows, all marked passed |

Both replication scripts were also rerun on a copy (Python 3.13.18, R 4.3.3): 129 configurations, 19 selections and 3,166 of 3,166 comparisons passed. Regenerated numbers differ from the saved ones only at floating-point level (largest relative difference below 1e-10); 24 rows of the validation file sort in a different order.

Row counts by step are in `codebook.md` section 4. Running the script writes them to `out/row_counts.csv`.

## Open items
- HTML tuning reconciliation: not completed.
- Cross-validation aggregation against the instructor's requirement: unconfirmed (see README).
- Redistribution permission: not established.
- Touring Data's collection method and publication dates: unknown.

## Resolved since the first review
- The page now says "the venue's historical maximum capacity".
- The data card now names both the original file and the project input file.
- The page now states the artist overlap and non-chronological split.
