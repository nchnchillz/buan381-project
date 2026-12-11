# Codebook: Is Bigger Always Better?
Predicting concert revenue and sellout risk 90 days before an event (BUAN / ECON 381).

Labels used below: **[Verified]** checked against the files; **[Assumption]** a choice or interpretation; **[Unknown]** not established.

## 1. Provenance
| Item | Value |
|---|---|
| Original filename | `2024_2025_MasterDocument.csv` |
| Obtained from | https://github.com/cheeseinvert/tour-data-capstone/blob/main/data/2024_2025_MasterDocument.csv (commit 64d7b1b9541bc89a676ae2decc3d27c58ecb9e98, dated 2026-01-14) |
| Publisher named by that repository | Touring Data, https://www.patreon.com/c/touringdata |
| Download date | 2026-12-09 |
| SHA-256 | 49a1bcf9bc8260ad0a69c137cd9bdd28fbef426140151d579ea5674a057b4f48 |
| Dimensions | 7,776 rows x 14 columns (3 columns are empty) |
| Intermediate file read by the project cleaning | `us_only_with_states.csv`, same repository, 4,666 x 20, SHA-256 cd28744fe1b73dd0437371aca71f8d0ba415b7469456668b5eea3b63fd8b48b1 |
| Final file | `data/concert_data.csv`, 714 x 16 |

- **[Verified]** The intermediate file can be rebuilt from the master file and the repository's two lookup files.
- **[Verified]** Unit of observation in the source: one box office report for an artist at a venue. A report covers one show or a run of several (`Shows`), with first date `Event Date` and last date `Event Date.1`.
- **[Verified]** Unit of observation in the final file: one single-show report.
- **[Verified]** The repository states it added `State` (Google lookup) and `Genre` (Spotify lookup).
- **[Unknown]** How Touring Data collects, estimates or checks revenue, tickets and capacity, and when each figure was published.
- **[Unknown]** Permission to republish. The repository has no license file.
- Dataset approval: the project owner stated on 2026-12-09 that the dataset is approved. The approver is not recorded.
- The repository README describes the data as Ticketmaster data for the US and Canada. The file also contains other countries (for example France and Mexico), so that description is incomplete.

## 2. Source columns (master file)
| Column | Type | Meaning (inferred from name and values) |
|---|---|---|
| Event Date, Event Date.1 | text, MM/DD/YYYY | First and last show date of the report |
| Shows | integer | Number of shows in the report |
| Artist, Venue, City, Country | text | Names |
| Revenue (USD) | integer | Gross revenue, US dollars as labelled |
| Tickets Sold, Capacity | integer | Reported totals for the report |
| % | text | Tickets sold as a percent of capacity |
| Unnamed: 11-13 | empty | Dropped |

## 3. Final variables (714 rows, no missing values)
| Variable | Type | Unit | Role | Definition |
|---|---|---|---|---|
| date | date | YYYY-MM-DD | Identifier | Show date |
| artist, venue, city, state | text | | Identifier | The show |
| cutoff_date | date | | Audit | date minus 90 days |
| artist_history_end | date | | Audit | Latest end date among artist reports used |
| venue_history_end | date | | Audit | Latest end date among venue reports used |
| revenue | integer | USD | **Regression target** | Gross reported revenue of the show |
| sold_out | 0/1 | | **Classification target** | 1 if reported at 100% of reported capacity |
| venue_size | integer | seats/people | Predictor | Largest capacity at this venue's earlier single shows (any artist) |
| artist_price | number, 2 dp | USD per ticket | Predictor | Pooled revenue / pooled tickets over the artist's earlier US reports |
| artist_sellout_rate | number, 4 dp | share 0-1 | Predictor | Share of those reports at 100% of capacity (counts reports, not shows) |
| genre | category | | Predictor | Grouped genre (section 6) |
| region | category | | Predictor | US Census region of the state; DC counted as South |
| weekend | category | | Predictor | `Fri/Sat` or `Sun-Thu` |

