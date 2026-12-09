# Tasks: add-lanius-dashboard-simulation

**Ships as:** `feat(grafana)`, one code pull request: `feat(grafana): show the simulation in the lanius dashboard`. The scope is `grafana` because every dashboard change in this repository uses it (see proposal).

Proposal pull request: `docs(openspec): propose add-lanius-dashboard-simulation`.

**Order and dependencies**

1. Group 0 opens and merges the proposal. Group 1 is read only and runs before the code pull request is written.
2. Group 2 changes the dashboard JSON, group 3 validates it, group 4 opens the code pull request.
3. The base change `add-lanius-dashboard` must be on main (merged as #790).
4. The panels show no data until Lanius exports the series. That does not block the code pull request.

## 0. Proposal

- [ ] 0.1 (manual) Open the proposal pull request `docs(openspec): propose add-lanius-dashboard-simulation` from branch `docs/propose-lanius-dashboard-simulation`. It contains only `openspec/changes/add-lanius-dashboard-simulation/`. Merge it. Verification: `openspec validate add-lanius-dashboard-simulation --strict` passes on `main`.

## 1. Preflight (read only)

- [ ] 1.1 Confirm the pod label of `lanius_simulated_players`. Verification: `query_prometheus` on `lanius_simulated_players{job="lanius"}` returns one series per pod with a label that identifies the pod (`pod` or `instance`). Record the label name in the code pull request. The players panel uses that label in place of `<pod label>`.
- [ ] 1.2 Confirm the `kind` values and the exporting workload. Verification: `list_prometheus_label_values` for `kind` on `lanius_simulation_interactions_total` returns exactly `mention`, `whisper`, `reply`, `plugins`, `version` and `op_command`. Record which workload and version export the series, because commit `d75c75c6` deploys Strix 1.6.0 while the proposal assumes Lanius 1.4.1.
- [ ] 1.3 Confirm the behaviour when the simulation is off. Verification: the Lanius configuration in Git shows how the simulation is switched off, and in that state the gauge has no series (not a series with value 0). If it has value 0, the description of the players panel is changed before the JSON is written.

## 2. Dashboard JSON (code pull request)

- [ ] 2.1 Append the row "Simulation" (expanded) at `y` 57, with panels 17 to 19 below it and the row at id 16. Layout: players timeseries `x` 0, `y` 58, `w` 12, `h` 8; rate timeseries `x` 12, `y` 58, `w` 12, `h` 8; in-range bar gauge `x` 0, `y` 66, `w` 24, `h` 7. Verification: `jq empty` parses the file, and the ids are unique across all panels.
- [ ] 2.2 Write the queries of the proposal (pod label from task 1.1) and the descriptions required by the spec. Verification: `jq -r '.panels[] | select(.id >= 16) | .description'` shows the double-count rule and the maximum-across-pods rule.
- [ ] 2.3 Check the datasource references. Verification: `jq -r '.. | objects | select(has("datasource")) | .datasource | tostring' <file> | sort -u` for the new panels lists only `{"type":"prometheus","uid":"mimir"}`, and no Loki query and no `or vector(0)` appears in the file.
- [ ] 2.4 Check that panels 1 to 15 are unchanged. Verification: `git diff --numstat origin/main -- <file>` reports zero deleted lines.
- [ ] 2.5 Check the grid. Verification: no two panels of the file overlap in `gridPos` (`x`, `y`, `w`, `h`), and the row at `y` 57 sits below the panel with id 15, whose bottom edge is `y` 57.

## 3. Validation (code pull request)

- [ ] 3.1 CI render check. Verification: `./.github/scripts/validate.sh` exits 0 and `kubectl kustomize services/observability/clusters/feather-core/grafana` renders the dashboard ConfigMap with the new JSON and the labels `grafana_dashboard: "1"` and `grafana_folder: Lanius`.

## 4. Open the code pull request

- [ ] 4.1 Open the code pull request from a branch of `main` with the title `feat(grafana): show the simulation in the lanius dashboard`. The description is in English, short and domain-focused, and carries no session attribution. The change contains no file under `openspec/`. Verification: `git diff --name-only origin/main` shows no path starting with `openspec/`, and the commit messages pass commitlint.
