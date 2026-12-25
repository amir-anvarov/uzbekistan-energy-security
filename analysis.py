"""Uzbekistan electricity and energy security analytics."""
import io
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
FIG, OUT, DOCS = ROOT / "figures", ROOT / "output", ROOT / "docs"
for d in (FIG, OUT, DOCS):
    d.mkdir(exist_ok=True)

COLORS = {"Gas": "#4C6A92", "Coal": "#6B6B6B", "Other fossil": "#A0A0A0",
          "Nuclear": "#7D5BA6", "Hydro": "#3E92CC", "Wind": "#2CA58D",
          "Solar": "#F2B705", "Bioenergy": "#5B8C5A",
          "Other renewables": "#7FB3B0"}
COMPARISON_SOURCE_ORDER = ["Gas", "Coal", "Other fossil", "Nuclear",
                           "Hydro", "Wind", "Solar", "Bioenergy",
                           "Other renewables"]
SOURCE_ORDER = ["Gas", "Coal", "Other fossil", "Hydro", "Wind", "Solar"]
SOURCE_DISPLAY = {"Gas": "Natural gas", "Coal": "Coal",
                  "Other fossil": "Other fossil fuels",
                  "Hydro": "Hydroelectric generation", "Wind": "Wind",
                  "Solar": "Solar", "Nuclear": "Nuclear",
                  "Bioenergy": "Bioenergy",
                  "Other renewables": "Other renewable sources"}
COUNTRY_ORDER = ["Uzbekistan", "Kazakhstan", "Germany", "World"]
COMPARISON_COUNTRIES = COUNTRY_ORDER
RENEWABLES = ["Solar", "Wind", "Hydro"]
RENEW_ALL = ["Solar", "Wind", "Hydro", "Bioenergy", "Other renewables"]
FOSSIL = ["Gas", "Coal", "Other fossil"]
TARGET_SHARE, TARGET_YEAR, BASE_YEAR = 0.25, 2030, 2025
IRENA = {"Solar": {"tic_2024": 691, "tic_2029": 388},
         "Wind": {"tic_2024": 1041, "tic_2029": 861}}
CF_RANGE = {"Solar": (0.15, 0.20), "Wind": (0.25, 0.35)}

def load() -> pd.DataFrame:
    df = pd.read_csv(ROOT / "data" / "generation_by_source.csv")
    if df.duplicated(["year", "source"]).any():
        raise ValueError("duplicate (year, source) rows in generation data")
    if (df["generation_twh"] < 0).any():
        raise ValueError("negative generation values in generation data")
    totals = df.groupby("year")["generation_twh"].transform("sum")
    df["share_pct"] = 100 * df["generation_twh"] / totals
    return df

def load_comparison() -> pd.DataFrame:
    c = pd.read_csv(ROOT / "data" / "comparison_by_country.csv")
    if c.duplicated(["country", "year", "source"]).any():
        raise ValueError("duplicate (country, year, source) rows in comparison data")
    return c