Identifiers and audit columns are not model inputs.

### Summary
| Variable | Mean | Median | Min | Max |
|---|---|---|---|---|
| revenue | 1,495,900 | 942,519 | 16,500 | 23,315,155 |
| venue_size | 14,984 | 14,124 | 550 | 66,848 |
| artist_price | 111.73 | 99.03 | 22.00 | 378.92 |
| artist_sellout_rate | 0.671 | 0.875 | 0 | 1 |

sold_out: 464 yes (65.0%), 250 no. Dates 2024-04-26 to 2025-11-09. 148 artists, 246 venue names.
genre: Unknown 230, Country/Folk 135, Other 114, Rock 104, Hip-hop/R&B 65, Latin 47, Pop 19.
region: South 247, West 208, Northeast 144, Midwest 115. weekend: Sun-Thu 382, Fri/Sat 332.

## 4. Cleaning, in order (`data_cleaning.py`)
**Stage A, repeating the source repository's preparation**

| Step | Rows |
|---|---|
| Master file | 7,776 |
| Drop empty columns; change year 3025 to 2025; parse dates (unreadable dates become missing); convert %; add derived columns; drop exact duplicates | 7,774 |
| Add State and Genre; keep United States | 4,667 |
| Drop one row with no mapped state | 4,666 |

**Stage B, project cleaning**

| Step | Removed | Rows |
|---|---|---|
| US file | | 4,666 |
| Trim and collapse spaces in artist, venue, city; one spelling for capitals-only variants (HAIM, ILLENIUM, Kiss of Life); correct Sam Hunt date | 0 | 4,666 |
| Drop repeats of date, artist, venue, city (first kept) | 5 | 4,661 |
| Drop non-concerts | 444 | 4,217 |
| Drop two Kenny Chesney Sphere reports | 2 | 4,215 |
| Drop average ticket price under $10 | 5 | 4,210 |
| Multi-show reports (used as artist history, never as an observation) | 557 | |
| Single shows with no artist history by the cutoff | 1,373 | |
| Single shows with no venue history by the cutoff | 285 | |
| Single shows with neither | 1,281 | |
| **Final** | | **714** |

Running the script writes every excluded US row and its reason to `out/excluded_rows.csv`.

### Repeats (5 rows)
Four Mannheim Steamroller pairs and one Monster Jam pair. **The figures differ within each pair**, so they are not exact duplicates and may be separate performances on one day **[Assumption]**. A test run that kept all five produced the same 714 rows.

### Non-concerts
Removed by genre tag (comedy, musicals), a name pattern and a hand-written name list (136 names): comedy, sports, gymnastics, stage and family shows, award shows, festivals. **[Assumption]** The list was made by reading names and may miss events or remove a borderline one.

