"""
VortexValue: From Experimental Evidence to Investment Decisions
================================================================
A Streamlit "investment feasibility" simulation that looks at laboratory measurements from a
TÜBİTAK 2204-A high-school research project on gravitational vortex turbines through an
investor's eyes (CAPEX, OPEX, cash flow, NPV, payback). Currency: USD.

PHILOSOPHY
----------
* The app does NOT say "you should invest". It asks: "UNDER WHICH ASSUMPTIONS does it make sense?"
* Multimeter mV readings are NOT watts or profit; they only show RELATIVE differences between designs.
* Every financial input is a user assumption. Each input carries a MEASURED / SOURCED / ASSUMPTION badge.
* Basic finance only: time value of money, NPV, simple payback. No LBO / macro model.

TWO VALUATION MODES
-------------------
1) Electricity sale   : The kWh produced by the turbine is sold to the grid or a buyer.
2) Diesel replacement : At an off-grid site, a turbine (+ backup generator) replaces a diesel generator.
                        Gain = avoided diesel cost. Output: ΔNPV and break-even diesel price.
Both modes share the same cash-flow engine; only the "value per kWh" differs.

LAYOUT
------
Sidebar : every assumption (visible from all tabs)
Tab 1   : Technical Due Diligence      (what the lab evidence proves)
Tab 2   : Financial Underwriting       (energy, cash flow, cost comparison)
Tab 3   : Sensitivity                  (price sweep, downside scenarios, all designs)
Tab 4   : Investment Brief             (decision metrics, executive summary, export)

Run:  streamlit run app.py
Pure calculation functions live in model.py.
"""

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from model import (
    BASELINE_DESIGN, BEST_DESIGN, EXPERIMENTS, HAS_NPF, MODE_DIESEL, MODE_SALE, NEW_BLADE_DESIGN,
    breakeven_unit_value, build_cash_flow, cumulative_discounted_costs, diesel_cost_per_kwh,
    diesel_pv_costs, evaluate, fmt_payback, fmt_usd, mv_of, relative_output, usable_kwh,
)


# =============================================================================
# 1. PAGE SETUP AND STYLING
# =============================================================================

st.set_page_config(page_title="VortexValue | Investment Feasibility", page_icon="🌀",
                   layout="wide", initial_sidebar_state="expanded")

st.markdown(
    """
    <style>
    .block-container {padding-top: 1.6rem; padding-bottom: 2.5rem; max-width: 1280px;}
    h1, h2, h3 {letter-spacing: -0.3px;}
    [data-testid="stSidebar"] {border-right: 1px solid rgba(120,130,150,.22);}
    /* Card-style metrics (work in both light and dark themes) */
    div[data-testid="stMetric"] {
        background: rgba(128,128,128,0.06);
        border: 1px solid rgba(128,128,128,0.28);
        border-radius: 12px; padding: 14px 18px;
    }
    .vv-kicker {font-size:.76rem; letter-spacing:.12em; text-transform:uppercase;
                color:#7C8DA8; font-weight:700; margin-bottom:-.6rem;}
    .subtitle {color:#7a808c; margin-top:-14px; font-size:1.0rem;}
    .vv-note {border-left:3px solid #2F6FED; padding:.6rem .9rem; margin:.2rem 0 .6rem 0;
              background:rgba(47,111,237,.07); border-radius:4px; font-size:.9rem;}
    .pill {display:inline-block; font-size:0.68rem; font-weight:700; letter-spacing:.4px;
           padding:1px 8px; border-radius:999px; margin-right:6px;}
    .pill-note {font-size:0.76rem; color:#7a808c;}
    .pill-top {display:inline-block; font-size:0.78rem; font-weight:600; padding:4px 12px;
               border-radius:999px; background:#FDE9B8; color:#7A4B00; float:right; margin-top:26px;}
    </style>
    """,
    unsafe_allow_html=True,
)

# Badge colours: (text, background)
BADGES = {
    "MEASURED":   ("#0F5F57", "#CDF3EE"),   # measured in the lab
    "SOURCED":    ("#1D4ED8", "#DBEAFE"),   # documented external source
    "ASSUMPTION": ("#8A4B08", "#FDE9B8"),   # user / analyst assumption
}


