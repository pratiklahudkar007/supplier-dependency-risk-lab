# Supplier Dependency Risk Lab

**Independent, AI-assisted public technical demonstration with synthetic data.** No real supplier data, actual risk estimates, or commercial-reuse license grant.

A sourcing team can appear diversified across direct vendors while sharing the same upstream bottleneck. This full-stack local lab models vendor-to-facility dependencies and compares stress exposure and Monte Carlo tail risk under different dependence assumptions. The business decision is where to request alternate sourcing evidence or deepen third-party due diligence, not whether to automatically terminate a supplier.

## Start locally

Python 3.12 recommended. Install into a virtual environment; the package installation may need network access, but the application uses no external APIs or credentials.

```sh
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:8013. Select one or more facility checkboxes and calculate stress. The result includes affected supplier spend, category-specific exposure and evidence paths; open a supplier to inspect category allocations or download the selected scenario CSV. Change the probability multiplier or simulation draws to inspect tail sensitivity. All quantities are fictional annual allocated USD, **not estimated losses**.

```sh
python -m unittest -v test_risk
node --check ui.js
python risk.py
```

## Model and design

```text
Fictional category allocations --> Direct vendor --> upstream primary facility
                                        |--------> upstream secondary facility
                                                (both required)
                         |
                 deduplicated stress union
                         |
        FastAPI JSON / CSV --> responsive browser evidence and sensitivity lab
```

- Each vendor is exposed if **either** its primary or secondary dependency fails; these labels identify two required upstream facilities, not an alternate backup. Both are required to operate.
- Affected spend is summed over the union of vendors, so two disrupted dependencies never double-count a vendor's spend. This is an annual allocated value exposed to a scenario, not outage-month losses or a monetary loss model.
- The Herfindahl–Hirschman index is the sum of squared spend shares on [0, 1], computed separately over direct suppliers and primary facilities. Secondary exposure is nonexclusive, so no HHI is calculated across the overlapping all-facility exposure list.
- Monte Carlo draws independent Bernoulli disruptions at the facility level; each supplier's risk is derived from its two dependency events. The counterfactual generates independent suppliers with the same marginal disruption probability, q = 1 - (1 - p_primary)(1 - p_secondary). Their analytical expected exposures are equal; their tails can differ due to shared dependency. Seed 91, 4,000 draws; nearest-rank quantiles; probability of exposure at least 25% of total annual spend.
- The model is a static what-if lab, not an estimator trained from incident data. Seed 718 generates 24 supplier identities, 23 with positive allocated spend, 12 fictional facility identities and 70 allocations across 10 categories.

## Actual synthetic benchmark

At the default probability multiplier (1×) and 4,000 draws:

| Measure | Synthetic result |
|---|---:|
| Allocated annual spend | $6,564,294 |
| Direct supplier HHI | 0.053643 |
| Primary facility HHI | 0.264360 |
| Largest single facility stress | F02, $2,797,780 (42.62%) across 8 suppliers |
| Analytical expected exposed allocation | $1,027,864 |

| Monte Carlo statistic | Shared-facility graph | Independent-vendor comparator |
|---|---:|---:|
| Mean | $1,032,082 | $1,037,160 |
| P95 | $3,270,124 | $1,996,411 |
| P99 | $4,191,816 | $2,493,034 |
| Probability at least 25% exposed | 25.25% | 13.675% |

The graph's synthetic P95 is ~1.64× the independent comparator. This is a constructed scenario, not a real-world estimate or statistical validation; simulation variability is expected. Effects depend on spend weights, dependency structures, assumptions and probability multipliers. Default results are reproducible from risk.py and benchmark_results.json.

## API

- GET /api/summary — spend, direct and upstream HHI, individual facility stress ranks.
- POST /api/stress — JSON {"facilities":["F02","F12"]}, union exposure, affected categories and suppliers.
- POST /api/stress.csv — same payload, downloadable evidence rows.
- GET /api/suppliers/S01 — dependency and category allocation detail.
- GET /api/simulate?draws=4000&seed=91&multiplier=1 — sensitivity comparison. Draws bounded 100–20,000; multiplier 0–3.

## Production limits

The fixture assumes complete mapping, static spend, no mitigation/recovery, binary facility disruption, no allocation substitution, no lead times and independent facility-level disruptions. The probabilities are arbitrarily generated, not calibrated or linked to a stated time horizon; compare them as scenario parameters only. A real review needs validated dependency ownership, incomplete-map flags, confidence and freshness, actual capacity and recovery alternatives, event data, supplier/region concentration, correlated facility hazards, sensitivity intervals, and separate business impact estimation. No supplier scoring, actual decision automation, authentication, access control, data ingestion or external connectivity is implemented. Localhost only.

**Verification:** 17 passing unit and API/integration tests, including union/double-counting, conservation, API validation, CSV and fixed-seed reproducibility, plus JavaScript syntax check. Browser interaction was not independently verified. The API tests serve all UI assets and exercise the underlying endpoints.

No employer/client data, third-party assets or bundled libraries. Dependencies retain their separate terms. No license grant included; consult the repository owner for reuse permissions.
