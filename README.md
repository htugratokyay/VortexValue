# 🌀 VortexValue
**From Experimental Evidence to Investment Decisions**

[![Tests](https://github.com/htugratokyay/VortexValue/actions/workflows/tests.yml/badge.svg)](https://github.com/htugratokyay/VortexValue/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Streamlit](https://img.shields.io/badge/built%20with-Streamlit-FF4B4B)

VortexValue is a Streamlit simulation that takes laboratory measurements from a high-school research
project on **gravitational vortex turbines** (TÜBİTAK 2204-A, Turkey's national high-school research
competition) and examines them the way an investor would: CAPEX, OPEX, cash flow, NPV and payback.
Currency: **USD**.

> This tool does not say "you should invest". It asks: **"Under which assumptions does the investment make sense?"**

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://vortexvalue.streamlit.app)

## Quick start

```bash
# 1) Clone
git clone https://github.com/htugratokyay/VortexValue.git
cd VortexValue

# 2) (Recommended) Create a virtual environment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 3) Install dependencies
python -m pip install -r requirements.txt

# 4) Launch the app
python -m streamlit run app.py
```

The app opens at `http://localhost:8501`. The light theme in `.streamlit/config.toml` is applied automatically.

### Run the tests

```bash
python -m pip install pytest
python -m pytest
```

The tests reproduce the hand-worked NPV examples in [docs/GUIDE.md](docs/GUIDE.md#7-worked-npv-examples-manual-check).
They also run automatically on every push through GitHub Actions.

### Deploy for free (Streamlit Community Cloud)

1. Push this repository to GitHub.
2. Go to [share.streamlit.io](https://share.streamlit.io), sign in with GitHub and click **Create app**.
3. Choose this repository, branch `main`, main file `app.py`, then **Deploy**.
4. Live demo of this repository: https://vortexvalue.streamlit.app

## Layout

All assumptions live in the **sidebar**, so they stay visible and editable from every tab.
Each input carries a **MEASURED / SOURCED / ASSUMPTION** badge.

| Tab | Contents |
|---|---|
| **1 · Technical Due Diligence** | mV chart, open-circuit warning, twin-shaft relative gain (209/137 = 1.5255), vortex input-power check |
| **2 · Financial Underwriting** | Energy derived from mV, cash-flow chart and table; in diesel mode, a cumulative lifecycle-cost comparison (diesel only vs turbine + backup) |
| **3 · Sensitivity** | NPV/ΔNPV price sweep with break-even marker, downside scenarios, all designs under the same assumptions |
| **4 · Investment Brief** | Key decision metrics, executive summary, assumptions register, limitations |

Cash flow, scenarios and the investment brief can each be downloaded as **CSV**.

## Two valuation modes

1. **Electricity sale:** the kWh produced is sold (gain = kWh × $/kWh).
2. **Diesel replacement:** at an off-grid site, a turbine plus a backup generator is compared against diesel only
   (gain = avoided diesel cost). Outputs: ΔNPV, break-even diesel price ($/L), lifetime $/kWh.

Both modes share the same cash-flow engine; only the "value per kWh" differs.

## The experimental data

| Design | Open-circuit voltage (mV) |
|---|---:|
| Flat Blade | 105 |
| Twisted Blade *(reference)* | 137 |
| 4-Blade Vortex Rotor | 153 |
| 5-Blade Vortex Rotor | 148 |
| Large 5-Blade Rotor | 128 |
| **Independent Twin Shaft (Dual Turbine)** | **209** |
| Fixed-Shaft Dual Turbine *(unsuccessful, optional)* | 137 |

All readings were taken at ~8.83 V vortex-motor supply with the blade immersed 10 cm.

## Honesty notes

- Every input is labelled **MEASURED / SOURCED / ASSUMPTION**. Currently all financial inputs are ASSUMPTIONS; they are illustrative values.
- The mV values are **open-circuit voltages**, not power (watts) or profit.
- Annual energy output is **not measured**; it is an assumption derived from the mV ratio (linear or quadratic).
- Scaling from the lab (~8 W vortex) to a real plant (15–90 kW) is not proven.
- Prices are constant; inflation, tax, financing and decommissioning costs are not included.
- There is **deliberately** no LBO or macroeconomic model.

## Project structure

```
VortexValue/
├── app.py                  # Streamlit user interface (sidebar + 4 tabs)
├── model.py                # Raw data + pure calculation functions (no Streamlit dependency)
├── tests/test_model.py     # Unit tests based on the worked examples
├── docs/GUIDE.md           # Detailed guide: logic, code walkthrough, finance glossary
├── requirements.txt        # Dependencies
├── .streamlit/config.toml  # Light theme
└── .github/workflows/      # CI: runs the tests on every push
```

## Further reading

See [docs/GUIDE.md](docs/GUIDE.md) for a line-by-line explanation of the code, the physics-to-finance bridge
(why mV ≠ W ≠ USD), a finance glossary, hand-worked NPV examples and a check of the figures in the original report.

## License

[MIT](LICENSE)