def badge(kind: str, note: str = "") -> None:
    """Places a MEASURED / SOURCED / ASSUMPTION badge under an input (transparency principle)."""
    fg, bg = BADGES[kind]
    st.markdown(
        f'<span class="pill" style="color:{fg};background:{bg}">{kind}</span>'
        f'<span class="pill-note">{note}</span>',
        unsafe_allow_html=True,
    )


def csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


mv_base = mv_of(BASELINE_DESIGN)


# =============================================================================
# 2. SIDEBAR — ALL ASSUMPTIONS (visible from every tab)
# =============================================================================
with st.sidebar:
    st.markdown("## 🌀 VortexValue")
    st.caption("Scenario assumptions · USD")

    mode = st.radio(
        "Valuation mode", [MODE_SALE, MODE_DIESEL],
        help="Sale: the electricity produced is sold. Diesel: replaces a diesel generator at an off-grid site.",
    )

    with st.expander("Design & energy", expanded=True):
        names = list(EXPERIMENTS["Design"])
        design = st.selectbox("Design to evaluate", names, index=names.index(BEST_DESIGN))
        badge("MEASURED", "mV value from the lab; not converted to watts")

        # In diesel mode the default output should stay below the demand cap (otherwise every design is
        # clipped to the same kWh and the mV difference disappears). Each mode remembers its own default via `key`.
        ref_default = 50_000 if mode == MODE_SALE else 18_000
        ref_kwh = st.slider(f"Reference design ({BASELINE_DESIGN}, {mv_base:.0f} mV) annual output (kWh)",
                            5_000, 500_000, ref_default, step=1_000, format="%d", key=f"ref_kwh_{mode}")
        badge("ASSUMPTION", "Derived from mV, not measured")

        exponent = st.radio(
            "mV → energy scaling assumption", [1, 2],
            format_func=lambda e: "Linear (∝ mV)" if e == 1 else "Quadratic (∝ mV²)",
            horizontal=True,
            help="The lab data does not determine this relationship. Try both.",
        )
        badge("ASSUMPTION", "Quadratic if P = V²/R at constant load")

    with st.expander("Investment", expanded=True):
        capex = st.slider("Turbine CAPEX ($)", 5_000, 250_000, 40_000, step=2_500, format="$%d",
                          help="One-off total cost of turbine, shaft, generator, installation and permits.")
        badge("ASSUMPTION", "No pilot cost data")

        opex = st.slider("Annual O&M OPEX ($/yr)", 0, 15_000, 1_500, step=250, format="$%d")
        badge("ASSUMPTION", "Maintenance, insurance, spare parts")

        years = st.slider("Analysis horizon (years)", 5, 20, 10, step=1)
        badge("ASSUMPTION", "Equipment lifetime not proven")

        rate_pct = st.slider("Discount rate (%)", 5, 20, 12, step=1,
                             help="The minimum annual return the investor requires for this risk.")
        badge("ASSUMPTION", "Choose based on risk and opportunity cost")
        rate = rate_pct / 100

    if mode == MODE_SALE:
        with st.expander("Electricity market", expanded=True):
            price = st.slider("Electricity sale price ($/kWh)", 0.02, 0.30, 0.10, step=0.01, format="$%.2f")
            badge("ASSUMPTION", "Check the current tariff against a source")
        price_now = price
        price_label = "Electricity price ($/kWh)"
        demand, cap = 0.0, 1.0            # not used in sale mode

        def unit_for(p):                  # value per kWh = sale price
            return p
    else:
        with st.expander("Off-grid diesel system", expanded=True):
            diesel_price = st.slider("Diesel price ($/L)", 0.50, 2.50, 1.20, step=0.05, format="$%.2f")
            badge("ASSUMPTION", "Replace with the current local price")
            kwh_per_l = st.slider("Generator efficiency (kWh/L)", 2.0, 4.0, 3.0, step=0.1, format="%.1f")
            badge("ASSUMPTION", "Typical range for small generators; verify")
            om_diesel = st.slider("Generator maintenance ($/kWh)", 0.00, 0.15, 0.04, step=0.01, format="$%.2f")
            badge("ASSUMPTION", "Oil, filters, servicing")
            demand = st.slider("Annual electricity demand (kWh)", 10_000, 200_000, 40_000, step=5_000, format="%d")
            badge("ASSUMPTION", "Site consumption")
            cap_pct = st.slider("Max. share of demand the turbine can cover (%)", 10, 100, 70, step=5)
            badge("ASSUMPTION", "Flow fluctuates; the backup generator produces the rest")
        cap = cap_pct / 100
        price_now = diesel_price
        price_label = "Diesel price ($/L)"

        def unit_for(p, k=kwh_per_l, om=om_diesel):   # value per kWh = avoided diesel cost
            return diesel_cost_per_kwh(p, k, om)

    st.caption("All financial inputs are illustrative assumptions until replaced with documented project data.")


