# Tasks: add-lanius-dashboard

**Ships as:** `feat(grafana)`, one code pull request: `feat(grafana): add the internal lanius grafana dashboard`. The scope is `grafana` because every dashboard in this repository is a `feat(grafana)` change; the fw01 access is part of the same feature for the maintainers (see proposal).

Proposal pull request: `docs(openspec): propose add-lanius-dashboard`.

**Order and dependencies**

1. Group 1 (preflight) is read only and runs before the code pull request is opened.
2. Group 2 (dashboard JSON) and group 3 (provisioning) happen in the code pull request.
3. The Lanius counters `lanius_bytes_total` and the bytes fields of `disconnect` come from the parallel Lanius change; the panels show no data until it is deployed. That does not block the code pull request.
4. The Strix rate-limit change (`track-rate-limit-and-traffic`) must be merged before its egress rule is used. The rule is additive and can merge first.
5. The group after the opened pull request (group 5) runs only after that merge.

## 0. Proposal

- [ ] 0.1 (manual) Open the proposal pull request `docs(openspec): propose add-lanius-dashboard` from branch `docs/propose-lanius-dashboard`. It contains only `openspec/changes/add-lanius-dashboard/`. Merge it. Verification: `openspec validate add-lanius-dashboard --strict` passes on `main`.

## 1. Preflight (read only, before the code pull request)

- [ ] 1.1 Confirm the Mimir series names and the `job` label. Verification: `list_prometheus_metric_names` (or `curl` against `mimir-gateway` from a debug pod) returns `lanius_handshakes_total`, `lanius_logins_total`, `lanius_commands_total`, `lanius_client_brands_total`, `lanius_payloads_total` and `lanius_chat_messages_total` with `job="lanius"`. If a name differs, the dashboard queries use the verified name; the result is recorded in the code pull request.
- [ ] 1.2 Confirm the Loki stream label and the flattened field names. Verification: `query_loki_logs` with `{job="lanius"} | json` returns lines whose fields include `attributes_lanius_event`, `attributes_client_address` and `attributes_lanius_username`. If the stream label is `service_name` instead, the selector constant is changed to `service_name` before the JSON is written. The verified selector and one sample line are recorded in the code pull request.
- [ ] 1.3 Confirm the username and UUID fields are deployed. Verification: `lanius` runs an image that includes `record-login-identity`, or the Lanius change is still open and the empty columns are accepted in the code pull request description.
- [ ] 1.4 Check the instance for public sharing. Verification: through the Grafana API (read only), list public dashboards and external snapshots (`/api/dashboards/public-dashboards`, `/api/snapshots`). If a public dashboard is in use, the maintainer decides before `enabled = false` is merged (design decision 3).
- [ ] 1.5 Check whether `disconnect` records carry `client.address`. Verification: `query_loki_logs` with `{job="lanius"} | json | attributes_lanius_event="disconnect"` shows an `attributes_client_address` field. If it is absent, the per-client bytes table is removed from the code pull request and listed as a Strix follow-up.
- [ ] 1.6 Fix the OPNsense API address and port with the operator (outside Git). Verification: the address and port are written in the `OPNSENSE_BASE_URL` value and the egress rule of the code pull request; the value is recorded in the firewall documentation, not in the description.
- [ ] 1.7 (manual) Decide the list of Entra groups that may read folder `Lanius` (maintainers only). Verification: the list is written in the code pull request description by group name, not by ID.

## 2. Dashboard JSON (code pull request)

- [ ] 2.1 Write the dashboard `services/observability/clusters/feather-core/grafana/dashboards/lanius/lanius-honeypot.json` with the panels of design decisions 4 to 6: Mimir panels (handshakes by intent, protocol versions table, logins, commands, payload kinds, brands, countries), Loki panels (login attempts table, top usernames, top server addresses, commands and chat), traffic panels titled as estimates. Title "Lanius Honeypot", no `uid` clash, `datasource` by UID only. Verification: `jq empty` parses the file.
- [ ] 2.2 Check the datasource references. Verification: `jq -r '.. | objects | select(has("datasource")) | .datasource | tostring' <file> | sort -u` lists only `{"type":"prometheus","uid":"mimir"}` and `{"type":"loki","uid":"loki"}` (and the built-in `-- Grafana --` annotation datasource, if used).
- [ ] 2.3 Check that no text panel, panel title or data link contains a variable from the logs. Verification: `jq` over text panels (`type == "text"`) and `links` shows no reference to `attributes_`.
- [ ] 2.4 Set the dashboard description: the purpose, the Loki retention of seven days, the Mimir retention, and that the traffic numbers are payload-only estimates. Verification: the description is present in the JSON.

