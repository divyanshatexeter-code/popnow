"""Quick test of two extra sources against the final model's one-year-ahead errors.

For each test year the size of the correction is learned from earlier test years only,
then applied to that year's estimates. If the average error does not fall, the source
fails rule M6. This is a screen outside the model, not a full refit with the source in it.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA, OUT = ROOT / "data" / "multi", ROOT / "outputs" / "multi"


def screen(errors, signal, name):
    """errors: final model, one year ahead. signal: {year: Series by council, in % points}."""
    rows = []
    for year, s in signal.items():
        q = errors[errors.target == year].set_index("la")
        k = q.index.intersection(s.dropna().index)
        rows.append(pd.DataFrame({"year": year, "nation": q.nation[k], "x": s[k],
                                  "est": q.estimate[k], "off": q.official[k]}))
    d = pd.concat(rows)
    d["err"] = 100 * np.log(d.off / d.est)
    group = d.groupby(["year", "nation"])
    d["x"] -= group.x.transform("mean")
    d["y"] = d.err - group.err.transform("mean")
    out = []
    for year in sorted(d.year.unique())[1:]:
        past = d[(d.year < year) & (d.err.abs() < 3)]
        slope = (past.x * past.y).sum() / ((past.x ** 2).sum() + 5)
        q = d[d.year == year]
        out.append({"source": name, "year": year, "councils": len(q), "slope": slope,
                    "error_without": 100 * (q.est / q.off - 1).abs().mean(),
                    "error_with": 100 * (q.est * np.exp(slope * q.x / 100) / q.off - 1).abs().mean()})
    return pd.DataFrame(out)


def main():
    b = pd.read_csv(OUT / "backtest_detail.csv.gz")
    b = b[(b.model == "final") & (b.horizon == 1)]
    pop = pd.read_csv(DATA / "official.csv.gz").set_index("la")
    years = range(2018, 2026)

    nino = pd.read_csv(DATA / "nino.csv", index_col=0)
    rate = {t: 100 * nino[f"year_to_march_{t}"] / pop[f"population_{t - 1}"].reindex(nino.index) for t in years}
    cap = lambda s: s.clip(upper=s.quantile(0.99))

    pupils = pd.read_csv(DATA / "pupils.csv", index_col=0)
    share = np.log(pupils / pupils.sum())
    label = lambda t: f"{t - 1}{t % 100}"
    growth = {t: (100 * (share[label(t)] - share[label(t - 1)])).clip(-5, 5) for t in years}

    r = pd.concat([
        screen(b, {t: cap(rate[t]) for t in years}, "National Insurance registrations, rate"),
        screen(b, {t: cap(rate[t] - rate[t - 1]) for t in years if t > 2018}, "National Insurance registrations, change in rate"),
        screen(b[b.nation == "E"], growth, "School pupils aged 5 to 15, growth"),
    ])
    r.round(4).to_csv(OUT / "extra_sources_screen.csv", index=False)
    print(r.round(3).to_string(index=False))
    print(r.groupby("source")[["error_without", "error_with"]].mean().round(3).to_string())


if __name__ == "__main__":
    main()