### Corrections
- **Sam Hunt, Tampa.** The source dates both Tampa and Hollywood 2025-05-31. The Tampa venue announced Friday 2025-05-30 (https://casino.hardrock.com/tampa/newsroom/2025/02/sam-hunt). Tampa was changed to 05-30. Revenue and tickets were not independently checked.
- **Kenny Chesney, Sphere,** 2025-05-22 and 2025-06-14. Identical revenue ($3,781,395) and tickets (16,250). No per-show figures were found to check them. A published residency total (https://touringdata.org/category/box-office/: $52.6M, 239,070 tickets, 15 shows) differs from the sum of the 15 source rows ($52,952,618; 239,557). Both rows were removed, including from history. Other Sphere rows remain. **[Unknown]** Which, if either, is correct.

### Missing and inconsistent values
- Final file: no missing values.
- Missing genre becomes `Unknown`.
- Two multi-show reports have unreadable end dates in the master file (J-HOPE `04/06/20/25`, Zach Bryan `04/36/2024`). Their end date stays missing, so they are never used as history.
- Price filter removed four very small shows (about $9 a ticket) and one Glass Animals row whose revenue equals its ticket count (8,806).

## 5. Multi-artist performances
Co-headline names (for example `Billy Joel & Sting`) are treated as their own artist: they do not share history with the solo names. Tours with changing line-ups (`Winter Jam`) are kept under the tour name, so their history may describe different performers.

## 6. Genre rules
The source genre is the first tag returned for the artist. Groups, first match wins:
1. Latin: latin, reggaeton, mariachi, banda, bachata, corrido, sierre, ranchera, salsa, norte, cumbia, español, mexican, tango, bolero, urbano
2. Country/Folk: country, bluegrass, newgrass, americana, folk, red dirt
3. Hip-hop/R&B: rap, hip hop, r&b, soul, new jack, drill, phonk, trap soul, afro
4. Rock: rock, metal, punk, grunge, emo, jam band, shoegaze, indie
5. Pop: pop, boy band
6. Other: any other tag. Unknown: no tag.

No manual genre corrections were made. Questionable results: Mariah Carey and Kelly Clarkson are `Other` (tag "christmas"); Winter Jam is `Hip-hop/R&B` (tag "phonk"); Black Coffee is `Hip-hop/R&B` ("afro house"); Morrissey is `Pop` ("britpop"); Foreigner is `Other` ("aor").

## 7. Targets
- `revenue`: gross, not profit; not adjusted for inflation.
- `sold_out = 1` when Tickets Sold >= Capacity. In the 714 rows none exceeds capacity, so this means reported at 100% of reported capacity. It does not prove that demand exceeded supply.

## 8. Historical predictors, 90-day cutoff and leakage
- cutoff = show date - 90 days.
- A report counts as history only if its **last** show date is on or before the cutoff.
- Artist history: same artist name, any US venue, single or multi-show.
- Venue history: same venue and city, single shows only, any artist.
- History is taken from the cleaned rows, so excluded rows contribute nothing.
- A show without both histories is dropped.
- The script asserts that both history end dates are on or before the cutoff for every row.
- Excluded as inputs: this show's tickets sold, percent sold, capacity and average price.

**Limits of the leakage protection**
- **[Unknown]** Publication dates are not available. A show finished before the cutoff may not yet have been reported.
- Genre tags and state lookups were gathered after the events **[Assumption: they would have been much the same at booking time]**.

## 9. Venue capacity: three different things
| Concept | In the data? |
|---|---|
| The **venue's** historical maximum capacity (`venue_size`) | Yes, this is the predictor |
| The **artist's** historical maximum capacity | No, not constructed |
| The capacity of the **proposed** show (configuration to be booked) | No, not a model input |

Descriptive check on 713 rows that match the source on date (all but the corrected Sam Hunt row): the show's reported capacity had a median of 85% of `venue_size`; 36% were within 10% of it; correlation 0.92. `venue_size` is therefore related to, but not the same as, the capacity actually offered. Results do not show what would happen to revenue or sellout risk if a promoter changed the capacity of a given venue.

## 10. Data quality concerns and limitations
- **Selection:** 714 of 4,210 cleaned reports have the required history. They favour artists and venues that report often.
- **Reporting:** box office reporting is likely to over-represent successful shows **[Assumption]**; 65% are sold out.
- **Capacity** may be set after sales, which would inflate sellouts **[Unknown]**.
- **Genre** is Unknown for 230 of 714 rows (32%).
- **Validation design:** the split is random, not chronological. 188 of 214 holdout rows are by an artist also in the training rows, every holdout show is dated before the latest training show, and 10 holdout rows have inputs identical to a training row. Holdout error probably understates the error for future shows or new artists.
- **Short history window:** the file starts in January 2024.
- Relationships are associations, not causal effects.

## 11. Reproducing
From the repository root: `python data_cleaning.py --compare data/concert_data.csv`
Run with Python 3.13.18, pandas 3.0.5, numpy 2.5.3. Other versions were not tested.
