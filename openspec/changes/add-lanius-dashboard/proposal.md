## Why

The Lanius honeypot writes its telemetry to Mimir (counters) and Loki (event records), but the maintainers have no view of it. Every question about the traffic (which protocol versions arrive, who tries which usernames, which client brands and commands show up, how much bandwidth the scanners use) is answered by hand in Explore. The statistics service Strix publishes a sanitized public view; nobody inside the team sees the raw values, so nobody can act on them.

BLUF: this change adds one internal Grafana dashboard, "Lanius Honeypot", provisioned from Git into its own folder `Lanius`. It shows the Mimir counters and the Loki event records of the honeypot, including the full client UUID and the source addresses, which are visible only to maintainers inside Grafana and are never exported to the public API. It also adds the access that the parallel rate-limit change needs on the Flux side: a SOPS-encrypted Secret for the OPNsense API of fw01, Strix environment variables for it, and a NetworkPolicy egress rule from Strix to that API. Traffic numbers on the dashboard are estimates of payload bytes only.

**Commit type and scope:** `feat(grafana)`. The dashboard is a Grafana artifact in `services/observability/`, and the repository ships every dashboard addition as `feat(grafana)` (for example `feat(grafana): add minecraft player sessions dashboard (#629)`). The fw01 access is a Strix and Lanius networking change. The two parts are a single feature for the maintainers, so they ship in one code pull request. Title: `feat(grafana): add the internal lanius grafana dashboard`. The coordinator's suggested title `feat(products): add the lanius dashboard and fw01 rate-limit access` is not used because it would put a dashboard under the product type and mix two scopes in one commit. See the Open questions for the split option.

Three artifacts ship in the code pull request:

1. The dashboard JSON and its sidecar ConfigMap entry in `services/observability/clusters/feather-core/grafana/`.
2. The Grafana setting that turns off public dashboards and external snapshots for the whole instance (`services/observability/clusters/feather-core/grafana/release.yaml`).
3. The fw01 API access for Strix: a SOPS Secret, environment variables and one NetworkPolicy egress rule in `products/lanius/clusters/feather-core/lanius/`.

## What Changes

- **Dashboard "Lanius Honeypot"** in the new Grafana folder `Lanius`, provisioned like the other dashboards: a JSON file under `services/observability/clusters/feather-core/grafana/dashboards/lanius/`, packaged by `configMapGenerator` with label `grafana_dashboard: "1"` and annotation `grafana_folder: Lanius`.
- **Mimir panels** (counters `lanius_*_total` with `job="lanius"`): handshakes over time by intent; a table of every raw `protocol_version` with no mapping, sorted by count; admitted logins, commands, payload kinds, client brands and countries.
- **Loki panels** (`{job="lanius"} | json`): a table of recent login attempts (time, IP, username with empty shown as `(empty)`, full client UUID, UUID kind, protocol version); top usernames; top server addresses; recent commands and chat text.
- **Traffic panels (estimates)** from the parallel Lanius counter `lanius_bytes_total{direction="in|out"}`: throughput in bit/s by direction, a gauge for the share of a 1 Gbit/s link, and a Loki table of top clients by bytes from `disconnect` events. Every traffic panel is titled as an estimate of payload bytes, not wire bytes.
- **Grafana hardening** in the HelmRelease `grafana.ini`: `[public_dashboards] enabled = false` and `[snapshots] external_enabled = false`, so nothing on the instance can be shared publicly or as an external snapshot.
- **fw01 API access for Strix** (parallel change `track-rate-limit-and-traffic` polls the pf overload table `lanius_abuse` through the OPNsense API):
  - a SOPS-encrypted `strix-opnsense.sops.env` with the API key and secret, rendered by `secretGenerator` into namespace `lanius` and mounted as environment variables into the Strix pods, following the `grafana.sops.env` pattern;
  - Strix environment variables `OPNSENSE_BASE_URL` and `OPNSENSE_POLL_INTERVAL` in `strix.yaml`;
  - one NetworkPolicy rule `strix-allow-opnsense-egress` that allows TCP 443 from the Strix pods to the OPNsense API address only. The address is an open question (see below); the rule does not use `0.0.0.0/0`.