# =============================================================================
# 3. CALCULATIONS (shared by every tab)
# =============================================================================
mv_sel = mv_of(design)
mult = relative_output(mv_sel, mv_base, exponent)
turbine_kwh = ref_kwh * mult
kwh_eff = usable_kwh(mode, turbine_kwh, demand, cap)

unit = unit_for(price_now)
cf_df = build_cash_flow(capex, opex, unit, kwh_eff, years)
annual_net = kwh_eff * unit - opex

base = evaluate(capex, opex, unit, kwh_eff, rate, years)
npv_value, payback = base["npv"], base["payback"]
be_unit = breakeven_unit_value(capex, opex, kwh_eff, rate, years)

# Break-even "price": $/kWh in sale mode, $/L in diesel mode
if be_unit is None:
    be_price = None
elif mode == MODE_SALE:
    be_price = be_unit
else:
    be_price = max(kwh_per_l * (be_unit - om_diesel), 0.0)
be_fmt = "undefined" if be_price is None else (f"${be_price:.2f}/kWh" if mode == MODE_SALE else f"${be_price:.2f}/L")

pv = diesel_pv_costs(capex, opex, demand, kwh_eff, unit, rate, years) if mode == MODE_DIESEL else None

price_word = "Electricity price" if mode == MODE_SALE else "Diesel price"
gain_label = "Annual net cash flow" if mode == MODE_SALE else "Annual net savings"
npv_label = "NPV" if mode == MODE_SALE else "ΔNPV vs diesel only"

# Downside scenarios (used in Tab 3 and the executive summary in Tab 4)
scenarios = {
    "Base case": (capex, 1.0),
    f"{price_word} −20%": (capex, 0.8),
    "CAPEX +30%": (capex * 1.3, 1.0),
    "Both": (capex * 1.3, 0.8),
}
rows = []
for name, (c, pm) in scenarios.items():
    r = evaluate(c, opex, unit_for(price_now * pm), kwh_eff, rate, years)
    rows.append({"Scenario": name, "CAPEX ($)": c, price_label: price_now * pm,
                 "Payback (yrs)": r["payback"], "NPV ($)": r["npv"]})
sens = pd.DataFrame(rows)
sens["Payback (yrs)"] = sens["Payback (yrs)"].astype(float)      # None -> NaN


# =============================================================================
# 4. HEADER
# =============================================================================
top_l, top_r = st.columns([4, 1])
with top_l:
    st.markdown('<div class="vv-kicker">From experimental evidence to investment decisions</div>',
                unsafe_allow_html=True)
    st.title("🌀 VortexValue")
    st.markdown('<p class="subtitle">Economic feasibility model for gravitational vortex turbines</p>',
                unsafe_allow_html=True)
with top_r:
    st.markdown('<span class="pill-top">Illustrative sample values</span>', unsafe_allow_html=True)

st.markdown(
    '<div class="vv-note"><b>Model boundary:</b> the laboratory readings are open-circuit voltages (mV). '
    'They show the <i>relative</i> difference between designs, not power, energy or profit. Turning them into '
    'annual kWh requires the labelled <b>ASSUMPTIONS</b> in the sidebar.</div>',
    unsafe_allow_html=True,
)

tab1, tab2, tab3, tab4 = st.tabs([
    "1 · Technical Due Diligence",
    "2 · Financial Underwriting",
    "3 · Sensitivity",
    "4 · Investment Brief",
])