def concentration(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for year, g in df.groupby("year"):
        hhi = float((g["share_pct"] ** 2).sum())
        rows.append({"year": year, "hhi": hhi,
                     "largest_source": g.loc[g["share_pct"].idxmax(), "source"],
                     "largest_share_pct": g["share_pct"].max(),
                     "effective_sources": 10_000 / hhi})
    return pd.DataFrame(rows)

def scenarios(df: pd.DataFrame,
              demand_growth=(0.03, 0.045, 0.06),
              hydro_2030=(5.0, 6.3, 8.2)) -> pd.DataFrame:
    base = df[df.year == BASE_YEAR]
    total = base["generation_twh"].sum()
    sw = base[base.source.isin(["Solar", "Wind"])]["generation_twh"].sum()
    renew = base[base.source.isin(RENEWABLES)]["generation_twh"].sum()
    n = TARGET_YEAR - BASE_YEAR
    rows = []
    for g in demand_growth:
        total_2030 = total * (1 + g) ** n
        required_renew = TARGET_SHARE * total_2030
        row = {"demand_growth_pct": 100 * g, "total_2030_twh": total_2030,
               "required_renewables_twh": required_renew,
               "gap_vs_2025_twh": required_renew - renew,
               "required_renewables_cagr_pct":
                   100 * ((required_renew / renew) ** (1 / n) - 1)}
        for h in hydro_2030:
            need_sw = required_renew - h
            row[f"solar_wind_needed_hydro{h}_twh"] = need_sw
            row[f"solar_wind_cagr_hydro{h}_pct"] = \
                100 * ((need_sw / sw) ** (1 / n) - 1)
        rows.append(row)
    return pd.DataFrame(rows)

def trajectory(df: pd.DataFrame, demand_growth=0.045) -> pd.DataFrame:
    base = df[df.year == BASE_YEAR]
    total = base["generation_twh"].sum()
    renew = base[base.source.isin(RENEWABLES)]["generation_twh"].sum()
    n = TARGET_YEAR - BASE_YEAR
    years = np.arange(BASE_YEAR, TARGET_YEAR + 1)
    totals = total * (1 + demand_growth) ** (years - BASE_YEAR)
    cagr = (TARGET_SHARE * totals[-1] / renew) ** (1 / n) - 1
    renew_path = renew * (1 + cagr) ** (years - BASE_YEAR)
    return pd.DataFrame({"year": years, "total_twh": totals,
                         "renewables_twh": renew_path,
                         "renewables_share_pct": 100 * renew_path / totals})

def history_table(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for year, g in df.groupby("year"):
        tot = g.generation_twh.sum()
        get = lambda ss: g[g.source.isin(ss)].generation_twh.sum()
        shares = 100 * g.generation_twh / tot
        rows.append({"year": year, "total_twh": tot,
                     "gas_twh": get(["Gas"]),
                     "gas_share_pct": 100 * get(["Gas"]) / tot,
                     "renewables_twh": get(RENEWABLES),
                     "renewables_share_pct": 100 * get(RENEWABLES) / tot,
                     "solar_wind_twh": get(["Solar", "Wind"]),
                     "solar_wind_share_pct": 100 * get(["Solar", "Wind"]) / tot,
                     "hydro_twh": get(["Hydro"]),
                     "fossil_twh": get(FOSSIL),
                     "fossil_share_pct": 100 * get(FOSSIL) / tot,
                     "hhi": float((shares ** 2).sum())})
    return pd.DataFrame(rows)

def comparison_table(c: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (country, year), g in c.groupby(["country", "year"]):
        tot = g.generation_twh.sum()
        get = lambda ss: g[g.source.isin(ss)].generation_twh.sum()
        rows.append({"country": country, "year": year, "total_twh": tot,
                     "renewables_twh": get(RENEW_ALL),
                     "renewables_share_pct": 100 * get(RENEW_ALL) / tot,
                     "solar_wind_twh": get(["Solar", "Wind"]),
                     "solar_wind_share_pct": 100 * get(["Solar", "Wind"]) / tot,
                     "fossil_twh": get(FOSSIL),
                     "fossil_share_pct": 100 * get(FOSSIL) / tot,
                     "largest_source": g.loc[g.generation_twh.idxmax(), "source"],
                     "largest_share_pct": 100 * g.generation_twh.max() / tot})
    out = pd.DataFrame(rows)
    out["country"] = pd.Categorical(out["country"], COUNTRY_ORDER, ordered=True)
    return out.sort_values(["country", "year"]).reset_index(drop=True)

def investment_needs(df: pd.DataFrame, demand_growth=0.045,
                     hydro_2030=6.3) -> pd.DataFrame:
    base = df[df.year == BASE_YEAR]
    total = base.generation_twh.sum()
    sw = {s: float(base[base.source == s].generation_twh.iloc[0])
          for s in ("Solar", "Wind")}
    required_sw = TARGET_SHARE * total * (1 + demand_growth) ** \
        (TARGET_YEAR - BASE_YEAR) - hydro_2030
    extra = required_sw - sum(sw.values())
    rows = []
    for src in ("Solar", "Wind"):
        extra_twh = extra * sw[src] / sum(sw.values())
        gw = [extra_twh / (cf * 8.76) for cf in CF_RANGE[src]]
        rows.append({
            "source": src, "generation_2025_twh": sw[src],
            "generation_2030_twh": sw[src] + extra_twh,
            "extra_generation_twh": extra_twh,
            "cf_low_pct": 100 * CF_RANGE[src][0],
            "cf_high_pct": 100 * CF_RANGE[src][1],
            "capacity_needed_gw_low": min(gw),
            "capacity_needed_gw_high": max(gw),
            "tic_low_usd_per_kw": IRENA[src]["tic_2029"],
            "tic_high_usd_per_kw": IRENA[src]["tic_2024"],
            "capex_usd_bn_low": min(gw) * IRENA[src]["tic_2029"] / 1000,
            "capex_usd_bn_high": max(gw) * IRENA[src]["tic_2024"] / 1000})
    out = pd.DataFrame(rows)
    total_row = {"source": "Solar and wind"}
    for col in out.columns:
        if col == "source":
            continue
        total_row[col] = out[col].sum() if col in (
            "generation_2025_twh", "generation_2030_twh",
            "extra_generation_twh", "capacity_needed_gw_low",
            "capacity_needed_gw_high", "capex_usd_bn_low",
            "capex_usd_bn_high") else np.nan
    return pd.concat([out, pd.DataFrame([total_row])], ignore_index=True)

def pivot_sources(df: pd.DataFrame, values: str) -> pd.DataFrame:
    piv = df.pivot(index="source", columns="year", values=values)
    piv = piv.reindex(index=[s for s in SOURCE_ORDER if s in piv.index])
    piv.loc["Total"] = piv.sum(axis=0)
    piv.index = [SOURCE_DISPLAY.get(i, i) for i in piv.index]
    return piv

def pivot_metrics(tidy: pd.DataFrame, labels: dict) -> pd.DataFrame:
    sub = tidy.set_index("year")[list(labels)].T
    if "largest_source" in labels:
        sub.loc["largest_source"] = sub.loc["largest_source"].replace(
            SOURCE_DISPLAY)
    sub.index = [labels[k] for k in sub.index]
    return sub

def pivot_comparison(comp: pd.DataFrame, metric: str) -> pd.DataFrame:
    sub = comp[comp.country.isin(COMPARISON_COUNTRIES)]
    piv = sub.pivot(index="country", columns="year", values=metric)
    if metric == "largest_source":
        piv = piv.replace(SOURCE_DISPLAY)
    return piv.reindex(index=[c for c in COMPARISON_COUNTRIES
                              if c in piv.index])

def pivot_comparison_by_source(c: pd.DataFrame) -> pd.DataFrame:
    sub = c[c.country.isin(COMPARISON_COUNTRIES)]
    piv = sub.pivot(index=["country", "source"], columns="year",
                  values="generation_twh")
    order = [(ct, s) for ct in COMPARISON_COUNTRIES
             for s in COMPARISON_SOURCE_ORDER
             if (ct, s) in piv.index]
    piv = piv.reindex(order)
    piv.index = [f"{ct} — {SOURCE_DISPLAY.get(s, s)}" for ct, s in piv.index]
    return piv

def pivot_scenario_paths(df: pd.DataFrame,
                         demand_growth=(0.03, 0.045, 0.06)) -> pd.DataFrame:
    rows = {}
    for g in demand_growth:
        traj = trajectory(df, demand_growth=g).set_index("year")
        tag = f"Demand growth +{100*g:.1f}% per year"
        rows[f"{tag} — total generation (terawatt-hours)"] = traj["total_twh"]
        rows[f"{tag} — renewables required (terawatt-hours)"] = traj["renewables_twh"]
        rows[f"{tag} — renewables share (%)"] = traj["renewables_share_pct"]
    return pd.DataFrame(rows).T

def pivot_scenarios_snapshot(scen: pd.DataFrame) -> pd.DataFrame:
    labels = {"total_2030_twh": "Total generation (terawatt-hours)",
              "required_renewables_twh": "Renewables required (terawatt-hours)",
              "gap_vs_2025_twh": "Gap vs 2025 renewables (terawatt-hours)",
              "required_renewables_cagr_pct": "Required renewables compound annual growth rate 2025-2030 (% per year)",
              "solar_wind_needed_hydro5.0_twh": "Solar and wind needed if hydroelectric generation in 2030 = 5.0 terawatt-hours (terawatt-hours)",
              "solar_wind_cagr_hydro5.0_pct": "Solar and wind compound annual growth rate if hydroelectric generation in 2030 = 5.0 terawatt-hours (% per year)",
              "solar_wind_needed_hydro6.3_twh": "Solar and wind needed if hydroelectric generation in 2030 = 6.3 terawatt-hours (terawatt-hours)",
              "solar_wind_cagr_hydro6.3_pct": "Solar and wind compound annual growth rate if hydroelectric generation in 2030 = 6.3 terawatt-hours (% per year)",
              "solar_wind_needed_hydro8.2_twh": "Solar and wind needed if hydro 2030 = 8.2 terawatt-hours (terawatt-hours)",
              "solar_wind_cagr_hydro8.2_pct": "Solar and wind compound annual growth rate if hydro 2030 = 8.2 terawatt-hours (% per year)"}
    cols = {}
    for _, r in scen.iterrows():
        cols[f"2030, demand +{r.demand_growth_pct:.1f}% per year"] = \
            {labels[k]: r[k] for k in labels}
    return pd.DataFrame(cols)

def fmt(v, decimals=2):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "—"
    if isinstance(v, str):
        return v
    s = f"{v:,.{decimals}f}"
    return s

def md_table(piv: pd.DataFrame, row_header: str, decimals=2) -> str:
    header = "| " + row_header + " | " + \
        " | ".join(str(c) for c in piv.columns) + " |"
    sep = "|---|" + "---:|" * len(piv.columns)
    lines = [header, sep]
    for idx, row in piv.iterrows():
        cells = " | ".join(fmt(v, decimals) for v in row)
        name = f"**{idx}**" if str(idx) == "Total" else str(idx)
        lines.append(f"| {name} | {cells} |")
    return "\n".join(lines)

def write_csv(piv: pd.DataFrame, name: str, index_label: str) -> None:
    out = piv.apply(lambda col: col.map(
        lambda v: round(v, 4) if isinstance(v, (int, float))
        and not isinstance(v, bool) and not pd.isna(v) else v))
    out.to_csv(OUT / name, index_label=index_label)

def generation_mix(comparison: pd.DataFrame, country: str, year: int) -> pd.Series:
    mix = comparison[(comparison.country == country)
                     & (comparison.year == year)] \
        .set_index("source").reindex(COMPARISON_SOURCE_ORDER)[
            "generation_twh"].fillna(0)
    return mix[mix > 0]

def draw_donut(ax, mix: pd.Series, width=0.42, slice_labels=False):
    result = ax.pie(
        mix, colors=[COLORS[src] for src in mix.index],
        startangle=90, counterclock=False,
        wedgeprops={"width": width, "edgecolor": "white", "linewidth": 1.2},
        autopct=(lambda pct: f"{pct:.1f}%" if pct >= 4 else "")
        if slice_labels else None,
        pctdistance=0.79, textprops={"fontsize": 9})
    wedges = result[0]
    autotexts = result[2] if len(result) > 2 else []
    for text in autotexts:
        text.set_color("white")
        text.set_fontweight("bold")
    ax.set(aspect="equal")
    return wedges

def comparison_legend(fig, **kwargs):
    handles = [plt.Rectangle((0, 0), 1, 1, color=COLORS[src])
               for src in COMPARISON_SOURCE_ORDER]
    return fig.legend(
        handles, [SOURCE_DISPLAY[src] for src in COMPARISON_SOURCE_ORDER],
        frameon=False, **kwargs)

def charts(df, scen, traj, comp, comparison):
    order = [s for s in SOURCE_ORDER if s in set(df.source)]
    piv = df[df.year >= 2024].pivot(index="year", columns="source",
                                    values="generation_twh") \
        .reindex(columns=order).fillna(0)
    fig, ax = plt.subplots(figsize=(7, 4.2))
    bottom = np.zeros(len(piv))
    for src in order:
        ax.bar(piv.index.astype(str), piv[src], bottom=bottom,
               label=src, color=COLORS[src])
        bottom += piv[src].values
    for i, tot in enumerate(piv.sum(axis=1)):
        ax.text(i, tot + 1.5, f"{tot:.1f} terawatt-hours", ha="center", fontsize=9)
    ax.set_ylabel("Generation (terawatt-hours)")
    ax.set_ylim(0, piv.sum(axis=1).max() * 1.15)
    ax.set_title("Uzbekistan electricity generation by source, 2024-2025")
    ax.legend(ncol=3, fontsize=8, frameon=False); fig.tight_layout()
    fig.savefig(FIG / "generation_mix.png", dpi=200); plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.plot(traj.year, traj.renewables_share_pct, marker="o",
            color="#2CA58D", lw=2.5, label="Renewables share (central path)")
    ax.axhline(100 * TARGET_SHARE, color="#C0392B", ls="--",
               label=f"{TARGET_YEAR} target: {100*TARGET_SHARE:.0f}%")
    for _, r in traj.iterrows():
        ax.annotate(f"{r.renewables_share_pct:.1f}%",
                    (r.year, r.renewables_share_pct),
                    textcoords="offset points", xytext=(0, 8), ha="center")
    ax.set_ylabel("Share of generation (%)")
    ax.set_title("Path to the 2030 renewables target (demand +4.5% per year)")
    ax.legend(fontsize=8, frameon=False); ax.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(FIG / "target_path.png", dpi=200)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4.2))
    x = np.arange(len(scen)); w = 0.25
    for i, h in enumerate((5.0, 6.3, 8.2)):
        ax.bar(x + (i - 1) * w, scen[f"solar_wind_cagr_hydro{h}_pct"], w,
               label=f"Hydroelectric generation in 2030 = {h} terawatt-hours")
    ax.set_xticks(x, [f"Demand growth +{g:.1f}% per year" for g in scen.demand_growth_pct])
    ax.set_ylabel("Required solar and wind compound annual growth rate 2025-2030 (%)")
    ax.set_title("Sensitivity: how fast solar and wind must grow")
    ax.legend(fontsize=8, frameon=False); ax.grid(axis="y", alpha=.3)
    fig.tight_layout(); fig.savefig(FIG / "sensitivity.png", dpi=200)
    plt.close(fig)

    piv = df.pivot(index="year", columns="source", values="generation_twh") \
        .reindex(columns=order).fillna(0)
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.stackplot(piv.index, [piv[s] for s in order], labels=[SOURCE_DISPLAY.get(s, s) for s in order],
                 colors=[COLORS[s] for s in order])
    ax.set_ylabel("Generation (terawatt-hours)")
    ax.set_xlim(piv.index.min(), piv.index.max())
    ax.set_title(f"Uzbekistan generation by source, "
                 f"{piv.index.min()}-{piv.index.max()} (Ember)")
    ax.legend(ncol=3, fontsize=8, frameon=False, loc="upper left")
    fig.tight_layout(); fig.savefig(FIG / "history_2016_2025.png", dpi=200)
    plt.close(fig)

    renew25 = comp[comp.year == 2025].set_index("country")
    fig, axes = plt.subplots(2, 2, figsize=(10, 8.6))
    for ax, country in zip(axes.flat, COUNTRY_ORDER):
        g = generation_mix(comparison, country, 2025)
        draw_donut(ax, g, slice_labels=True)
        ax.text(0, 0.12, country, ha="center", va="center",
                fontsize=15, fontweight="bold")
        ax.text(0, -0.20,
                f"Renewables\n{renew25.loc[country, 'renewables_share_pct']:.2f}%\n"
                f"Total {g.sum():,.2f}\nterawatt-hours",
                ha="center", va="center", fontsize=9)
        ax.set_title(f"{country}: electricity generation mix, 2025",
                     fontsize=12)
    comparison_legend(fig, loc="lower center", ncol=3, fontsize=10)
    fig.suptitle("Electricity generation mix in 2025, by source",
                 fontsize=16, fontweight="bold")
    fig.tight_layout(rect=(0, 0.06, 1, 0.96))
    fig.savefig(FIG / "comparison_2025_generation_mix_donuts.png", dpi=200)
    plt.close(fig)

    years = sorted(comparison.year.unique())
    renewables_share = comp.set_index(["country", "year"])[
        "renewables_share_pct"]
    fig, axes = plt.subplots(len(COUNTRY_ORDER), len(years),
                             figsize=(20, 9.2), squeeze=False)
    for row, country in enumerate(COUNTRY_ORDER):
        for column, year in enumerate(years):
            ax = axes[row][column]
            draw_donut(ax, generation_mix(comparison, country, year),
                       width=0.40)
            ax.text(0, 0,
                    f"{renewables_share.loc[(country, year)]:.1f}%",
                    ha="center", va="center", fontsize=10,
                    fontweight="bold")
            if row == 0:
                ax.set_title(str(year), fontsize=13, fontweight="bold",
                             pad=10)
            if column == 0:
                ax.set_ylabel(country, fontsize=14, fontweight="bold",
                              labelpad=14)
    comparison_legend(fig, loc="lower center", ncol=5, fontsize=12)
    fig.suptitle(
        "Electricity generation mix by source, 2016-2025\n"
        "Countries in rows, years in columns; the number in the centre "
        "of each donut chart is the renewables share of generation",
        fontsize=17, fontweight="bold")
    fig.tight_layout(rect=(0.015, 0.055, 1, 0.93))
    fig.savefig(
        FIG / "comparison_2016_2025_generation_mix_donut_grid.png",
        dpi=200)
    plt.close(fig)

    from PIL import Image
    frames = []
    for year in years:
        fig, axes = plt.subplots(2, 2, figsize=(10, 8.6))
        for ax, country in zip(axes.flat, COUNTRY_ORDER):
            g = generation_mix(comparison, country, year)
            draw_donut(ax, g, slice_labels=True)
            ax.text(0, 0.12, country, ha="center", va="center",
                    fontsize=15, fontweight="bold")
            ax.text(0, -0.20,
                    f"Renewables\n"
                    f"{renewables_share.loc[(country, year)]:.2f}%\n"
                    f"Total {g.sum():,.2f}\nterawatt-hours",
                    ha="center", va="center", fontsize=9)
            ax.set_title(
                f"{country}: electricity generation mix, {year}",
                fontsize=12)
        comparison_legend(fig, loc="lower center", ncol=3, fontsize=10)
        fig.suptitle(f"Electricity generation mix in {year}, by source",
                     fontsize=16, fontweight="bold")
        fig.tight_layout(rect=(0, 0.06, 1, 0.96))
        buffer = io.BytesIO()
        fig.savefig(buffer, format="png", dpi=120)
        plt.close(fig)
        buffer.seek(0)
        frames.append(Image.open(buffer).convert("RGB"))
    frames[0].save(
        FIG / "comparison_2016_2025_generation_mix_donuts.gif",
        save_all=True, append_images=frames[1:], duration=1100, loop=0)

def write_docs(tables: dict) -> None:
    inv = tables["investment"]
    inv_md = ["| Source | Generation in 2025 (terawatt-hours) | Generation in 2030 (terawatt-hours) | "
              "Extra generation needed (terawatt-hours) | Capacity factor range (%) | "
              "Capacity needed, low end (gigawatts) | Capacity needed, high end (gigawatts) | "
              "Total installed cost, low end (United States dollars per kilowatt) | Total installed cost, high end (United States dollars per kilowatt) | "
              "Capital expenditure, low end (billion United States dollars) | Capital expenditure, high end (billion United States dollars) |",
              "|---|" + "---:|" * 10]
    for _, r in inv.iterrows():
        cf = "—" if np.isnan(r.cf_low_pct) else \
            f"{r.cf_low_pct:.0f}–{r.cf_high_pct:.0f}"
        tic = lambda v: "—" if np.isnan(v) else f"{v:,.0f}"
        inv_md.append(
            f"| {r.source} | {fmt(r.generation_2025_twh)} | "
            f"{fmt(r.generation_2030_twh)} | {fmt(r.extra_generation_twh)} | "
            f"{cf} | {fmt(r.capacity_needed_gw_low)} | "
            f"{fmt(r.capacity_needed_gw_high)} | {tic(r.tic_low_usd_per_kw)} | "
            f"{tic(r.tic_high_usd_per_kw)} | {fmt(r.capex_usd_bn_low)} | "
            f"{fmt(r.capex_usd_bn_high)} |")

    sections = [
        "# Detailed tables (complete, exact values)",
        "",
        "Every table in this repository has the same format: rows are",
        "sources, countries or indicator types; columns are years.",
        "Tables are complete — every year present in the data, exact",
        "values, no selected years, no shortening. This file is",
        "generated by `python analysis.py`; the same tables are in",
        "[`output/`](../output/) as comma-separated values files.",
        "",
        "## Uzbekistan generation by source (terawatt-hours)",
        "", md_table(tables["mix"], "Source", decimals=3),
        "", "Source comma-separated values file: [`output/mix_table.csv`](../output/mix_table.csv)",
        "",
        "## Uzbekistan generation shares by source (%)",
        "", md_table(tables["mix_shares"], "Source"),
        "", "Source comma-separated values file: [`output/mix_shares.csv`](../output/mix_shares.csv)",
        "",
        "## Uzbekistan key indicators by year",
        "", md_table(tables["history"], "Indicator"),
        "", "Source comma-separated values file: [`output/history_2016_2025.csv`](../output/history_2016_2025.csv)",
        "",
        "## Concentration (Herfindahl-Hirschman Index) by year",
        "", md_table(tables["concentration"], "Indicator"),
        "", "Source comma-separated values file: [`output/concentration.csv`](../output/concentration.csv)",
        "",
        "## Country comparison — total generation (terawatt-hours)",
        "", md_table(tables["comp_total"], "Country"),
        "",
        "## Country comparison — renewables share of generation (%)",
        "", md_table(tables["comp_renewables"], "Country"),
        "",
        "## Country comparison — solar and wind share of generation (%)",
        "", md_table(tables["comp_solar_wind"], "Country"),
        "",
        "## Country comparison — fossil share of generation (%)",
        "", md_table(tables["comp_fossil"], "Country"),
        "",
        "## Country comparison — largest source",
        "", md_table(tables["comp_largest_source"], "Country"),
        "",
        "## Country comparison — largest source share (%)",
        "", md_table(tables["comp_largest_share"], "Country"),
        "",
        "The comparison tables above are complete: Uzbekistan,",
        "Kazakhstan, Germany and the World, every year from 2016 to",
        "2025, exact values, no selected years and no empty cells.",
        "The README shows the same comparison visually first, as a",
        "small-multiple donut grid with countries in rows and every",
        "year from 2016 to 2025 in columns, an animated version of the",
        "same decade, and detailed donut charts of the 2025 generation",
        "mix; these full all-years tables are kept here in the detailed",
        "tables only.",
        "",
        "Renewables in the comparison include bioenergy and other",
        "renewable sources.",
        "Source comma-separated values files: [`output/comparison.csv`](../output/comparison.csv),",
        "[`output/comparison_by_source.csv`](../output/comparison_by_source.csv)",
        "",
        "## Country comparison — generation by country and source (terawatt-hours)",
        "", md_table(tables["comp_by_source"], "Country — source", decimals=3),
        "",
        "## 2030 target — scenario paths by year",
        "", md_table(tables["scenario_paths"], "Scenario — indicator"),
        "", "Source comma-separated values file: [`output/scenarios_2030.csv`](../output/scenarios_2030.csv)",
        "",
        "## 2030 target — required values in 2030 by demand growth",
        "", md_table(tables["scenarios_snapshot"], "Indicator"),
        "",
        "## Central path to the 2030 target by year (demand +4.5% per year)",
        "", md_table(tables["trajectory"], "Indicator"),
        "", "Source comma-separated values file: [`output/target_trajectory.csv`](../output/target_trajectory.csv)",
        "",
        "## Investment needs to 2030 (central scenario)",
        "",
        "Demand growth of 4.5% per year, hydroelectric generation at its weak 2025 level (6.30 terawatt-hours).",
        "Sources in rows; 2025 and 2030 generation in the first columns,",
        "then the full capacity and capital expenditure ranges. Assumptions:",
        "[methodology.md](methodology.md).",
        "", "\n".join(inv_md),
        "", "Source comma-separated values file: [`output/investment_needs_2030.csv`](../output/investment_needs_2030.csv)",
        "",
    ]
    (DOCS / "detailed-tables.md").write_text("\n".join(sections))

    readme = ROOT / "README.md"
    text = readme.read_text()
    for name, piv, header, dec in (
            ("history", tables["mix"], "Source", 3),):
        pattern = re.compile(
            rf"(<!-- FULL_TABLE:{name} -->\n).*?(<!-- /FULL_TABLE:{name} -->)",
            re.S)
        if not pattern.search(text):
            raise ValueError(f"README marker FULL_TABLE:{name} not found")
        text = pattern.sub(
            lambda m: m.group(1) + md_table(piv, header, decimals=dec) + "\n" + m.group(2),
            text)
    readme.write_text(text)

def main() -> None:
    df, c = load(), load_comparison()
    conc, hist = concentration(df), history_table(df)
    comp, scen = comparison_table(c), scenarios(df)
    world25 = comp[(comp.country == "World") & (comp.year == 2025)].iloc[0]
    world_benchmark = pd.DataFrame(
        {"indicator": ["Total generation (terawatt-hours)", "Renewables generation (terawatt-hours)",
                       "Renewables share of generation (%)", "Solar and wind generation (terawatt-hours)",
                       "Solar and wind share of generation (%)", "Fossil share of generation (%)",
                       "Largest source", "Largest source share of generation (%)"],
         "World 2025": [world25.total_twh, world25.renewables_twh,
                        world25.renewables_share_pct, world25.solar_wind_twh,
                        world25.solar_wind_share_pct, world25.fossil_share_pct,
                        SOURCE_DISPLAY.get(world25.largest_source, world25.largest_source), world25.largest_share_pct]})
    world_benchmark_line = (
        f"**World benchmark, 2025:** renewables "
        f"{world25.renewables_share_pct:.2f}% of generation "
        f"({world25.renewables_twh:,.0f} of {world25.total_twh:,.0f} terawatt-hours), "
        f"solar and wind {world25.solar_wind_share_pct:.2f}%, fossil "
        f"{world25.fossil_share_pct:.2f}%, largest source "
        f"{SOURCE_DISPLAY.get(world25.largest_source, world25.largest_source)} ({world25.largest_share_pct:.2f}%).")
    traj, inv = trajectory(df), investment_needs(df)

    tables = {
        "mix": pivot_sources(df, "generation_twh"),
        "mix_shares": pivot_sources(df, "share_pct"),
        "history": pivot_metrics(hist, {
            "total_twh": "Total generation (terawatt-hours)",
            "gas_twh": "Natural gas generation (terawatt-hours)",
            "gas_share_pct": "Natural gas share of generation (%)",
            "renewables_twh": "Renewables generation, solar and wind+hydro (terawatt-hours)",
            "renewables_share_pct": "Renewables share of generation (%)",
            "solar_wind_twh": "Solar and wind generation (terawatt-hours)",
            "solar_wind_share_pct": "Solar and wind share of generation (%)",
            "hydro_twh": "Hydroelectric generation (terawatt-hours)",
            "fossil_twh": "Fossil generation (terawatt-hours)",
            "fossil_share_pct": "Fossil share of generation (%)",
            "hhi": "Concentration, Herfindahl-Hirschman Index (0-10,000)"}),
        "concentration": pivot_metrics(conc, {
            "hhi": "Herfindahl-Hirschman Index (0-10,000)",
            "largest_source": "Largest source",
            "largest_share_pct": "Largest source share of generation (%)",
            "effective_sources": "Effective number of sources (10,000 divided by the Herfindahl-Hirschman Index)"}),
        "comp_total": pivot_comparison(comp, "total_twh"),
        "comp_renewables": pivot_comparison(comp, "renewables_share_pct"),
        "comp_solar_wind": pivot_comparison(comp, "solar_wind_share_pct"),
        "comp_fossil": pivot_comparison(comp, "fossil_share_pct"),
        "comp_largest_source": pivot_comparison(comp, "largest_source"),
        "comp_largest_share": pivot_comparison(comp, "largest_share_pct"),
        "comp_by_source": pivot_comparison_by_source(c),
        "scenario_paths": pivot_scenario_paths(df),
        "scenarios_snapshot": pivot_scenarios_snapshot(scen),
        "trajectory": pivot_metrics(traj, {
            "total_twh": "Total generation (terawatt-hours)",
            "renewables_twh": "Renewables generation (terawatt-hours)",
            "renewables_share_pct": "Renewables share of generation (%)"}),
        "investment": inv,
        "world_benchmark_line": world_benchmark_line,
    }

    write_csv(tables["mix"], "mix_table.csv", "source")
    write_csv(tables["mix_shares"], "mix_shares.csv", "source")
    write_csv(tables["history"], "history_2016_2025.csv", "indicator")
    write_csv(tables["concentration"], "concentration.csv", "indicator")
    comp_piv = pd.concat(
        [pivot_comparison(comp, m).rename(
            index=lambda ct, label=label: f"{ct} — {label}")
         for m, label in (
             ("total_twh", "Total generation (terawatt-hours)"),
             ("renewables_twh", "Renewables generation (terawatt-hours)"),
             ("renewables_share_pct", "Renewables share of generation (%)"),
             ("solar_wind_twh", "Solar and wind generation (terawatt-hours)"),
             ("solar_wind_share_pct", "Solar and wind share of generation (%)"),
             ("fossil_twh", "Fossil generation (terawatt-hours)"),
             ("fossil_share_pct", "Fossil share of generation (%)"),
             ("largest_source", "Largest source"),
             ("largest_share_pct", "Largest source share of generation (%)"))])
    write_csv(comp_piv, "comparison.csv", "country_indicator")
    write_csv(tables["comp_by_source"], "comparison_by_source.csv",
              "country_source")
    world_benchmark.to_csv(OUT / "world_benchmark_2025.csv", index=False)
    write_csv(tables["scenario_paths"], "scenarios_2030.csv",
              "scenario_indicator")
    write_csv(tables["scenarios_snapshot"], "scenarios_2030_snapshot.csv",
              "indicator")
    write_csv(tables["trajectory"], "target_trajectory.csv", "indicator")
    inv.round(4).rename(columns={
        "source": "Source",
        "generation_2025_twh": "Generation in 2025 (terawatt-hours)",
        "generation_2030_twh": "Generation in 2030 (terawatt-hours)",
        "extra_generation_twh": "Extra generation needed (terawatt-hours)",
        "cf_low_pct": "Capacity factor, low end (%)",
        "cf_high_pct": "Capacity factor, high end (%)",
        "capacity_needed_gw_low": "Capacity needed, low end (gigawatts)",
        "capacity_needed_gw_high": "Capacity needed, high end (gigawatts)",
        "tic_low_usd_per_kw": "Total installed cost, low end (United States dollars per kilowatt)",
        "tic_high_usd_per_kw": "Total installed cost, high end (United States dollars per kilowatt)",
        "capex_usd_bn_low": "Capital expenditure, low end (billion United States dollars)",
        "capex_usd_bn_high": "Capital expenditure, high end (billion United States dollars)",
    }).to_csv(OUT / "investment_needs_2030.csv", index=False)

    charts(df, scen, traj, comp, c)
    write_docs(tables)
    for name in ("mix", "history", "comp_renewables", "scenario_paths",
                 "trajectory"):
        print(f"\n=== {name} (rows x years) ===")
        print(tables[name].round(2).to_string())
    print("\n=== investment ===")
    print(inv.round(2).to_string(index=False))
    print("\nWrote output/*.csv, figures/*.png, README tables, "
          "docs/detailed-tables.md")

if __name__ == "__main__":
    main()