- **Strix rate-limit panel**: added only if Strix exposes its rate-limit metrics to Mimir when the parallel change lands. Otherwise it is a follow-up and listed in the tasks.

## Capabilities

### New Capabilities

- `lanius-internal-dashboard`: which Grafana folder and dashboard show the honeypot, which Mimir and Loki data it may read, what is shown and what is never published, how the instance refuses public sharing, and how Strix reaches the fw01 API for rate limiting.

### Modified Capabilities

- None. `openspec/specs/` is empty.

## Impact

- **Layers:** the `prod` observability layer (`services/observability/clusters/feather-core/grafana`) for the dashboard and the Grafana setting; the `prod` products layer (`products/layers/feather-core/prod`) only through the existing Lanius kustomization, which already belongs to it. No new layer, no rename.
- **Runtime:** Grafana gets one more ConfigMap and one more folder. Grafana restarts once because the `grafana.ini` change is in the HelmRelease. Strix gets an environment variable set and one egress rule; it runs no new pod.
- **Privacy:** the dashboard shows source addresses and full client UUIDs, which are personal data under the same basis as the honeypot (Art. 6(1)(f) GDPR, IT security research). Loki keeps the events for seven days. The dashboard adds no new storage; it reads only. Grafana's own data export (panel "Inspect > Data" and CSV download) is available to every user who can read the folder, so folder access is the real control.
- **Access:** Grafana logs in through Entra ID. The three allowed groups receive the organisation roles Viewer, Editor or Admin. Folder permissions are not in Git, so the restriction of folder `Lanius` to maintainers is a manual step (see tasks).
- **Dependencies:**
  - Mimir series `lanius_*_total` and Loki records with `lanius.event` must exist. They come from the Lanius telemetry contract; the Loki stream label is `job` or `service_name` depending on the check of the honeypot change (task 1.3 of `add-minecraft-honeypot`).
  - The username, client UUID and UUID kind fields depend on the Lanius change `record-login-identity`, which records every login attempt. Until it is deployed, those columns show `(empty)` and no UUID; the dashboard is still correct.
  - The `lanius_bytes_total` counter and the `disconnect` fields `bytes_in`/`bytes_out` depend on the parallel Lanius change. Until they exist, the traffic panels show no data.
  - The Strix rate-limit change must be merged before the Strix egress rule is needed; the rule is additive and harmless before that.
  - The OPNsense API address and an API key with read access to the pf table `lanius_abuse` must exist (operator, outside Git).
- **Secrets:** the OPNsense key and secret are SOPS-encrypted (`*.sops.env`). They are not printed in any pull request, log or proposal.

## Out of scope

- Writing the honeypot's pf rules, the rate limit itself, or the OPNsense API configuration. The fw01 side is operator work, as in `add-minecraft-honeypot`.
- Any panel that shows a source address, UUID or username in a public place. The public API is Strix's, and its contract is in `add-minecraft-honeypot`.
- Alerts on the honeypot (follow-up).
- A join in LogQL from `disconnect` to the source address (see design, decision 6).
- Restoring or rotating the Grafana admin or Entra secrets.

## Open questions

- **Folder access.** Which Entra groups may read folder `Lanius`? The Viewer group `82f559e3-...` may contain people who are not maintainers. The maintainer decides the list before the dashboard is shared.
- **OPNsense API address.** The repository knows only fw01's BGP peer address `10.200.2.1`, not the management address of the API. The operator provides the address and port; the egress rule is written with that value.
- **Split of the code pull request.** Adding fw01 access to a dashboard pull request mixes two concerns. The maintainer decides whether the fw01 part becomes its own change, for example `add-strix-opnsense-access` under `feat(products)`, merged before the Strix rate-limit change. This proposal keeps it in one pull request until then.
- **Stream label.** `job="lanius"` (as assumed in the request) or `service_name="lanius"` depending on the check of task 1.3 of `add-minecraft-honeypot`. The dashboard uses one constant for the selector, so a change is one edit.
- **Strix rate-limit metrics.** Whether Strix exposes its rate-limit counters to Mimir is not decided by the parallel change. If not, the panel is a follow-up.