# =============================================================================
# 5. TAB 1 — TECHNICAL DUE DILIGENCE
# =============================================================================
with tab1:
    st.header("Technical Due Diligence")
    st.markdown("An investor's first question: **\"What exactly does the evidence we have prove?\"** "
                "Below are the measurements from the TÜBİTAK 2204-A research report.")
    badge("MEASURED", "TÜBİTAK 2204-A report, Figures 6.1–6.7 · ~8.83 V vortex input · 10 cm immersion")

    show_fixed = st.checkbox(
        "Also show the unsuccessful 7th design from the report: Fixed-Shaft Dual Turbine (137 mV)",
        value=False,
        help="Two turbines on the same axis: the slower upper rotor slowed down the lower one, so there was no gain.",
    )
    data1 = EXPERIMENTS if show_fixed else EXPERIMENTS[EXPERIMENTS["Main_set"]]

    fig1 = px.bar(data1, x="Design", y="mV", text="mV", color="mV",
                  color_continuous_scale="Blues", range_color=[0, 250], template="plotly_white",
                  title="Multimeter reading by blade design (open-circuit voltage, mV)")
    fig1.update_traces(textposition="outside")
    fig1.update_layout(coloraxis_showscale=False, yaxis_title="Measured voltage (mV)",
                       xaxis_title="", height=460, yaxis_range=[0, 250])
    st.plotly_chart(fig1)

    st.warning(
        "Caution: these values are open-circuit voltages (mV). Calculating electrical power (watts) "
        "and commercial efficiency requires load and current (ampere) measurements. This chart only "
        "shows the relative difference between designs."
    )

    mv_best = mv_of(BEST_DESIGN)
    mv_new = mv_of(NEW_BLADE_DESIGN)
    ratio = mv_best / mv_base

    c1, c2, c3 = st.columns(3)
    c1.metric(f"Twin shaft / Twisted blade ({mv_best:.0f} / {mv_base:.0f})", f"{ratio:.4f}x",
              delta=f"+{(ratio - 1) * 100:.2f}% relative increase")
    c2.metric(f"New blade / Twisted ({mv_new:.0f} / {mv_base:.0f})", f"{mv_new / mv_base:.4f}x",
              delta=f"+{(mv_new / mv_base - 1) * 100:.2f}%")
    c3.metric(f"Twin shaft / New blade ({mv_best:.0f} / {mv_new:.0f})", f"{mv_best / mv_new:.4f}x",
              delta=f"+{(mv_best / mv_new - 1) * 100:.2f}%")
    st.caption("The report's 52.55% / 11.68% / 36.6% figures are these ratios. They are voltage ratios, "
               "not power or profit ratios. Note that they compound (1.1168 × 1.3660 = 1.5255); they do not add up.")

    with st.expander("🔍 Deeper check: was the power used to create the vortex really constant?"):
        d = data1.copy()
        d["Vortex input power (W) = V x A"] = d["Voltage_V"] * d["Current_A"]
        d["mV / input W"] = d["mV"] / d["Vortex input power (W) = V x A"]
        st.dataframe(d[["Design", "mV", "Voltage_V", "Current_A",
                        "Vortex input power (W) = V x A", "mV / input W"]].round(3), hide_index=True)
        st.markdown(
            "The report treats vortex power as \"constant\" (~8.3 W), but the current in the photos varies "
            "between 0.91 and 1.02 A. Does dividing each reading by its input power (last column) change the "
            "ranking? An investor would ask. "
            "*(Current values were read from the photos in the report; verify against your own lab records.)*"
        )


