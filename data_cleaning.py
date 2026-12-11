#!/usr/bin/env python3
"""Rebuild the final 714-row concert dataset from the original source files.

Usage (from the folder that holds raw/):
    python data_cleaning.py [--compare path/to/data/concert_data.csv]

Reads  raw/2024_2025_MasterDocument.csv, raw/city_state_mapping.json,
       raw/artist_genre_mapping.json, raw/us_only_with_states.csv
Writes out/concert_data_rebuilt.csv, out/row_counts.csv, out/excluded_rows.csv
Never writes to raw/ or to the file passed to --compare.

Stage A repeats the source repository's own preparation (cheeseinvert/tour-data-capstone,
prompt_V.ipynb, commit 64d7b1b) and checks it against the repository's US file.
Stage B is the project's cleaning, with the same logic as the script that built the data.
"""
import argparse, hashlib, io, json, re, sys
from pathlib import Path
import pandas as pd

LAG_DAYS = 90
ap = argparse.ArgumentParser()
ap.add_argument("--compare", help="existing cleaned CSV to reconcile against (read only)")
args = ap.parse_args()
RAW, OUT = Path("raw"), Path("out"); OUT.mkdir(exist_ok=True)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
EXPECTED = {
    "2024_2025_MasterDocument.csv": "49a1bcf9bc8260ad0a69c137cd9bdd28fbef426140151d579ea5674a057b4f48",
    "us_only_with_states.csv": "cd28744fe1b73dd0437371aca71f8d0ba415b7469456668b5eea3b63fd8b48b1",
}
for name, h in EXPECTED.items():
    assert sha(RAW / name) == h, f"{name} differs from the file used in the project"

counts, excluded = [], []
def log(stage, step, frame):
    removed = counts[-1][2] - len(frame) if counts else 0
    counts.append((stage, step, len(frame), removed))
    print(f"[{stage}] {step}: {len(frame)} rows (removed {removed})")
def drop(frame, mask, reason):
    """Record the rows in mask as excluded and return the rest."""
    excluded.append(frame[mask].assign(exclusion_reason=reason))
    return frame[~mask]

# ---------------- Stage A: source repository's preparation ----------------
m = pd.read_csv(RAW / "2024_2025_MasterDocument.csv")
log("A", "original master file", m)
m.columns = m.columns.str.strip()
m = m.drop(columns=[c for c in m.columns if c.startswith("Unnamed:")])   # 3 empty columns
for c in ["Event Date", "Event Date.1"]:
    m[c] = m[c].str.strip().str.replace("/3025", "/2025")                # year typo
    m[c] = pd.to_datetime(m[c], format="%m/%d/%Y", errors="coerce")      # bad dates become missing
m["%"] = m["%"].str.rstrip("%").astype(float) / 100
m["Year-Month"] = m["Event Date"].dt.to_period("M")
m["Month"] = m["Event Date"].dt.month
m["Year"] = m["Event Date"].dt.year
m["DayOfWeek"] = m["Event Date"].dt.day_name()
m = m.drop_duplicates(); log("A", "drop exact duplicate rows", m)
m["Avg Ticket Price"] = m["Revenue (USD)"] / m["Tickets Sold"]
m["Capacity Utilization (%)"] = (m["Tickets Sold"] / m["Capacity"] * 100).round(2)
states = json.loads((RAW / "city_state_mapping.json").read_text())
genres = json.loads((RAW / "artist_genre_mapping.json").read_text())
us = m["Country"] == "United States"
m["State"] = m["City"].where(us).map(states)
m["Genre"] = m["Artist"].map(lambda a: (genres.get(a) or [None])[0])
m["All Genres"] = m["Artist"].map(lambda a: ", ".join(genres[a][:3]) if genres.get(a) else None)
m = m[m["Country"] == "United States"]; log("A", "keep United States", m)
m = m[m["State"].notna()]; log("A", "keep rows with a mapped state", m)

rebuilt_us = pd.read_csv(io.StringIO(m.to_csv(index=False)))
source_us = pd.read_csv(RAW / "us_only_with_states.csv")
pd.testing.assert_frame_equal(rebuilt_us, source_us, check_exact=False, rtol=1e-12)
print("[A] rebuilt US file matches raw/us_only_with_states.csv")

# ---------------- Stage B: project cleaning ----------------
d = pd.read_csv(RAW / "us_only_with_states.csv", parse_dates=["Event Date", "Event Date.1"])
log("B", "US file used by the project", d)

for c in ["Artist", "Venue", "City"]:
    d[c] = d[c].str.split().str.join(" ")                                # trim, collapse spaces
spelling = d.groupby(d["Artist"].str.casefold())["Artist"].agg(lambda s: s.mode().iloc[0])
d["Artist"] = d["Artist"].str.casefold().map(spelling)                    # capitals-only variants

# Correction: Sam Hunt, Tampa, source 2025-05-31, venue announcement 2025-05-30
# https://casino.hardrock.com/tampa/newsroom/2025/02/sam-hunt
fix = (d["Artist"] == "Sam Hunt") & (d["City"] == "Tampa") & (d["Event Date"] == "2025-05-31")
assert fix.sum() == 1
d.loc[fix, ["Event Date", "Event Date.1"]] = pd.Timestamp("2025-05-30")
log("B", "standardise names; correct Sam Hunt Tampa date", d)

