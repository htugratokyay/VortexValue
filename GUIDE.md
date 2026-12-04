# VortexValue — Detailed Project Guide

*From Experimental Evidence to Investment Decisions*

Commands, libraries, the logic of the code, and a finance glossary: from the physics lab to the investment desk.

## Contents

1. [Project logic: from mV to an investment decision](#1-project-logic-from-mv-to-an-investment-decision)
2. [Installation and terminal commands](#2-installation-and-terminal-commands)
3. [Libraries and functions used](#3-libraries-and-functions-used)
4. [Anatomy of the code](#4-anatomy-of-the-code)
5. [The physics-to-finance bridge: why mV ≠ W ≠ USD](#5-the-physics-to-finance-bridge-why-mv--w--usd)
6. [Finance glossary](#6-finance-glossary)
7. [Worked NPV examples (manual check)](#7-worked-npv-examples-manual-check)
8. [Checking the report's data](#8-checking-the-reports-data)
9. [Experiments to try and questions to expect](#9-experiments-to-try-and-questions-to-expect)
10. [Common errors and fixes](#10-common-errors-and-fixes)

---

## 1. Project logic: from mV to an investment decision

VortexValue translates a laboratory measurement into the questions an investor asks. Before putting money
into a company or project, a private equity (PE) analyst takes it through three gates:

| Gate | Question | In the app |
|---|---|---|
| **Technical Due Diligence** | What exactly does the evidence show, and what does it not show? | Tab 1: mV chart + open-circuit warning + relative gain |
| **Financial Underwriting** | Under reasonable assumptions, how does money come in and go out? | Sidebar: CAPEX/OPEX/price/kWh sliders · Tab 2: cash flow and lifecycle-cost comparison |
| **Investment Decision & Sensitivity** | Does the decision change if the assumptions get worse? | Tab 3: price sweep, scenarios · Tab 4: payback, NPV, break-even price, executive summary |

The data flow in one line:

> mV (measurement) → relative output multiplier (assumption) → annual kWh (assumption) → revenue (kWh × price) →
> net cash flow (revenue − OPEX) → NPV and payback → decision text.

Only the first link in the chain is a measurement. Every other link is an assumption. The app's most
important feature is that it keeps this distinction visible on screen. The 209 mV reading in the report is
not, by itself, a reason to invest; but the finding that "the twin-shaft design produces 1.5255 times the voltage
of a single turbine" can be turned into an investment question with the right assumptions.

### Two valuation modes

| Mode | Where does the gain come from? | Main outputs |
|---|---|---|
| **Electricity sale** | The kWh produced is sold to a buyer or the grid: kWh × sale price ($/kWh). | Payback, NPV, break-even electricity price |
| **Diesel replacement** | At an off-grid site, a turbine (+ backup generator) replaces a diesel generator. Gain = avoided diesel cost. | ΔNPV (turbine + backup vs diesel only), break-even diesel price ($/L), lifetime $/kWh |

Both modes use the same cash-flow engine; the only difference is the "value per kWh": the sale price in sale
mode, and what the same kWh would have cost from the generator in diesel mode. This directly models the
investor's question: "What do I gain *compared with the alternative*?"

### Source / assumption badges

| Badge | Meaning | Example |
|---|---|---|
| **MEASURED** | Value measured in the lab. | mV readings of the blade designs |
| **SOURCED** | Value from a documented external source. Use it when you add a sourced number. | (not used for any input yet) |
| **ASSUMPTION** | Unverified value set by the analyst/user. | CAPEX, OPEX, prices, demand, coverage share, discount rate |

**Important:** no financial input is sourced yet, so they are all labelled ASSUMPTION. When you find a value
from a real source (a tariff, a supplier quote), change the badge to SOURCED and write the source in the badge note.

### Three core principles

- **Honesty:** the app does not say "investable"; it asks "under which assumptions does it make sense?"
- **Modesty:** no LBO, macro model or Monte Carlo. Only time value of money, NPV and simple payback.
- **Transparency:** every assumption is labelled in the interface; the mV → kWh conversion is left to the user and flagged with a warning.

---

## 2. Installation and terminal commands

Open a terminal (PowerShell or CMD on Windows, Terminal on macOS/Linux) in the project folder.

| Command | What it does | Why |
|---|---|---|
| `python --version` | Shows the installed Python version. | Python 3.10+ is required; 3.11+ recommended. |
| `python -m venv .venv` | Creates an isolated Python environment called `.venv`. | Keeps this project's libraries separate from other projects. |
| `source .venv/bin/activate` (Windows: `.venv\Scripts\activate`) | Activates the virtual environment; you'll see `(.venv)` at the prompt. | Subsequent `pip` commands install only into this environment. |
| `pip install -r requirements.txt` | Installs every library listed in `requirements.txt`. | All dependencies in one command. |
| `pip install numpy-financial` | Installs a single library. | Written with a hyphen to install; imported with an underscore (`numpy_financial`). |
| `pip list` | Lists installed libraries and versions. | Version checks while debugging. |
| `streamlit run app.py` | Starts a local web server and opens the app in the browser. | Address: `http://localhost:8501` |
| `Ctrl + C` | Stops the server in the terminal. | To close the app. |
| `streamlit run app.py --server.port 8502` | Starts on a different port. | If 8501 is busy. |
| `python -m pytest` | Runs the unit tests in `tests/`. | Confirms the calculations still match the worked examples. |
| `deactivate` | Leaves the virtual environment. | When you're done. |

**Note:** when you edit and save the code, Streamlit offers "Rerun" in the top-right corner. Choose "Always rerun"
to refresh automatically on every save.

### `requirements.txt` line by line

```text
streamlit>=1.50          # UI framework
pandas>=2.0              # Table (DataFrame) operations
numpy>=1.26              # Numerical arrays, sums and powers
plotly>=5.20             # Interactive charts (plotly.express lives here)
numpy-financial>=1.0.0   # NPV and similar finance functions
```

`>=` means "this version or newer". The comments are only for illustration; the real file has none.

---

## 3. Libraries and functions used

A library is a package of ready-made functions written by others. It is loaded with `import`, and `as` gives it a short alias.

```python
import numpy as np                # np.arange(), np.sum(), np.where(), np.cumsum()
import pandas as pd               # pd.DataFrame()
import plotly.express as px       # px.bar(), px.line()
import streamlit as st            # st.slider(), st.metric(), ...
import numpy_financial as npf     # npf.npv()
```

### 3.1 NumPy: fast maths on arrays of numbers

| Function | Meaning | Where in the project |
|---|---|---|
| `np.arange(0, 11)` | Array `[0, 1, …, 10]` (the end value is excluded, so write 11). | Year column |
| `np.where(cond, a, b)` | Picks `a` where the condition is true, otherwise `b`. Like Excel's IF. | Revenue = 0 in year 0, kWh × price afterwards |
| `np.cumsum(arr)` | Cumulative sum: `[a, a+b, a+b+c, …]` | Cumulative cash flow |
| `np.sum(arr)` | Sum of the array. | Manual NPV, `annuity_factor` |
| `np.asarray(x, dtype=float)` | Converts a list/Series to a float array. | Safeguards the input to the NPV function |
| `arr / (1+r)**t` | Element-wise (vectorised) operations; no loop needed. | Discounting: CF / (1+r)^t |

### 3.2 Pandas: the Python equivalent of an Excel sheet

| Function | Meaning | Where in the project |
|---|---|---|
| `pd.DataFrame(data, columns=[...])` | Creates a table of rows and columns. | `EXPERIMENTS` raw data, cash-flow table |
| `df["col"]` | Selects one column. | `cf_df["Net Cash Flow"]` |
| `df.loc[cond, "col"].iloc[0]` | Gets a value from the row that matches the condition. | Looking up a design's mV (`mv_of`) |
| `df[df["Main_set"]]` | Filtering: only rows where `Main_set` is True. | Tab 1 six/seven design toggle |
| `df.melt(id_vars, value_vars, ...)` | Converts a wide table to long form for charting. | Drawing net and cumulative lines on one chart |
| `df.iterrows()` | Iterates over rows one by one. | Comparison table of all designs |
| `df["x"].map(func)` | Applies a function to every value in a column. | Formatting numbers as `1,234,567` |
| `df.round(3)` | Rounds decimals. | Normalisation table |

### 3.3 Plotly Express: interactive charts in one line

| Function / parameter | Meaning |
|---|---|
| `px.bar(df, x=, y=, text=, color=)` | Bar chart. `text` = value label; `color` = colour-scale variable. Tabs 1 and 3. |
| `px.line(df, x=, y=, color=, markers=True)` | Line chart; `color="Series"` draws one line per series. Tab 2 cash flow. |
| `fig.add_hline(y=0, line_dash="dash")` | Horizontal reference line. Where the cumulative line crosses 0 = payback. |
| `fig.update_traces(textposition="outside")` | Puts bar labels above the bars. |
| `fig.update_layout(height=, yaxis_title=, ...)` | Appearance: titles, axes, size, legend. |
| `st.plotly_chart(fig)` | Shows the figure in the Streamlit page (full width by default). |

### 3.4 numpy_financial: finance functions

`npf.npv(rate, values)` returns the net present value of a list of cash flows. **Careful:** Excel's `NPV()`
treats the first value as year 1; `numpy_financial` treats it as year 0 (not discounted). Because year 0 holds
−CAPEX in this project, the `numpy_financial` behaviour is the correct one. If the library isn't installed, the
code automatically applies the same formula by hand:

```python
try:
    import numpy_financial as npf
    HAS_NPF = True
except ImportError:          # don't crash if the library is missing
    HAS_NPF = False
```

### 3.5 Streamlit: from Python to a web interface

Streamlit reads your script top to bottom and draws each element in order. When a slider moves, the whole
script reruns and the screen updates with the new values. That's how you build an interactive dashboard
without knowing HTML/JavaScript.

| Component | Meaning | Where in the project |
|---|---|---|
| `st.set_page_config(...)` | Page title, icon, wide layout. Must be the first Streamlit command. | Top of `app.py` |
| `st.title / header / subheader` | Heading hierarchy. | All tabs |
| `st.markdown(text, unsafe_allow_html=True)` | Formatted text; allows HTML/CSS. | Card-style metrics, badges |
| `st.tabs([...])` | Tabs; a `with tab1:` block defines that tab's content. | The four main tabs |
| `with st.sidebar:` | Everything in the block goes to the left sidebar. | All assumption sliders |
| `st.download_button(...)` | Lets the user download data (here as CSV). | Cash flow, scenarios, investment brief |
| `st.columns([1, 2])` | Side-by-side columns (by ratio). | Metric cards, chart pairs |
| `st.slider(label, min, max, default, step=)` | Slider; returns the selected value. | CAPEX, OPEX, price, kWh, discount rate |
| `st.selectbox / st.radio / st.checkbox` | Dropdown / option buttons / checkbox. | Design choice, linear vs quadratic, show 7th design |
| `st.metric(label, value, delta=)` | Large number card; `delta` is the small green/red arrow. | Twin shaft 1.5255x; payback; NPV |
| `st.warning / info / success / error` | Yellow / blue / green / red message boxes. | Open-circuit warning; executive summary |
| `st.dataframe(df, hide_index=True)` | Scrollable, sortable table. | Cash flow and sensitivity tables |
| `st.expander("title")` | Hidden section that opens on click. | Normalisation check, design comparison |
| `st.caption(...)` | Small grey note. | Warning notes |
| `key=` parameter | Gives a widget a unique identity; different key = different state. | Separate default output per mode |
| `badge(kind, note)` | Helper written for this project: draws a MEASURED/SOURCED/ASSUMPTION badge. | Every input |

---

## 4. Anatomy of the code

The project is split so that the calculations can be tested without the interface:

| File / section | Contents | Why |
|---|---|---|
| `model.py` §0 Constants and raw data | `EXPERIMENTS` table (mV, current, voltage), reference design, mode names | Raw data lives in one place; no magic numbers in the code. |
| `model.py` §1 Pure functions | `relative_output`, `build_cash_flow`, `calc_npv`, `annuity_factor`, `simple_payback`, `breakeven_unit_value`, `evaluate`, diesel functions (incl. `cumulative_discounted_costs`), formatters | No Streamlit dependency; testable on their own. |
| `app.py` §1 Page setup | `set_page_config`, CSS, badges | Professional dashboard look. |
| `app.py` §2 Sidebar | Every assumption slider with its badge | Inputs visible from every tab. |
| `app.py` §3 Calculations | Energy, cash flow, NPV, break-even, scenarios | Computed once, shared by all tabs. |
| `app.py` §4 Header | Kicker, title, model-boundary note | States the limits up front. |
| `app.py` §5 Tab 1 | Bar chart, warning, metrics, normalisation | The limits of the technical evidence. |
| `app.py` §6 Tab 2 | kWh derivation, cash-flow table and chart, lifecycle-cost chart | Where money in and out is shown. |
| `app.py` §7 Tab 3 | Price sweep, downside scenarios, all designs | Stress-testing the decision. |
| `app.py` §8 Tab 4 | Decision metrics, executive summary, assumptions register, CSV export | The decision layer. |
| `tests/test_model.py` | Unit tests reproducing Section 7 | Catches calculation errors automatically. |

### 4.1 `relative_output`: from mV to a relative output multiplier

```python
def relative_output(mv, ref_mv, exponent):
    return (mv / ref_mv) ** exponent
```

Assumes how many times more the selected design produces than the reference (Twisted Blade, 137 mV).
`exponent = 1`: output directly proportional to voltage. `exponent = 2`: output proportional to voltage squared
(P = V²/R at constant resistance). The lab data doesn't say which is right, so it's left to the user.

| Design | mV / 137 | Linear (exp. 1) | Quadratic (exp. 2) |
|---|---:|---:|---:|
| 4-Blade Vortex Rotor (153 mV) | 1.1168 | 1.117x | 1.247x |
| Independent Twin Shaft (209 mV) | 1.5255 | 1.526x | 2.327x |

> **Lesson:** the same 209 mV can mean 53% or 133% more energy depending on the scaling assumption. This
> uncertainty is bigger than anything in the financial model. That's why an investor asks: "Where is the watt measurement?"

### 4.2 `build_cash_flow`: building the cash-flow table

```python
year      = np.arange(0, years + 1)                    # 0, 1, ..., 10
gain      = np.where(year == 0, 0.0, kwh * unit_value) # no revenue in year 0
opex_arr  = np.where(year == 0, 0.0, opex)
capex_arr = np.where(year == 0, capex, 0.0)            # CAPEX only in year 0
net       = gain - opex_arr - capex_arr                # net cash flow
cumulative = np.cumsum(net)                            # cumulative
```

In year 0 money only goes out (−CAPEX). In years 1–10, revenue − OPEX comes in each year. The year in which the
cumulative row crosses zero is the year the investment pays back.

### 4.3 `calc_npv` and `annuity_factor`

```python
def calc_npv(rate, cash_flows):
    cash_flows = np.asarray(cash_flows, dtype=float)
    if HAS_NPF:
        return float(npf.npv(rate, cash_flows))
    t = np.arange(len(cash_flows))                     # 0, 1, 2, ...
    return float(np.sum(cash_flows / (1 + rate) ** t))

def annuity_factor(rate, years):
    t = np.arange(1, years + 1)
    return float(np.sum(1 / (1 + rate) ** t))          # present value of 1 USD per year
```

The annuity factor answers: "If I receive 1 USD every year for 10 years, what is that worth today?" At 12% over
10 years it is **5.6502**. When the annual flow is constant, NPV = −CAPEX + annual net × factor, and the
break-even formula follows from this.

### 4.4 `simple_payback` and `breakeven_unit_value`

```python
def simple_payback(capex, annual_net):
    return None if annual_net <= 0 else capex / annual_net   # None = never pays back

def breakeven_unit_value(capex, opex, kwh, rate, years):
    if kwh <= 0:
        return None
    return (capex / annuity_factor(rate, years) + opex) / kwh  # value per kWh that makes NPV = 0
```

Derivation: NPV = −CAPEX + (kWh·p − OPEX)·AF = 0 → **p\* = (CAPEX/AF + OPEX)/kWh**. This is the X in the
executive summary's sentence "if the electricity price falls below X, the investment loses its appeal".

### 4.5 `evaluate`: one scenario package for sensitivity

`evaluate(capex, opex, unit_value, kwh, rate, years)` returns a dictionary: annual net, payback, NPV. The
sensitivity table and the price sweep call it repeatedly (base, price −20%, CAPEX +30%, both). Turning repeated
code into a function (DRY: Don't Repeat Yourself) reduces the risk of errors.

### 4.6 Diesel-mode functions

```python
def diesel_cost_per_kwh(diesel_price, kwh_per_litre, om_per_kwh):
    return diesel_price / kwh_per_litre + om_per_kwh            # $/L ÷ kWh/L + maintenance

def usable_kwh(mode, turbine_kwh, demand, coverage_cap):
    if mode == MODE_SALE: return turbine_kwh                    # everything is sold
    return min(turbine_kwh, demand * coverage_cap)              # demand cap in diesel mode

def diesel_pv_costs(capex, opex, demand, usable, unit_cost, rate, years):
    af = annuity_factor(rate, years)
    diesel_only    = demand * unit_cost * af
    turbine_backup = capex + (demand - usable) * unit_cost * af + opex * af
    ...  # delta_npv = diesel_only - turbine_backup
```

The generator's cost per kWh = fuel ($/L ÷ kWh/L) + maintenance. Because flow fluctuates, the turbine covers at
most the coverage share of demand (default 70%); the backup generator produces the rest. The present cost of both
options is computed, and the difference is ΔNPV: above zero means the turbine option is cheaper over its lifetime.
This ΔNPV is identical to the NPV from the cash-flow table; the tests check both routes.

> **Why a demand cap?** Without it, once turbine output exceeded demand, the surplus kWh would also count as
> "savings", but at an off-grid site unusable energy creates no value. That's also why the default output is lower
> in diesel mode (18,000 kWh): otherwise every design would hit the cap and the mV difference would vanish.

### 4.7 Python syntax: beginner tips

| Construct | Example | Meaning |
|---|---|---|
| f-string | `f"${price:.2f}/kWh"` | Puts a variable inside text; `:.2f` = two decimals. |
| lambda | `lambda v: f"{v:,.0f}"` | One-line anonymous function; used with `map()`. |
| dictionary | `{"payback": 6.5, "npv": -5377}` | Key–value pairs; read with `r["npv"]`. |
| `None` | `return None` | "No value". Here it means "never pays back". |
| `with ...:` | `with tab1:` | Every output in the block goes to that tab. |
| `try / except` | `try: import ...` | If something fails, take an alternative path instead of crashing. |
| USD format | `f"${x:,.0f}"` | 1234567 → $1,234,567. Negatives get `-$` (see `fmt_usd`). |

---

## 5. The physics-to-finance bridge: why mV ≠ W ≠ USD

| Concept | Definition | Why it matters |
|---|---|---|
| **Voltage (V)** | Energy difference per unit charge. A multimeter measures this. | The quantity measured in the report (mV). |
| **Current (A)** | Charge passing per unit time. | The 0.91–1.02 A in the report is the current *consumed* to make the vortex, not produced. |
| **Power (W)** | P = V × I. The rate at which energy is produced. | Revenue comes from kWh, and kWh from power × time; mV alone isn't enough. |
| **Open-circuit voltage** | Voltage read when no current is drawn (no load). | With no load, P = V × 0 = 0. So an mV reading is not power. |
| **Load** | The resistance/device the generator supplies. | Voltage drops when a load is connected; the real power curve must be measured separately. |
| **Power at constant load** | P = V² / R | The justification for the exponent = 2 scenario. |
| **Efficiency (η)** | Energy out / energy in. | ~8.3 W is spent driving the vortex; net gain only makes sense compared with output power. |
| **kWh** | 1 kW for 1 hour = 1000 W × 3600 s = 3.6 MJ. | The unit of electricity sales. |

> **Investor sentence:** "These measurements show that the ranking between designs is consistent. The ranking is
> proven; real power, scale and cost are not yet proven. The next step is a P(V, I) measurement under load."

---

## 6. Finance glossary

### 6.1 Core cash-flow terms

| Term | Explanation | In the project |
|---|---|---|
| **CAPEX** (Capital Expenditure) | One-off investment to build the asset: turbine, shaft, generator, construction, permits. | Slider; −CAPEX in year 0. Default $40,000. |
| **OPEX** (Operating Expenditure) | Recurring annual operating/maintenance costs. | Slider; deducted every year. Default $1,500/yr. |
| **Revenue** | Electricity sold: kWh × unit price. (Diesel mode: avoided diesel cost = savings.) | `kwh × unit_value` |
| **Net cash flow** | Money in − money out in a year. | Revenue − OPEX (−CAPEX in year 0) |
| **Cumulative cash flow** | Running total of net flows since the start. | Second line on the chart; crosses 0 at payback |
| **Horizon** | The period the analysis covers. | Slider, 5–20 years (default 10) |
| **Decommissioning** | Cost of removing the plant and restoring the site at end of life. | Not in the model; listed as a limitation. |
| **Depreciation** (accounting) | Spreading an asset's cost over years. Not the same as "paying back". | Not used. |

### 6.2 Time value of money and NPV

| Term | Explanation | Formula / example |
|---|---|---|
| **Time value of money** | 100 USD today is worth more than 100 USD in a year, because today's money can be invested. | PV = FV / (1+r)^t |
| **Discount rate** | The rate used to bring future money to today; the minimum return the investor requires for the risk. | Slider: 5–20% |
| **Present value (PV)** | Today's equivalent of future money. | At 12%, 112 USD in a year = 100 USD today |
| **NPV** (Net Present Value) | Sum of all cash flows discounted to today. NPV > 0: beats the required return. NPV < 0: doesn't. | NPV = Σ CF_t / (1+r)^t, t = 0..N |
| **Annuity factor** | Present value of a constant 1 USD per year. | 12%, 10 years: 5.6502 |
| **Hurdle rate** | The minimum return the investor wants from the project; usually the discount rate. | Slider value |
| **IRR** (Internal Rate of Return) | The discount rate that makes NPV exactly zero. Not used here (modesty), but core PE vocabulary. | `npf.irr()` |
| **Discounted payback** | Payback computed with discounted flows; longer than simple payback. | Not included; an extension idea |

### 6.3 Decision criteria

| Term | Explanation | Strengths / weaknesses |
|---|---|---|
| **Simple payback** | CAPEX / annual net cash flow. How many years until the money comes back. | + Easy to understand. − Ignores time value and flows after payback. |
| **Break-even price** | The electricity price that makes NPV = 0. | + Directly answers "how much of a price drop can it absorb?" |
| **Sensitivity analysis** | Change one assumption and see how much the result moves. | Answers "which assumption is most critical?" |
| **Scenario analysis** | Worsen/improve several assumptions together. | The "Both" scenario does this. |
| **Base / downside / upside case** | Standard structure in PE investment memos. | |
| **Margin of safety** | How wrong the assumptions can be before the decision flips. | Gap between break-even price and current price. |

### 6.4 Energy and market terms

| Term | Explanation |
|---|---|
| **Unit electricity price ($/kWh)** | Revenue from sales. Tariffs change often; check current values against a source. The default $0.10/kWh is a teaching example, not a claim about any current tariff. |
| **Capacity factor** | Share of nameplate output a plant actually produces over a year. For a vortex turbine it depends on water flow and head. |
| **LCOE** | Levelized Cost of Energy: total lifetime cost ÷ total energy ($/kWh). Shown as "lifetime cost per kWh" in diesel mode. |
| **Nominal vs real** | Nominal: money with inflation; real: constant purchasing power. The model works in real/constant prices; in high-inflation economies a real-world model must handle this explicitly. |
| **Performance degradation** | Loss of equipment efficiency over the years. Not modelled (limitation). |
| **Off-grid site** | A site not connected to the national grid that makes its own electricity, usually with a diesel generator. |
| **Avoided cost** | The cost of the diesel not burned thanks to the turbine. Used instead of "revenue" in diesel mode. |
| **Backup generator** | Runs when the turbine can't cover demand; needed for reliability. |
| **Coverage share** | Percentage of demand met by the turbine; default upper limit 70%. |
| **ΔNPV** | NPV difference between two options: (diesel-only cost) − (turbine + backup cost). Positive = turbine option cheaper. |
| **Break-even diesel price** | Diesel price ($/L) that makes ΔNPV zero. Below it, the turbine option loses its appeal. |
| **Price taker** | A producer who cannot influence the market price. Realistic for a small producer. |

### 6.5 Private equity and analyst vocabulary

| Term | Explanation |
|---|---|
| **Private Equity (PE)** | Funds that invest in companies/projects not traded on a stock exchange: buy, improve, sell years later. |
| **Due Diligence** | Detailed pre-investment review: technical, financial, legal. Tab 1 is the technical part. |
| **Underwriting** | Assessing an investment's risk and return under assumptions, i.e. "on what terms would I put money in?" Tab 2. |
| **Capital allocation** | Deciding which project limited capital goes to. The investor's real job. |
| **Feasibility** | Whether a project is technically and economically viable. |
| **LBO** | Leveraged Buyout: acquiring a company financed with debt. Deliberately absent here. |
| **Valuation** | Finding an asset's present value. NPV is a valuation method. |
| **DCF** | Discounted Cash Flow: valuing by discounting future cash flows. The NPV here is a mini-DCF. |
| **Risk premium** | Extra return demanded on top of the risk-free rate. Technology and scale uncertainty push the discount rate up. |
| **Pilot / Proof of Concept (PoC)** | A small-scale, real-conditions trial. The first step from a lab result like this one towards investment. |

---

## 7. Worked NPV examples (manual check)

Step-by-step calculation for the Independent Twin Shaft design with the default values (the numbers you see
when you open the app). These numbers are verified automatically by `tests/test_model.py`.

### 7.1 Electricity sale mode

**Inputs:** CAPEX $40,000 · OPEX $1,500/yr · price $0.10/kWh · reference 50,000 kWh · linear scaling · 12% · 10 years

| Step | Calculation | Result |
|---|---|---:|
| 1. Relative multiplier | 209 / 137 | 1.5255 |
| 2. Annual output | 50,000 × 1.5255 | 76,277 kWh |
| 3. Annual revenue | 76,277 × 0.10 | $7,628 |
| 4. Annual net flow | 7,628 − 1,500 | $6,128 |
| 5. Simple payback | 40,000 / 6,128 | 6.53 years |
| 6. Annuity factor (12%, 10 yrs) | Σ 1/1.12^t, t = 1..10 | 5.6502 |
| 7. Present value of inflows | 6,128 × 5.6502 | $34,623 |
| 8. NPV | −40,000 + 34,623 | **−$5,377** |
| 9. Break-even price | (40,000 / 5.6502 + 1,500) / 76,277 | ≈ $0.1125/kWh |

> **Interpretation:** payback is 6.5 years (inside the 10-year horizon), yet NPV is negative, because for an
> investor demanding 12%, delayed money is worth less. A classic example of why simple payback and NPV must be read
> together. At $0.1125/kWh instead of $0.10, the project breaks even at 12%: the case is very sensitive to the price assumption.

### 7.2 Diesel replacement mode

**Inputs:** demand 40,000 kWh/yr · diesel $1.20/L · 3.0 kWh/L · generator maintenance $0.04/kWh · coverage cap 70% ·
reference output 18,000 kWh (diesel-mode default) · CAPEX $40,000 · OPEX $1,500 · 12% · 10 years · twin shaft (209 mV)

| Step | Calculation | Result |
|---|---|---:|
| 1. Generator cost per kWh | 1.20 / 3.0 + 0.04 | $0.44/kWh |
| 2. Turbine output | 18,000 × 1.5255 | 27,460 kWh |
| 3. Usable kWh | min(27,460 ; 40,000 × 0.70 = 28,000) | 27,460 kWh (69% of demand) |
| 4. Annual savings | 27,460 × 0.44 | $12,082 |
| 5. Annual net | 12,082 − 1,500 | $10,582 |
| 6. Simple payback | 40,000 / 10,582 | 3.78 years |
| 7. Diesel only (present cost) | 40,000 × 0.44 × 5.6502 | $99,444 |
| 8. Turbine + backup (present cost) | 40,000 + (40,000 − 27,460) × 0.44 × 5.6502 + 1,500 × 5.6502 | $79,651 |
| 9. ΔNPV | 99,444 − 79,651 | **+$19,793** |
| 10. Cross-check | −40,000 + 10,582 × 5.6502 | +$19,793 (same) |
| 11. Break-even diesel price | 3.0 × [(40,000 / 5.6502 + 1,500) / 27,460 − 0.04] | ≈ $0.82/L |
| 12. Lifetime $/kWh | 99,444 / (40,000 × 5.6502) ; 79,651 / (40,000 × 5.6502) | $0.44 ; $0.35 |

> **Interpretation:** the same turbine has a positive ΔNPV where diesel costs $1.20/L; if diesel falls below
> $0.82/L, the investment loses value. The same $40,000 CAPEX gives a negative NPV in sale mode but a positive one
> in diesel mode: same project, different alternative. The investor's real question is not "is the turbine good?"
> but "compared with what?"

Reproduce these tables yourself by moving the sliders: drop CAPEX to $35,000 or switch modes.

---

## 8. Checking the report's data

The data was compared against Figures 6.1–6.7 and Section 7 of the report. Current values were read from the
power-supply display in the experiment photos; confirm them against your own lab notebook.

| Design | mV | V | A | Input W (V×A) | mV / W |
|---|---:|---:|---:|---:|---:|
| Flat Blade | 105 | 8.83 | 0.930 | 8.21 | 12.79 |
| Twisted Blade | 137 | 8.83 | 0.962 | 8.49 | 16.13 |
| 4-Blade Vortex Rotor | 153 | 8.83 | 0.950\* | 8.39 | 18.24 |
| 5-Blade Vortex Rotor | 148 | 8.83 | 0.912 | 8.05 | 18.38 |
| Large 5-Blade Rotor | 128 | 8.83 | 0.937 | 8.27 | 15.47 |
| Fixed-Shaft Dual Turbine (7th) | 137 | 8.82 | 1.024 | 9.03 | 15.17 |
| Independent Twin Shaft | 209 | 8.82 | 0.962 | 8.48 | 24.63 |

\* The ammeter display for the 4-blade design isn't fully legible in the photo; ~0.95 A was used.

### Checking the report's percentages

| Report claim | Recalculation | Status |
|---|---|---|
| New blade is 11.68% better than twisted | 153 / 137 = 1.1168 | ✓ Correct |
| Twin shaft is 36.6% better than the best single turbine (153) | 209 / 153 = 1.3660 | ✓ Correct |
| Total increase 52.55% (209 / 137) | 209 / 137 = 1.5255 | ✓ Correct |
| Note: 11.68% and 36.6% cannot be added | 1.1168 × 1.3660 = 1.5255 | It's a compound multiplier; the total is 52.55%, not 48.28%. State that it's multiplicative. |
| 5-blade is 3.38% lower than 4-blade | 5 / 153 = 3.27%; 5 / 148 = 3.38% | 3.38% comes from dividing by the 5-blade value. State the base (denominator). |
| Large 5-blade lower than 5-blade | 128 / 148 = 0.865 | 13.5% loss when the size grows: "bigger" is not "better". |

### What these data can and cannot support

- **Can conclude:** the design ranking under identical conditions: independent twin shaft > 4-blade > 5-blade > twisted > large 5-blade > flat.
- **Can conclude:** the fixed-shaft dual turbine gave no gain (137 mV); the independent shaft did. A failure is also a finding.
- **Cannot conclude:** power in watts, efficiency percentage, real scale, long-term durability, unit cost.
- **Uncertain:** the number of repeats per configuration. Single reading or average? An investor will ask for the standard deviation. The report shows single readings.
- **Caution:** input power varies about ±5% between tests (8.05–9.03 W). After normalisation, the 4- vs 5-blade difference (18.24 vs 18.38) is within measurement noise, but the independent twin shaft's advantage holds.

---

## 9. Experiments to try and questions to expect

### 9.1 Ten experiments to run in the app

| # | Experiment | What you learn |
|---|---|---|
| 1 | Switch scaling from linear to quadratic. | How an uncertain physical assumption changes NPV. |
| 2 | Move the discount rate from 5% to 20%. | Payback doesn't change but NPV collapses: the power of time value. |
| 3 | In sale mode, raise the price from $0.10 to $0.1125, then go below it. | NPV changes sign; see the decision threshold. |
| 4 | Multiply CAPEX by 1.3. | Verify the sensitivity table by hand. |
| 5 | Compare every design under the same assumptions (Tab 3 expander). | How much extra CAPEX can the twin shaft absorb? |
| 6 | Set OPEX to $0, then $7,500. | The weight of fixed costs in small projects. |
| 7 | Drop the reference kWh to 5,000. | Economies of scale: fixed cost with small output. |
| 8 | Show the 7th design (fixed shaft). | What does a failed design tell an investor? |
| 9 | In diesel mode, drop the diesel price to $0.50. | How a cheaper alternative kills the project; compare with the break-even diesel price. |
| 10 | In diesel mode, lower the coverage cap from 70% to 30%. | How a reliability constraint limits value. |

### 9.2 Questions a reviewer might ask

| Question | Short answer framework |
|---|---|
| How did you get kWh from mV? | I didn't; it's a user assumption. I offer linear and quadratic scaling because the lab data doesn't determine it. |
| Why a 5–20% discount rate? | A high required return is natural for a risky, early-stage technology. The user picks within the range based on their own risk view. |
| NPV positive, payback long; what do you do? | Ask about the time horizon and capital constraints. NPV shows value; payback shows liquidity. |
| Where is the twin shaft's extra cost? | Not in CAPEX in the model; that's a limitation, stated in Tabs 3 and 4. You can simulate it with the CAPEX slider. |
| How could the result mislead? | Scaling assumption, constant prices, no inflation, and unrepeated measurements. |
| What would the next step be? | P(V, I) measurement under load, repeated experiments, a 1:10 scale pilot, real supplier prices. |

---

## 10. Common errors and fixes

| Error / symptom | Cause | Fix |
|---|---|---|
| `'streamlit' is not recognized` / `command not found` | Not installed, or the virtual environment isn't active. | Activate the environment, `pip install -r requirements.txt`, try again. Or use `python -m streamlit run app.py`. |
| `ModuleNotFoundError: No module named 'plotly'` | Library not installed. | `pip install plotly` (or reinstall from `requirements.txt`). |
| `ModuleNotFoundError: No module named 'model'` | `app.py` was run from a different folder, or `model.py` wasn't copied. | Run the command from the project folder; keep `model.py` next to `app.py`. |
| Port 8501 is already in use | Another Streamlit app is running. | Stop it with `Ctrl + C` or use `--server.port 8502`. |
| Light theme not applied | `config.toml` is in the wrong place. | It must be at `.streamlit/config.toml` next to `app.py`. |
| App won't start on Streamlit Cloud | Wrong main file path or missing dependency. | Main file must be `app.py`; every import must be listed in `requirements.txt`. |