# =============================================================================
# 6. TAB 2 — FINANCIAL UNDERWRITING
# =============================================================================
with tab2:
    st.header("Financial Underwriting")
    st.caption(f"Mode: **{mode}** · Design: **{design}** · Change the assumptions in the sidebar.")

    st.warning("⚠️ **Estimated annual energy output is an ASSUMPTION derived from the mV value.** "
               "It is not measured. There is no direct scaling evidence between the lab scale (~8 W vortex) "
               "and a real vortex power plant (15–90 kW according to the source cited in the report).")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Selected design", f"{mv_sel:.0f} mV", delta=f"{mult:.3f}x reference")
    m2.metric("Turbine annual output", f"{turbine_kwh:,.0f} kWh")
    m3.metric(gain_label, fmt_usd(annual_net))
    m4.metric(f"{npv_label} ({rate_pct}%)", fmt_usd(npv_value))

    if mode == MODE_DIESEL:
        share = kwh_eff / demand
        if turbine_kwh > kwh_eff:
            st.caption(f"Turbine output ({turbine_kwh:,.0f} kWh) exceeds the maximum coverage share; "
                       f"only {kwh_eff:,.0f} kWh ({share * 100:.0f}% of demand) is used, the surplus has no value.")
        else:
            st.caption(f"The turbine covers {share * 100:.0f}% of demand; the backup generator supplies the rest.")

    # Cash-flow chart (both modes)
    plot_df = cf_df.melt(id_vars="Year", value_vars=["Net Cash Flow", "Cumulative Cash Flow"],
                         var_name="Series", value_name="USD")
    fig2 = px.line(plot_df, x="Year", y="USD", color="Series", markers=True, template="plotly_white",
                   title=f"{years}-year cash flow · {design}")
    fig2.add_hline(y=0, line_dash="dash", line_color="gray")
    fig2.update_layout(height=400, yaxis_title="USD", legend_title_text="",
                       legend=dict(orientation="h", y=-0.2))

    if mode == MODE_DIESEL:
        # Lifecycle cost comparison: diesel only vs turbine + backup
        cum = cumulative_discounted_costs(capex, opex, demand, kwh_eff, unit, rate, years)
        cum_long = cum.melt(id_vars="Year", var_name="Option", value_name="USD")
        fig_cum = px.line(cum_long, x="Year", y="USD", color="Option", markers=True, template="plotly_white",
                          title="Cumulative discounted lifecycle cost",
                          color_discrete_map={"Diesel only": "#8A8F98", "Turbine + backup": "#2F6FED"})
        fig_cum.update_layout(height=400, yaxis_title="Present cost (USD)", legend_title_text="",
                              legend=dict(orientation="h", y=-0.2))
        ch1, ch2 = st.columns(2)
        with ch1:
            st.plotly_chart(fig2)
        with ch2:
            st.plotly_chart(fig_cum)
        st.caption("Right chart: where the blue line ends below the grey one, the turbine option is cheaper over its "
                   "lifetime. The gap in the final year is the ΔNPV.")
    else:
        st.plotly_chart(fig2)

    st.info(f"**Transparent assumption list** — Mode: {mode} · {price_label}: {price_now:,.2f} · "
            f"CAPEX: {fmt_usd(capex)} · OPEX: {fmt_usd(opex)}/yr · Horizon: {years} yrs · "
            f"Discount rate: {rate_pct}% · Constant prices (no inflation) · No performance degradation · "
            "No tax, financing or decommissioning costs.")

    st.subheader("Cash flow table (USD)")
    table = cf_df.copy()
    for col in ["Revenue / Savings", "OPEX", "CAPEX", "Net Cash Flow", "Cumulative Cash Flow"]:
        table[col] = table[col].map(lambda v: f"{v:,.0f}")
    st.dataframe(table, hide_index=True)
    st.download_button("⬇ Download cash flow (CSV)", data=csv_bytes(cf_df.round(2)),
                       file_name="vortexvalue_cash_flow_usd.csv", mime="text/csv")