## 3. Provisioning (code pull request)

- [ ] 3.1 Add the generator entry `grafana-sc-dashboards-lanius` to `services/observability/clusters/feather-core/grafana/kustomization.yaml` with the file, label `grafana_dashboard: "1"` and annotation `grafana_folder: Lanius`, in the form of the other entries. Verification: `kubectl kustomize services/observability/clusters/feather-core/grafana` renders the ConfigMap with those labels and annotation.
- [ ] 3.2 Set `[public_dashboards] enabled = false` and `[snapshots] external_enabled = false` in `grafana.ini` of `services/observability/clusters/feather-core/grafana/release.yaml`. Verification: `kubectl kustomize` renders the HelmRelease values, and `grep` shows both keys once.
- [ ] 3.3 Add `strix-opnsense.sops.env` (API key and secret, SOPS-encrypted with the repository rules) to `products/lanius/clusters/feather-core/lanius/` and a `secretGenerator` entry for it in that directory's `kustomization.yaml`. Verification: the file is encrypted (`sops --decrypt` is the only way to read it), and `.github/scripts/check-sops-encryption.py` passes.
- [ ] 3.4 Add `OPNSENSE_BASE_URL` and `OPNSENSE_POLL_INTERVAL` to the Strix container in `products/lanius/clusters/feather-core/lanius/strix.yaml`, and inject the Secret with `envFrom` or `secretKeyRef`. Verification: `kubectl kustomize products/lanius/clusters/feather-core/lanius` renders the variables; the Secret is referenced by name only.
- [ ] 3.5 Add the NetworkPolicy `strix-allow-opnsense-egress` to `products/lanius/clusters/feather-core/lanius/networkpolicy.yaml`: pod selector `app.kubernetes.io/name: strix`, egress to the OPNsense address (`/32`) on the port from task 1.6, and nothing else. Verification: `./.github/scripts/validate.sh` exits 0, and the rule contains no `0.0.0.0/0`.
- [ ] 3.6 Add the Strix rate-limit panel only if Strix exposes its rate-limit metrics to Mimir when this change is written. Otherwise write nothing and open the follow-up in the code pull request description. Verification: the metric name is recorded in the description.

## Post-merge checks (after the code pull request; not part of it)

- [ ] 5.1 Flux reconciled, and the sidecar wrote the dashboard. Verification: `search_dashboards` (or the UI) shows "Lanius Honeypot" in folder `Lanius`; `flux get kustomizations -A` shows the observability and products layers Ready. Record whether Grafana keeps the dashboard version history after a removal (design, rollback).
- [ ] 5.2 (manual) Folder permissions. Verification: folder `Lanius` is limited to the group from task 1.7 in the Grafana folder settings; a Viewer account outside that group is refused; the check is recorded in the follow-up pull request.
- [ ] 5.3 Public sharing is off. Verification: the share menu of the dashboard offers no public link and no external snapshot; the API from task 1.4 shows no public dashboard for it.
- [ ] 5.4 The panels show data. Verification: the protocol table lists every raw `protocol_version` that the counter reports (compare the sum with `sum(increase(lanius_handshakes_total{job="lanius"}[$__range]))`), and the login table shows recent attempts with `(empty)` for empty names.
- [ ] 5.5 The estimates are labelled. Verification: the traffic panels are shown only once `lanius_bytes_total` exists, and their titles say "estimated payload".
- [ ] 5.6 Strix reaches the API and only the API. Verification: from a Strix pod, a connection to the OPNsense address on its port succeeds, and a connection to `1.1.1.1:443` fails.

## Follow-up (only when the maintainer asks; not part of the pull request)

- [ ] 6.1 Tick the boxes in this file and archive the change with `docs(openspec): archive add-lanius-dashboard`, in a separate pull request.

## 4. Open the code pull request

- [ ] 4.1 Open the code pull request from a branch of `main` with the title `feat(grafana): add the internal lanius grafana dashboard`. The description follows the repository's conventions (no pull request template exists; BLUF, English, domain-focused), states the result of tasks 1.1, 1.2, 1.4 and 1.5, lists the groups allowed to read folder `Lanius` by name, and contains no session attribution. It contains no file under `openspec/`, and no address, UUID or key. Verification: `./.github/scripts/validate.sh` is green and `git diff --name-only origin/main` shows no path starting with `openspec/`.
