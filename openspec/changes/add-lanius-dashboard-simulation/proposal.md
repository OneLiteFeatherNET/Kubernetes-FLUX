## Why

Lanius now exports two series that the internal dashboard does not show: `lanius_simulated_players` (fake players online, one series per pod) and `lanius_simulation_interactions_total` (a counter by `kind`). Without them, maintainers cannot see how many simulated players the website shows or how visitors use them.

BLUF: this change adds a "Simulation" row with three Mimir panels to the existing "Lanius Honeypot" dashboard, which `add-lanius-dashboard` provisions (merged as #790). The panels show simulated players per pod with the maximum across pods, interactions per second by kind, and interactions in the selected range by kind. The descriptions state two rules: the website shows the maximum across pods and never the sum, and interaction kinds are not a count of bots, because an answered mention or whisper counts twice (the question and the reply). Existing panels are unchanged. The panels read Mimir only and show counts only, with no names, addresses or UUIDs.

**Commit type and scope:** `feat(grafana)`. Every dashboard addition in this repository ships under `feat(grafana)` (for example #790 and `feat(grafana): add minecraft player sessions dashboard (#629)`), and the scope `observability` is not used for dashboard work. The code pull request title is `feat(grafana): show the simulation in the lanius dashboard`.

## What Changes

- **Row "Simulation"** in the dashboard "Lanius Honeypot", expanded so that its panels render without a click. It is appended below the last existing panel (y = 57). No existing panel moves.
- **Simulated players per pod** (timeseries): `max by (<pod label>) (lanius_simulated_players{job="lanius"})` as one line per pod, plus `max(lanius_simulated_players{job="lanius"})` as the line the website shows. The pod label (`pod` or `instance`) is verified in Mimir before the JSON is written (task 1.1).
- **Interactions by kind, rate** (timeseries): `sum by (kind) (rate(lanius_simulation_interactions_total{job="lanius"}[$__rate_interval]))`.
- **Interactions by kind, in range** (bar gauge): `round(sum by (kind) (increase(lanius_simulation_interactions_total{job="lanius"}[$__range])))`. The panel shows one bar per kind and no total across kinds.
- **Descriptions** state what each panel counts. The interaction panels state that an answered mention or whisper is counted twice. The players panel states that the website shows the maximum across pods, never the sum.

When the simulation is off, the gauge has no series, so the players panel shows no data. No fallback to zero is added.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `lanius-internal-dashboard` (introduced by `add-lanius-dashboard`): ADDED requirements for the simulation panels. If `add-lanius-dashboard` is still unarchived when this change merges, these requirements extend its spec.

## Impact

- **Layer:** the `prod` observability layer, file `services/observability/clusters/feather-core/grafana/dashboards/lanius/lanius-honeypot.json` only. The ConfigMap and the `configMapGenerator` entry from `add-lanius-dashboard` are unchanged.
- **Runtime:** the Grafana sidecar rewrites the dashboard. Grafana does not restart.
- **Dependencies:** the Mimir series `lanius_simulated_players` and `lanius_simulation_interactions_total` must exist. Until they are exported, the panels show no data. The exporting workload is verified in task 1.2.
- **Privacy:** the panels show aggregated counts only. No new Loki query and no new datasource.

## Out of scope

- Any edit to the dashboard JSON or the code pull request. They follow after this proposal is merged.
- Alerts on simulated players or interaction counts (follow-up).
- Showing a count of bots, or a total across interaction kinds. The kinds are not additive, see the Why section.
- Changes to the Lanius or Strix code, or to the simulation itself.
- Archiving this change. That is an optional follow-up pull request, only when the maintainer asks for it.

## Open questions

- **Pod label.** `pod` or `instance` identifies the pod in Mimir. Task 1.1 decides it before the JSON is written.
- **Exporting workload.** The latest commit on main (`d75c75c6`, #807) deploys Strix 1.6.0 with simulation stats, while this proposal assumes that Lanius 1.4.1 exports the series. Task 1.2 records which workload and version export them, and the descriptions name the correct source.