# =============================================================================
# 7. TAB 3 — SENSITIVITY
# =============================================================================
with tab3:
    st.header("Sensitivity")
    st.markdown("Does the decision change if the assumptions get worse?")

    # --- Price sweep: NPV (or ΔNPV) versus price ---
    st.subheader("Price sweep" if mode == MODE_SALE else "ΔNPV – diesel price sweep")
    grid = np.linspace(0.25 * price_now, 2.5 * price_now, 40)
    sweep = pd.DataFrame({price_label: grid,
                          "NPV": [evaluate(capex, opex, unit_for(g), kwh_eff, rate, years)["npv"] for g in grid]})
    fig_sw = px.line(sweep, x=price_label, y="NPV", template="plotly_white")
    fig_sw.add_hline(y=0, line_dash="dash", line_color="gray", annotation_text="NPV = 0")
    if be_price is not None and grid[0] <= be_price <= grid[-1]:
        fig_sw.add_vline(x=be_price, line_dash="dash", line_color="#E07A5F", annotation_text="Break-even")
    fig_sw.add_scatter(x=[price_now], y=[npv_value], mode="markers",
                       marker=dict(size=11, color="#D9534F"), name="Current assumption")
    fig_sw.update_layout(height=340, yaxis_title="ΔNPV ($)" if mode == MODE_DIESEL else "NPV ($)", showlegend=False)
    st.plotly_chart(fig_sw)
    st.caption("Red dot: current assumption. Above zero: the investment beats the required return"
               + (" (the turbine option is cheaper over its lifetime). Below: diesel is cheaper." if mode == MODE_DIESEL else "."))

    # --- Downside scenarios ---
    st.subheader("Downside scenarios")
    sc1, sc2 = st.columns([3, 2], gap="large")
    with sc1:
        show = sens.copy()
        show["CAPEX ($)"] = show["CAPEX ($)"].map(lambda v: f"{v:,.0f}")
        show[price_label] = show[price_label].map(lambda v: f"{v:.2f}")
        show["Payback (yrs)"] = show["Payback (yrs)"].map(lambda v: fmt_payback(None if pd.isna(v) else v))
        show["NPV ($)"] = show["NPV ($)"].map(fmt_usd)
        st.dataframe(show, hide_index=True)
        st.download_button("⬇ Download scenarios (CSV)", data=csv_bytes(sens.round(4)),
                           file_name="vortexvalue_sensitivity_usd.csv", mime="text/csv")
    with sc2:
        chart_df = sens.copy()
        chart_df["Payback (yrs)"] = chart_df["Payback (yrs)"].fillna(30)   # never pays back = show 30
        fig3 = px.bar(chart_df, x="Scenario", y="Payback (yrs)", template="plotly_white",
                      text=chart_df["Payback (yrs)"].round(1), title="Payback period by scenario")
        fig3.add_hline(y=years, line_dash="dash", line_color="gray", annotation_text=f"{years}-year horizon")
        fig3.update_traces(textposition="outside", marker_color="#2F6FED")
        fig3.update_layout(height=340, xaxis_title="", yaxis_title="Years")
        st.plotly_chart(fig3)

    # --- All designs ---
    with st.expander("How do all designs look under the same assumptions?"):
        comp = []
        for _, row in EXPERIMENTS.iterrows():
            t_kwh = ref_kwh * relative_output(row["mV"], mv_base, exponent)
            u_kwh = usable_kwh(mode, t_kwh, demand, cap)
            r = evaluate(capex, opex, unit, u_kwh, rate, years)
            comp.append({"Design": row["Design"], "mV": row["mV"],
                         "Usable kWh/yr (assumption)": f"{u_kwh:,.0f}",
                         "Payback": fmt_payback(r["payback"]), "NPV ($)": fmt_usd(r["npv"])})
        st.dataframe(pd.DataFrame(comp), hide_index=True)
        st.caption("All designs are assumed to have the same CAPEX. In reality, the extra cost of the twin-shaft "
                   "system (bearings, shaft, second generator) would increase CAPEX.")


