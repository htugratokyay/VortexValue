"""
VortexValue core model
======================
Raw experimental data and pure calculation functions.

Nothing in this file depends on Streamlit, so every function can be imported and
tested on its own (see tests/test_model.py). The user interface lives in app.py.
"""

import numpy as np
import pandas as pd

# If numpy_financial is not installed, NPV is computed with the same formula by hand.
try:
    import numpy_financial as npf
    HAS_NPF = True
except ImportError:  # pragma: no cover - depends on the environment
    HAS_NPF = False


# =============================================================================
# 0. CONSTANTS AND RAW DATA
# =============================================================================

# Raw experimental data: TÜBİTAK 2204-A research report, Section 6 (Figures 6.1–6.7).
# All measurements: ~8.83 V vortex-motor supply voltage, blade immersed 10 cm into the vortex.
# "Current_A": power-supply current read from the photos in the report. This is the current
# CONSUMED to create the vortex, not the current produced by the turbine.
EXPERIMENTS = pd.DataFrame(
    [
        ("Flat Blade",                             105, 0.930, 8.83, True),
        ("Twisted Blade",                          137, 0.962, 8.83, True),
        ("4-Blade Vortex Rotor",                   153, 0.950, 8.83, True),
        ("5-Blade Vortex Rotor",                   148, 0.912, 8.83, True),
        ("Large 5-Blade Rotor",                    128, 0.937, 8.83, True),
        ("Independent Twin Shaft (Dual Turbine)",  209, 0.962, 8.82, True),
        # In the report but not in the main set of six: an unsuccessful design, shown optionally
        # for transparency.
        ("Fixed-Shaft Dual Turbine",               137, 1.024, 8.82, False),
    ],
    columns=["Design", "mV", "Current_A", "Voltage_V", "Main_set"],
)

BASELINE_DESIGN = "Twisted Blade"                          # Best reference design from literature: 137 mV
BEST_DESIGN = "Independent Twin Shaft (Dual Turbine)"
NEW_BLADE_DESIGN = "4-Blade Vortex Rotor"                  # Best single-turbine design: 153 mV

MODE_SALE = "Electricity sale"
MODE_DIESEL = "Diesel replacement"


def mv_of(design: str) -> float:
    """Measured open-circuit voltage (mV) of a design."""
    return float(EXPERIMENTS.loc[EXPERIMENTS["Design"] == design, "mV"].iloc[0])


# =============================================================================
# 1. PURE CALCULATION FUNCTIONS
# =============================================================================

def fmt_usd(x: float) -> str:
    """1234.5 -> '$1,235'   |   -2040 -> '-$2,040'"""
    return f"-${abs(x):,.0f}" if x < 0 else f"${x:,.0f}"


def fmt_payback(p) -> str:
    return "Never" if p is None else f"{p:.1f} yrs"


def relative_output(mv: float, ref_mv: float, exponent: float) -> float:
    """
    RELATIVE output multiplier of the selected design versus the reference design.
    exponent = 1 : output proportional to voltage            (mV ratio)
    exponent = 2 : output proportional to voltage squared    (P = V^2 / R, constant load)
    The lab data does NOT tell us which one is right; the user chooses.
    """
    return (mv / ref_mv) ** exponent


def diesel_cost_per_kwh(diesel_price: float, kwh_per_litre: float, om_per_kwh: float) -> float:
    """Cost of 1 kWh from a generator = fuel ($/L ÷ kWh/L) + generator maintenance ($/kWh)."""
    return diesel_price / kwh_per_litre + om_per_kwh


def usable_kwh(mode: str, turbine_kwh: float, demand: float = 0.0, coverage_cap: float = 1.0) -> float:
    """
    kWh that turns into revenue / savings.
    Sale mode: all output is sold. Diesel mode: the turbine can cover at most `coverage_cap`
    of demand (flow fluctuates; the backup generator produces the rest).
    """
    if mode == MODE_SALE:
        return turbine_kwh
    return min(turbine_kwh, demand * coverage_cap)


