"""
Unit tests for model.py.
The expected numbers are the hand-worked examples in docs/GUIDE.md (Section 7).
Run with:  python -m pytest
"""

import pytest

from model import (
    BASELINE_DESIGN, BEST_DESIGN, MODE_DIESEL, MODE_SALE, NEW_BLADE_DESIGN,
    annuity_factor, breakeven_unit_value, build_cash_flow, calc_npv, cumulative_discounted_costs,
    diesel_cost_per_kwh,
    diesel_pv_costs, evaluate, fmt_payback, fmt_usd, mv_of, relative_output, simple_payback,
    usable_kwh,
)

RATE, YEARS = 0.12, 10
CAPEX, OPEX = 40_000, 1_500


def test_report_ratios():
    base, new, best = mv_of(BASELINE_DESIGN), mv_of(NEW_BLADE_DESIGN), mv_of(BEST_DESIGN)
    assert best / base == pytest.approx(1.5255, abs=1e-4)
    assert new / base == pytest.approx(1.1168, abs=1e-4)
    assert best / new == pytest.approx(1.3660, abs=1e-4)
    # The percentages compound, they do not add.
    assert (new / base) * (best / new) == pytest.approx(best / base)


def test_relative_output_linear_and_quadratic():
    assert relative_output(209, 137, 1) == pytest.approx(1.5255, abs=1e-4)
    assert relative_output(209, 137, 2) == pytest.approx(2.327, abs=1e-3)


def test_annuity_factor():
    assert annuity_factor(RATE, YEARS) == pytest.approx(5.6502, abs=1e-4)


def test_npv_matches_manual_formula():
    cfs = [-100, 50, 60]
    expected = -100 + 50 / 1.1 + 60 / 1.1 ** 2
    assert calc_npv(0.10, cfs) == pytest.approx(expected)


def test_cash_flow_table_shape():
    cf = build_cash_flow(CAPEX, OPEX, 0.10, 10_000, YEARS)
    assert len(cf) == YEARS + 1
    assert cf["Net Cash Flow"].iloc[0] == -CAPEX
    assert cf["Net Cash Flow"].iloc[1] == pytest.approx(10_000 * 0.10 - OPEX)


def test_worked_example_electricity_sale():
    kwh = 50_000 * relative_output(209, 137, 1)
    assert kwh == pytest.approx(76_277, abs=1)
    r = evaluate(CAPEX, OPEX, 0.10, kwh, RATE, YEARS)
    assert r["annual_net"] == pytest.approx(6_128, abs=1)
    assert r["payback"] == pytest.approx(6.53, abs=0.01)
    assert r["npv"] == pytest.approx(-5_377, abs=2)
    be = breakeven_unit_value(CAPEX, OPEX, kwh, RATE, YEARS)
    assert be == pytest.approx(0.1125, abs=1e-4)
    # At the break-even price NPV is zero.
    assert evaluate(CAPEX, OPEX, be, kwh, RATE, YEARS)["npv"] == pytest.approx(0, abs=1e-6)


def test_worked_example_diesel_replacement():
    unit = diesel_cost_per_kwh(1.20, 3.0, 0.04)
    assert unit == pytest.approx(0.44)
    turbine = 18_000 * relative_output(209, 137, 1)
    used = usable_kwh(MODE_DIESEL, turbine, 40_000, 0.70)
    assert used == pytest.approx(27_460, abs=1)

    r = evaluate(CAPEX, OPEX, unit, used, RATE, YEARS)
    assert r["payback"] == pytest.approx(3.78, abs=0.01)

    pv = diesel_pv_costs(CAPEX, OPEX, 40_000, used, unit, RATE, YEARS)
    assert pv["diesel_only"] == pytest.approx(99_444, abs=2)
    assert pv["turbine_backup"] == pytest.approx(79_651, abs=2)
    assert pv["delta_npv"] == pytest.approx(19_793, abs=2)
    # ΔNPV from present costs equals the cash-flow NPV.
    assert pv["delta_npv"] == pytest.approx(r["npv"], abs=1e-6)
    assert pv["lcoe_diesel"] == pytest.approx(0.44, abs=0.005)
    assert pv["lcoe_turbine"] == pytest.approx(0.35, abs=0.005)

    be_unit = breakeven_unit_value(CAPEX, OPEX, used, RATE, YEARS)
    be_diesel_price = 3.0 * (be_unit - 0.04)
    assert be_diesel_price == pytest.approx(0.82, abs=0.01)


def test_cumulative_costs_end_at_present_costs():
    unit = diesel_cost_per_kwh(1.20, 3.0, 0.04)
    used = 27_460
    cum = cumulative_discounted_costs(CAPEX, OPEX, 40_000, used, unit, RATE, YEARS)
    pv = diesel_pv_costs(CAPEX, OPEX, 40_000, used, unit, RATE, YEARS)
    assert len(cum) == YEARS + 1
    assert cum["Diesel only"].iloc[0] == 0
    assert cum["Turbine + backup"].iloc[0] == CAPEX
    assert cum["Diesel only"].iloc[-1] == pytest.approx(pv["diesel_only"])
    assert cum["Turbine + backup"].iloc[-1] == pytest.approx(pv["turbine_backup"])


def test_usable_kwh_caps():
    assert usable_kwh(MODE_SALE, 99_999) == 99_999
    assert usable_kwh(MODE_DIESEL, 50_000, 40_000, 0.70) == pytest.approx(28_000)


def test_edge_cases():
    assert simple_payback(CAPEX, 0) is None
    assert simple_payback(CAPEX, -5) is None
    assert breakeven_unit_value(CAPEX, OPEX, 0, RATE, YEARS) is None


def test_formatters():
    assert fmt_usd(1234.5) == "$1,234" or fmt_usd(1234.5) == "$1,235"
    assert fmt_usd(-2040) == "-$2,040"
    assert fmt_payback(None) == "Never"
    assert fmt_payback(6.53) == "6.5 yrs"