# Same date, artist, venue and city. The first is kept. NOTE: the figures differ within each pair.
d = drop(d, d.duplicated(["Event Date", "Artist", "Venue", "City"]), "same date, artist, venue, city")
log("B", "drop repeats of date, artist, venue, city", d)

# Not single headline concerts: comedy, sports, gymnastics, stage and TV shows, festivals
NOT_NAMES = (r"Wrestling|Monster Jam|Copa Am|Disney|Cirque|Seinfeld|Gabriel Iglesias|Nate Bargatze|Matt Rife|WWE|UFC|MMA|"
             r"Fighting|Boxing|Festival|Fest\b|Gold Over America|Combat Club|Dancing With The Stars|Theresa Caputo|"
             r"Christine Morency|All Good Now")
# Exact names found by reading the artist list
NOT_EXACT = {n.casefold() for n in """Andrew Schulz|Anthony Jeselnik|Bert Kreischer|Bob The Drag Queen|Brett Goldstein|Chonda Pierce|Dave Chappelle|Eddie B.|George Lopez|Hasan Minhaj|Jay Leno|Jeff Arcuri|Jeff Dunham|Jim Gaffigan|Jim Jefferies|Jo Koy|Jordan B. Peterson|Kathleen Madigan|Katt Williams|Kevin Hart|Leanne Morgan|Lewis Black|Mike Hanford|Rodney Carrington|Ron White|Sebastian Maniscalco|Shane Gillis|Taylor Tomlinson|Tim Dillon|Tim Hawkins|Tina Fey|Tom Segura|Tony Hinchcliffe|Trevor Noah|Unteachables Comedy|The Unteachables|Wanda Sykes|Zakir Khan|Vir Das|Reggie Watts|New Years Eve Comedy Jam|Barcelona vs. Manchester City|CBS Sports Classic|CONCACAF Nations League Finals|CONCACAF Nations League Semifinals|Rocket League Championships|Professional Bull Riders|The Harlem Globetrotters|Jake Paul|Xtreme International Ice Racing|Hot Wheels Monster Trucks Live|Hot Wheels Monster Trucks Live Glow Party|Fort Worth Stock Show & Rodeo|Baby Shark Live!|Beetlejuice - The Musical|& Juliet|A Christmas Carol|Daniel Tiger's Neighborhood|Hamilton|Mamma Mia|Jurassic World Live|Paw Patrol Live!|Ringling Bros. and Barnum & Bailey Circus|Les Ballets Trockadero De Monte Carlo|State Ballet Theatre of Ukraine|RuPaul's Drag Race|Shin Lim|Reza|Mutts Gone Nuts|Radio City Christmas Spectacular|Netflix Tudum|CMA Awards|Billboard Latin Music Awards|Nashville Songwriter Awards|103.5 KISS Jingle Ball|106.1 KISS FM's Jingle Ball|96.1 The Beat's Jingle Ball|Hot 99.5 Jingle Ball|Z100 Jingle Ball|Knotfest Iowa|HFStival|KCON|Hot 97 Summer Jam|Hot 107.9 Birthday Bash|All Things Go|Wobbleland|IHeartRadio ALTer EGO|We Can Survive""".split("|")}
genre = d["Genre"].fillna("")
not_concert = (genre.isin(["comedy", "musicals"]) | d["Artist"].str.contains(NOT_NAMES, case=False)
               | d["Artist"].str.casefold().isin(NOT_EXACT))
d = drop(d, not_concert, "not a concert (comedy, sport, stage, family, awards, festival)")
log("B", "drop non-concerts", d)

# Two Kenny Chesney Sphere reports (2025-05-22, 2025-06-14) with identical revenue and tickets.
# Neither could be verified, so both are removed, also from all history.
bad = (d["Artist"] == "Kenny Chesney") & (d["Venue"] == "Sphere") & (d["Revenue (USD)"] == 3781395)
assert bad.sum() == 2
d = drop(d, bad, "unverified Kenny Chesney Sphere report")
log("B", "drop unverified Chesney reports", d)

d = drop(d, d["Revenue (USD)"] / d["Tickets Sold"] < 10, "average ticket price under $10")
log("B", "drop average price under $10", d)
d = d.sort_values(["Event Date", "Artist", "Venue"], kind="stable").reset_index(drop=True)

# Genre grouping: first matching rule wins
def group(g):
    if not isinstance(g, str): return "Unknown"
    g = g.lower()
    rules = [("Latin", r"latin|reggaeton|mariachi|banda|bachata|corrido|sierre|ranchera|salsa|norte|cumbia|español|mexican|tango|bolero|urbano"),
             ("Country/Folk", r"country|bluegrass|newgrass|americana|folk|red dirt"),
             ("Hip-hop/R&B", r"rap|hip hop|r&b|soul|new jack|drill|phonk|trap soul|afro"),
             ("Rock", r"rock|metal|punk|grunge|emo|jam band|shoegaze|indie"),
             ("Pop", r"pop|boy band")]
    for name, pat in rules:
        if re.search(pat, g): return name
    return "Other"