# =============================================================================
# 8. TAB 4 — INVESTMENT BRIEF
# =============================================================================
with tab4:
    st.header("Investment Brief")
    st.caption("A decision-oriented summary of the current assumptions — not an investment recommendation.")

    left, right = st.columns([1, 1.4], gap="large")
    with left:
        st.subheader("Key decision metrics")
        k1, k2 = st.columns(2)
        k1.metric("Simple payback", fmt_payback(payback))
        k2.metric(f"{npv_label}", fmt_usd(npv_value), help=f"{rate_pct}% discount rate, {years} years")
        k3, k4 = st.columns(2)
        k3.metric(f"Break-even {price_word.lower()}", be_fmt,
                  delta=f"now ${price_now:.2f}" + ("/kWh" if mode == MODE_SALE else "/L"), delta_color="off")
        k4.metric(gain_label, fmt_usd(annual_net))
        if mode == MODE_DIESEL:
            st.caption(f"Present cost — diesel only {fmt_usd(pv['diesel_only'])} · turbine + backup "
                       f"{fmt_usd(pv['turbine_backup'])}. Lifetime cost per kWh — diesel only "
                       f"${pv['lcoe_diesel']:.2f} · turbine + backup ${pv['lcoe_turbine']:.2f}.")
        if not HAS_NPF:
            st.caption("numpy_financial not found; NPV was computed with the explicit formula (same result).")

    with right:
        st.subheader("Executive summary")
        w = sens.iloc[3]
        w_payback = None if pd.isna(w["Payback (yrs)"]) else w["Payback (yrs)"]
        worst_txt = (f"If CAPEX rises 30% and the {price_word.lower()} falls 20%, payback becomes "
                     f"{fmt_payback(w_payback)} and NPV {fmt_usd(w['NPV ($)'])}.")
        cond = f"if the {price_word.lower()} falls below **{be_fmt}**"

        if mode == MODE_SALE:
            head = (f"Under your current assumptions, this project pays for itself in **{fmt_payback(payback)}**, "
                    f"with an NPV of **{fmt_usd(npv_value)}** at a {rate_pct}% discount rate.")
        else:
            head = (f"Under your current assumptions, the turbine + backup generator option produces a ΔNPV of "
                    f"**{fmt_usd(npv_value)}** versus diesel only over a **{years}-year** horizon; "
                    f"payback is **{fmt_payback(payback)}**.")
        ok = payback is not None and npv_value > 0

        if payback is None:
            st.error(f"{head} Annual net cash flow is negative ({fmt_usd(annual_net)}), so the project cannot pay "
                     f"for itself. Required break-even value: **{be_fmt}**.")
        elif ok:
            st.success(f"{head} However, the investment loses its appeal {cond}. {worst_txt}")
        else:
            st.error(f"{head} This does not meet the {rate_pct}% return requirement. For the investment to make "
                     f"sense, the {price_word.lower()} must be at least **{be_fmt}**, or CAPEX must fall / output "
                     f"must rise. {worst_txt}")

    # --- Assumptions register ---
    st.subheader("Assumptions register")
    register = [
        ("Design", f"{design} ({mv_sel:.0f} mV)", "MEASURED"),
        ("Reference annual output", f"{ref_kwh:,.0f} kWh ({BASELINE_DESIGN})", "ASSUMPTION"),
        ("mV → energy scaling", "Linear (∝ mV)" if exponent == 1 else "Quadratic (∝ mV²)", "ASSUMPTION"),
        ("Turbine CAPEX", fmt_usd(capex), "ASSUMPTION"),
        ("Annual OPEX", f"{fmt_usd(opex)}/yr", "ASSUMPTION"),
        ("Horizon", f"{years} years", "ASSUMPTION"),
        ("Discount rate", f"{rate_pct}%", "ASSUMPTION"),
    ]
    if mode == MODE_SALE:
        register.append(("Electricity sale price", f"${price:.2f}/kWh", "ASSUMPTION"))
    else:
        register += [
            ("Diesel price", f"${diesel_price:.2f}/L", "ASSUMPTION"),
            ("Generator efficiency", f"{kwh_per_l:.1f} kWh/L", "ASSUMPTION"),
            ("Generator maintenance", f"${om_diesel:.2f}/kWh", "ASSUMPTION"),
            ("Annual demand", f"{demand:,.0f} kWh", "ASSUMPTION"),
            ("Max. turbine coverage", f"{cap_pct}%", "ASSUMPTION"),
        ]
    st.dataframe(pd.DataFrame(register, columns=["Item", "Value", "Type"]), hide_index=True)

    with st.expander("Read the model limitations"):
        st.markdown(
            "1. **mV is not power.** The readings are open-circuit voltages; watts need load and current measurements.\n"
            "2. **Lab-to-real-scale conversion is not proven** (~8 W lab vortex vs 15–90 kW real plants).\n"
            "3. **The twin shaft's extra cost, lifetime and maintenance are unknown**; all designs share one CAPEX.\n"
            "4. **Prices are constant;** no inflation, tax, financing, degradation or decommissioning.\n"
            "5. **Single readings per design;** no repeat measurements or standard deviation in the report.\n"
            "6. **The result is only as reliable as the assumptions you enter.**"
        )

    # --- Export ---
    export = pd.DataFrame(
        [("Currency", "USD"), ("Valuation mode", mode)]
        + [(item, value) for item, value, _ in register]
        + [
            ("Usable turbine output (kWh/yr)", round(kwh_eff)),
            (gain_label + " ($)", round(annual_net, 2)),
            ("Simple payback (yrs)", "" if payback is None else round(payback, 2)),
            (npv_label + " ($)", round(npv_value, 2)),
            (f"Break-even {price_word.lower()}", be_fmt),
        ],
        columns=["Metric", "Value"],
    )
    st.download_button("⬇ Download investment brief (CSV)", data=csv_bytes(export),
                       file_name="vortexvalue_investment_brief_usd.csv", mime="text/csv")

st.divider()
st.caption("VortexValue is an educational scenario model built on high-school laboratory data. Results depend on "
           "user-entered assumptions and are not a bankable feasibility study or investment advice.")
