"""Version-3 assessment polish: half-spreads, dual-panel region, quintile dual benchmarks, Q5 diagnostics."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import BoundaryNorm, ListedColormap

from src.execution_model import breakeven_against_uncertain_immediate, breakeven_execution_probability
from src.revision_tables import classify

TABLES = Path("results/tables")
FIGURES = Path("results/figures")
PANEL = Path("data/processed/iex_rule605_202608_202609.parquet")

IEX = dict(cm=15.141360479125101, cf=5.809957288651192, f=0.0034213916114085394, fm=0.07881317043762104)
NYSE = dict(cm=11.90128803995885, cf=5.249777894463654, f=0.027154159980206222, fm=0.05381634632802033)


def half_spread_sensitivity(cn: float = 20.0) -> pd.DataFrame:
    """Full vs half-spread proxies for the immediate (and optionally passive) cost."""
    rows = []
    for venue, a in (("IEX", IEX), ("NYSE", NYSE)):
        specs = [
            ("full_spreads", a["cm"], a["cf"]),
            ("half_effective_full_cf", a["cm"] / 2, a["cf"]),
            ("half_both", a["cm"] / 2, a["cf"] / 2),
            ("half_effective_cf_zero", a["cm"] / 2, 0.0),
        ]
        for label, cm, cf in specs:
            cell = classify(cm, cf, cn, a["f"], a["fm"])
            cell["venue"] = venue
            cell["spread_scenario"] = label
            rows.append(cell)
    return pd.DataFrame(rows)


def quintile_dual_breakeven(cn: float = 20.0) -> pd.DataFrame:
    """September-on-August liquidity quintiles with both benchmarks."""
    q = pd.read_csv(TABLES / "september_by_august_quintile.csv")
    nmlo = q.loc[q["order_type"].eq("LNNNN")].set_index("august_quintile")
    ioc = q.loc[q["order_type"].eq("LYNYN")].set_index("august_quintile")
    rows = []
    for k in range(1, 6):
        cm = float(ioc.loc[k, "effective_spread_bps"])
        cf = float(nmlo.loc[k, "realized_1min_bps"])
        f = float(nmlo.loc[k, "executed_share"])
        fm = float(ioc.loc[k, "executed_share"])
        cell = classify(cm, cf, cn, f, fm)
        cell["august_quintile"] = k
        cell["n_symbols_nmlo"] = int(nmlo.loc[k, "symbols"])
        rows.append(cell)
    return pd.DataFrame(rows)


def ols_clustered(y: np.ndarray, x: np.ndarray, symbols: np.ndarray, names: list[str]) -> pd.DataFrame:
    beta, *_ = np.linalg.lstsq(x, y, rcond=None)
    resid = y - x @ beta
    k = x.shape[1]
    meat = np.zeros((k, k))
    for sym in np.unique(symbols):
        idx = symbols == sym
        score = x[idx].T @ resid[idx]
        meat += np.outer(score, score)
    bread = np.linalg.inv(x.T @ x)
    se = np.sqrt(np.diag(bread @ meat @ bread))
    yhat = x @ beta
    r2 = 1 - ((y - yhat) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    return pd.DataFrame(
        {
            "term": names,
            "coef": beta,
            "se_cluster_symbol": se,
            "t": beta / se,
            "n": len(y),
            "n_symbols": len(np.unique(symbols)),
            "mean_exec_share": float(y.mean()),
            "r2": r2,
        }
    )


def symbol_month_frame() -> pd.DataFrame:
    panel = pd.read_parquet(PANEL)
    nmlo = panel.loc[panel["LotSizeFlag"].eq("ROUND") & panel["OrderType"].eq("LNNNN")].copy()
    g = (
        nmlo.groupby(["RptDate", "Symbol"], as_index=False)
        .agg(
            executed=("executed_qty", "sum"),
            covered=("CvrdOrderQty", "sum"),
            cancelled=("cancelled_qty", "sum"),
            residual=("residual_qty", "sum"),
            quintile=("liquidity_quintile", "first"),
            mid=("ExctdOrderMidPtAvg", "mean"),
            print_bench=("RegExctdOrderQty", "sum"),
        )
    )
    g = g.loc[g["covered"].gt(0) & g["quintile"].notna()].copy()
    g["exec_share"] = g["executed"] / g["covered"]
    g["cancel_share"] = g["cancelled"].clip(lower=0) / g["covered"]
    g["uncoded_share"] = g["residual"].clip(lower=0) / g["covered"]
    g["log_covered"] = np.log(g["covered"])
    g["subdollar"] = (g["mid"].notna() & (g["mid"] < 1)).astype(float)
    return g


def regressions_and_q5(g: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    g = g.copy()
    g["q2"] = (g["quintile"] == 2).astype(float)
    g["q3"] = (g["quintile"] == 3).astype(float)
    g["q4"] = (g["quintile"] == 4).astype(float)
    g["q5"] = (g["quintile"] == 5).astype(float)
    g["sep"] = (g["RptDate"] == 202609).astype(float)
    y = g["exec_share"].to_numpy()
    symbols = g["Symbol"].to_numpy()

    x_full = np.column_stack([np.ones(len(g)), g["q2"], g["q3"], g["q4"], g["q5"], g["log_covered"], g["sep"]])
    full = ols_clustered(y, x_full, symbols, ["const", "Q2", "Q3", "Q4", "Q5", "log_covered", "September"])
    full["spec"] = "with_log_covered"

    x_nolog = np.column_stack([np.ones(len(g)), g["q2"], g["q3"], g["q4"], g["q5"], g["sep"]])
    nolog = ols_clustered(y, x_nolog, symbols, ["const", "Q2", "Q3", "Q4", "Q5", "September"])
    nolog["spec"] = "without_log_covered"

    reg = pd.concat([full, nolog], ignore_index=True)

    comp = (
        g.groupby("quintile", as_index=False)
        .agg(
            n_symbol_months=("Symbol", "size"),
            n_symbols=("Symbol", "nunique"),
            mean_exec_share=("exec_share", "mean"),
            share_weighted_exec=("executed", "sum"),
            covered=("covered", "sum"),
            mean_log_covered=("log_covered", "mean"),
            median_covered=("covered", "median"),
            mean_mid=("mid", "mean"),
            median_mid=("mid", "median"),
            frac_subdollar=("subdollar", "mean"),
            mean_uncoded=("uncoded_share", "mean"),
            mean_cancel=("cancel_share", "mean"),
        )
    )
    comp["share_weighted_exec_share"] = comp["share_weighted_exec"] / comp["covered"]
    return reg, comp


def field_audit() -> pd.DataFrame:
    """Check residual identity and OrderType coverage on the cleaned panel."""
    panel = pd.read_parquet(PANEL)
    rl = panel.loc[panel["LotSizeFlag"].eq("ROUND")].copy()
    rl["residual_raw"] = rl["CvrdOrderQty"].fillna(0) - rl["executed_qty"].fillna(0) - rl["cancelled_qty"].fillna(0)
    rows = []
    for ot, label in (("LNNNN", "NMLO"), ("LYNYN", "IOC")):
        sub = rl.loc[rl["OrderType"].eq(ot)]
        covered = float(sub["CvrdOrderQty"].sum())
        exec_ = float(sub["executed_qty"].sum())
        cancel = float(sub["cancelled_qty"].sum())
        residual = float(sub["residual_qty"].clip(lower=0).sum())
        neg_resid = float((-sub["residual_raw"].clip(upper=0)).sum())
        rows.append(
            {
                "order_type": ot,
                "label": label,
                "rows": len(sub),
                "covered": covered,
                "executed": exec_,
                "cancelled": cancel,
                "uncoded_nonneg": residual,
                "negative_residual_mass": neg_resid,
                "exec_share": exec_ / covered if covered else np.nan,
                "uncoded_share": residual / covered if covered else np.nan,
                "identity_gap": covered - exec_ - cancel - residual + neg_resid,
            }
        )
    return pd.DataFrame(rows)


def two_panel_region() -> None:
    cm, cf = IEX["cm"], IEX["cf"]
    f_rec = IEX["f"]
    # Pooled uncoded share from venue summary if present, else known 0.958
    try:
        vs = pd.read_csv(TABLES / "venue_sample_summary.csv")
        iex = vs.loc[vs["venue"].eq("IEX")]
        covered = iex["nmlo_covered_shares"].sum()
        uncoded = iex["nmlo_uncoded_shares"].sum()
        f_scen = f_rec + (uncoded / covered)  # recorded + all uncoded as eventual fill scenario
    except Exception:
        f_scen = f_rec + 0.95775

    q_grid = np.linspace(0.01, 1, 120)
    cn_grid = np.linspace(cm + 0.5, 40, 100)
    cmap = ListedColormap(["#2c7bb6", "#ffffbf", "#d7191c"])
    norm = BoundaryNorm([-0.5, 0.5, 1.5, 2.5], cmap.N)

    def fill_z(f_use: float) -> np.ndarray:
        # Robust rejection: even q=1 cannot justify (f < p*).
        # Ambiguous: f >= p* but this cell's q*f < p*.
        # Preferred: q*f >= p*.
        Z = np.full((len(cn_grid), len(q_grid)), np.nan)
        for i, cn in enumerate(cn_grid):
            p_star = breakeven_execution_probability(cm, cf, cn)
            for j, q in enumerate(q_grid):
                if q * f_use >= p_star:
                    Z[i, j] = 2
                elif f_use < p_star:
                    Z[i, j] = 0
                else:
                    Z[i, j] = 1
        return Z

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4), sharey=True)
    panels = [
        (axes[0], f_rec, "A. Same-day recorded fill\n" + rf"$p=qf$ with $f={f_rec:.4f}$"),
        (
            axes[1],
            f_scen,
            "B. Hypothetical later-fill scenario\n"
            + rf"$f_{{\mathrm{{scen}}}}=f+\mathrm{{uncoded}}={f_scen:.3f}$",
        ),
    ]
    for ax, f_use, title in panels:
        Z = fill_z(f_use)
        im = ax.imshow(
            Z,
            origin="lower",
            aspect="auto",
            cmap=cmap,
            norm=norm,
            extent=[q_grid[0], q_grid[-1], cn_grid[0], cn_grid[-1]],
        )
        ax.set_xlabel(r"Unobserved executability $q$")
        ax.set_title(title, fontsize=10)
        ax.axhline(20, color="k", lw=0.6, ls="--", alpha=0.5)
    axes[0].set_ylabel(r"Stated missing-trade cost $C_n$ (bps)")
    cb = fig.colorbar(im, ax=axes, ticks=[0, 1, 2], fraction=0.03, pad=0.02)
    cb.ax.set_yticklabels(["Robust rejection\n($qf<p^*$ even at $q=1$)", "Ambiguous\n(needs high $q$)", r"$qf$ preferred"])
    fig.suptitle(rf"IEX completed-take region ($C_m={cm:.1f}$, $C_f={cf:.1f}$)", y=1.02, fontsize=11)
    fig.subplots_adjust(left=0.08, right=0.86, wspace=0.18, top=0.82, bottom=0.14)
    fig.savefig(FIGURES / "nmlo_decision_region.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)

    half = half_spread_sensitivity()
    half.to_csv(TABLES / "half_spread_sensitivity.csv", index=False)

    qd = quintile_dual_breakeven()
    qd.to_csv(TABLES / "quintile_dual_breakeven.csv", index=False)

    g = symbol_month_frame()
    reg, comp = regressions_and_q5(g)
    reg.to_csv(TABLES / "nmlo_fill_inference.csv", index=False)
    comp.to_csv(TABLES / "nmlo_fill_by_quintile_composition.csv", index=False)

    audit = field_audit()
    audit.to_csv(TABLES / "field_audit_iex_panel.csv", index=False)

    two_panel_region()

    print("HALF-SPREAD Cn=20")
    cols = [
        "venue",
        "spread_scenario",
        "cm",
        "cf",
        "pstar_certain",
        "pstar_uncertain",
        "reject_recorded_vs_certain_take",
        "reject_recorded_vs_uncertain_ioc",
        "ordering_holds",
        "note",
    ]
    print(half[[c for c in cols if c in half.columns]].to_string(index=False))
    print("\nQUINTILE DUAL Cn=20")
    print(
        qd[
            [
                "august_quintile",
                "cm",
                "cf",
                "f",
                "fm",
                "pstar_certain",
                "pstar_uncertain",
                "reject_recorded_vs_certain_take",
                "reject_recorded_vs_uncertain_ioc",
                "ordering_holds",
                "note",
            ]
        ].to_string(index=False)
    )
    print("\nREGRESSION")
    print(reg.to_string(index=False))
    print("\nQ COMPOSITION")
    print(comp.to_string(index=False))
    print("\nFIELD AUDIT")
    print(audit.to_string(index=False))


if __name__ == "__main__":
    main()