REGION = {}
for name, states in {
    "Northeast": "Connecticut,Maine,Massachusetts,New Hampshire,Rhode Island,Vermont,New Jersey,New York,Pennsylvania",
    "Midwest": "Illinois,Indiana,Michigan,Ohio,Wisconsin,Iowa,Kansas,Minnesota,Missouri,Nebraska,North Dakota,South Dakota",
    "South": "Delaware,Florida,Georgia,Maryland,North Carolina,South Carolina,Virginia,District of Columbia,Washington DC,West Virginia,Alabama,Kentucky,Mississippi,Tennessee,Arkansas,Louisiana,Oklahoma,Texas",
    "West": "Arizona,Colorado,Idaho,Montana,Nevada,New Mexico,Utah,Wyoming,Alaska,California,Hawaii,Oregon,Washington"}.items():
    for s in states.split(","): REGION[s] = name

# Feature construction. History = reports whose LAST show date is on or before show date - 90 days.
rows, out_rows = [], []
for i, r in d.iterrows():
    if r["Shows"] != 1:
        out_rows.append((i, "multi-show report (kept for artist history only)")); continue
    t = r["Event Date"]
    cutoff = t - pd.Timedelta(days=LAG_DAYS)
    done = d["Event Date.1"] <= cutoff                       # missing end date is never history
    artist = d[done & (d["Artist"] == r["Artist"])]          # any number of shows, any US venue
    venue = d[done & (d["Venue"] == r["Venue"]) & (d["City"] == r["City"]) & (d["Shows"] == 1)]
    if artist.empty or venue.empty:
        why = ("no artist or venue history" if artist.empty and venue.empty
               else "no artist history" if artist.empty else "no venue history")
        out_rows.append((i, why + " by the cutoff")); continue
    rows.append(dict(
        date=t.date().isoformat(), artist=r["Artist"], venue=r["Venue"], city=r["City"], state=r["State"],
        cutoff_date=cutoff.date().isoformat(),
        artist_history_end=artist["Event Date.1"].max().date().isoformat(),
        venue_history_end=venue["Event Date.1"].max().date().isoformat(),
        revenue=int(r["Revenue (USD)"]),
        sold_out=int(r["Tickets Sold"] >= r["Capacity"]),
        venue_size=int(venue["Capacity"].max()),             # the VENUE's history, any artist
        artist_price=round(artist["Revenue (USD)"].sum() / artist["Tickets Sold"].sum(), 2),
        artist_sellout_rate=round(float((artist["Tickets Sold"] >= artist["Capacity"]).mean()), 4),
        genre=group(r["Genre"]), region=REGION[r["State"]],
        weekend="Fri/Sat" if t.dayofweek in (4, 5) else "Sun-Thu"))
for i, why in out_rows:
    excluded.append(d.loc[[i]].assign(exclusion_reason=why))
out = pd.DataFrame(rows)
log("B", "single shows with artist and venue history at the cutoff", out)
assert (out.artist_history_end <= out.cutoff_date).all()
assert (out.venue_history_end <= out.cutoff_date).all()

# CRLF line endings, as in the project's data/concert_data.csv
out.to_csv(OUT / "concert_data_rebuilt.csv", index=False, lineterminator="\r\n")
pd.DataFrame(counts, columns=["stage", "step", "rows", "removed"]).to_csv(OUT / "row_counts.csv", index=False)
x = pd.concat(excluded)
x.to_csv(OUT / "excluded_rows.csv", index=False)
print(x["exclusion_reason"].value_counts().to_string())
assert len(x) + len(out) == len(source_us)

if args.compare:
    old = pd.read_csv(args.compare)
    new = pd.read_csv(OUT / "concert_data_rebuilt.csv")
    key = ["date", "artist", "venue", "city"]
    print("\nRECONCILIATION")
    print("shape: existing", old.shape, "rebuilt", new.shape)
    print("same columns and order:", list(old.columns) == list(new.columns))
    print("duplicate row identities:", int(old.duplicated(key).sum()), int(new.duplicated(key).sum()))
    j = old.merge(new, on=key, how="outer", indicator=True, suffixes=("_old", "_new"))
    print("only in existing:", int((j._merge == "left_only").sum()),
          "only in rebuilt:", int((j._merge == "right_only").sum()))
    both = j[j._merge == "both"]
    for c in [c for c in old.columns if c not in key]:
        a, b = both[c + "_old"], both[c + "_new"]
        n = int((~((a == b) | (a.isna() & b.isna()))).sum())
        print(f"  {c}: {n} differences; missing {int(old[c].isna().sum())}/{int(new[c].isna().sum())}")
    print("identical including row order:", old.equals(new))
    print("byte-identical:", sha(args.compare) == sha(OUT / "concert_data_rebuilt.csv"))
    if not old.equals(new):
        sys.exit("DIFFERENCES FOUND - review before use")