def build_cash_flow(capex: float, opex: float, unit_value: float,
                    kwh: float, years: int) -> pd.DataFrame:
    """
    Cash flow for years 0..years.
    Year 0 : -CAPEX
    Year t : (kWh x value per kWh) - OPEX
      * sale mode   : value per kWh = electricity sale price
      * diesel mode : value per kWh = avoided diesel cost
    Values are CONSTANT over the years (real analysis; no inflation).
    """
    year = np.arange(0, years + 1)
    gain = np.where(year == 0, 0.0, kwh * unit_value)
    opex_arr = np.where(year == 0, 0.0, opex)
    capex_arr = np.where(year == 0, capex, 0.0)
    net = gain - opex_arr - capex_arr
    return pd.DataFrame({
        "Year": year,
        "Revenue / Savings": gain,
        "OPEX": -opex_arr,
        "CAPEX": -capex_arr,
        "Net Cash Flow": net,
        "Cumulative Cash Flow": np.cumsum(net),
    })


def calc_npv(rate: float, cash_flows) -> float:
    """
    NPV = Σ CF_t / (1 + r)^t, t = 0, 1, 2, ...   (year 0 is not discounted)
    Uses numpy_financial if available, otherwise the same formula by hand.
    """
    cash_flows = np.asarray(cash_flows, dtype=float)
    if HAS_NPF:
        return float(npf.npv(rate, cash_flows))
    t = np.arange(len(cash_flows))
    return float(np.sum(cash_flows / (1 + rate) ** t))


def annuity_factor(rate: float, years: int) -> float:
    """Present value of a constant 1 USD per year: Σ 1/(1+r)^t, t = 1..years."""
    t = np.arange(1, years + 1)
    return float(np.sum(1 / (1 + rate) ** t))


def simple_payback(capex: float, annual_net: float):
    """Simple payback = CAPEX / annual net cash flow (undiscounted). None if net flow <= 0."""
    return None if annual_net <= 0 else capex / annual_net


def breakeven_unit_value(capex: float, opex: float, kwh: float, rate: float, years: int):
    """
    The "value per kWh" that makes NPV = 0.  NPV = -CAPEX + (kWh*u - OPEX)*AF = 0  =>
        u* = (CAPEX / AF + OPEX) / kWh
    Undefined (None) if kWh = 0.
    """
    if kwh <= 0:
        return None
    return (capex / annuity_factor(rate, years) + opex) / kwh


def evaluate(capex, opex, unit_value, kwh, rate, years) -> dict:
    """Indicators for a single scenario (used by the sensitivity table and the price sweep)."""
    cf = build_cash_flow(capex, opex, unit_value, kwh, years)
    annual_net = kwh * unit_value - opex
    return {
        "annual_net": annual_net,
        "payback": simple_payback(capex, annual_net),
        "npv": calc_npv(rate, cf["Net Cash Flow"].values),
    }


def diesel_pv_costs(capex, opex, demand, usable, unit_cost, rate, years) -> dict:
    """
    Present cost of the two options in diesel mode (costs, so counted as positive):
      Diesel only        = demand x cost per kWh x AF
      Turbine + backup   = CAPEX + (demand - turbine-covered kWh) x cost per kWh x AF + OPEX x AF
    ΔNPV = Diesel only - Turbine + backup   (> 0 means the turbine option is cheaper).
    This difference equals the cash-flow NPV (verified in the tests).
    """
    af = annuity_factor(rate, years)
    diesel_only = demand * unit_cost * af
    turbine_backup = capex + (demand - usable) * unit_cost * af + opex * af
    return {
        "diesel_only": diesel_only,
        "turbine_backup": turbine_backup,
        "delta_npv": diesel_only - turbine_backup,
        "lcoe_diesel": diesel_only / (demand * af),         # lifetime $/kWh
        "lcoe_turbine": turbine_backup / (demand * af),
    }


def cumulative_discounted_costs(capex, opex, demand, usable, unit_cost, rate, years) -> pd.DataFrame:
    """
    Year-by-year cumulative present cost of the two diesel-mode options (for the comparison chart).
      Diesel only      : 0 in year 0, then demand x cost per kWh each year
      Turbine + backup : CAPEX in year 0, then (uncovered kWh x cost per kWh + OPEX) each year
    The final row equals diesel_pv_costs(): the gap between the lines in the last year is ΔNPV.
    """
    year = np.arange(0, years + 1)
    discount = (1 + rate) ** -year.astype(float)
    diesel_annual = demand * unit_cost
    turbine_annual = (demand - usable) * unit_cost + opex
    diesel = np.cumsum(np.where(year == 0, 0.0, diesel_annual * discount))
    turbine = capex + np.cumsum(np.where(year == 0, 0.0, turbine_annual * discount))
    return pd.DataFrame({"Year": year, "Diesel only": diesel, "Turbine + backup": turbine})
