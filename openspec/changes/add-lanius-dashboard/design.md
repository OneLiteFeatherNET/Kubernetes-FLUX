## Context

The honeypot Lanius (repository `Lanius`) exports its telemetry through the in-cluster Alloy receiver: counters to Mimir (`lanius_*_total`, retention 365 days) and one event record per event to Loki (retention 168 hours). Strix reads both for the public API. Nothing inside the team reads the raw data, because the Grafana dashboards in this repository cover the clusters and the Minecraft network, not the honeypot. `add-minecraft-honeypot` lists a Grafana dashboard as out of scope and names this change as the follow-up.

Facts checked on 2026-12-06 in this repository and in the Lanius repository (read only):

- **Dashboard provisioning:** every dashboard this repository maintains is a JSON file under `services/observability/clusters/feather-core/grafana/dashboards/<folder>/`. `kustomization.yaml` in the same directory packs each folder into a ConfigMap with `configMapGenerator`, label `grafana_dashboard: "1"`, annotation `grafana_folder: <Folder>`. The Grafana sidecar (`k8s-sidecar`, in the HelmRelease `release.yaml`, `searchNamespace: ALL`) writes each ConfigMap to the folder of that name. Folders are created by the sidecar (`foldersFromFilesStructure: true`). No dashboard is created through the Grafana API or the UI.
- **Datasources:** provisioned in `release.yaml` with fixed UIDs: Mimir `mimir` (Prometheus type, default), Loki `loki`, Tempo `tempo`. Existing dashboards reference them as `{"type":"prometheus","uid":"mimir"}` and `{"type":"loki","uid":"loki"}`.
- **Commit precedent:** dashboard additions are `feat(grafana): ...` (for example `feat(grafana): add minecraft player sessions dashboard (#629)`, `feat(grafana): add trivy security findings dashboard (#554)`).
- **Auth:** Entra ID login with `allowed_groups` of three groups mapped to Viewer, Editor and Admin. `auth.anonymous` is not configured. Public dashboards and external snapshots use Grafana defaults (enabled), because `release.yaml` does not set `[public_dashboards]` or `[snapshots]`.
- **Lanius contract** (`Lanius`, repository state): counters `lanius.handshakes` (attributes `intent`, `protocol_version`, `country`), `lanius.logins` (`country`, incremented only on admission), `lanius.client_brands` (`brand`), `lanius.commands` (`command`, normalised with an `other` bucket), `lanius.chat_messages` (none), `lanius.payloads` (`kind` in jndi, url, oversized; `source`). Logs: `lanius.event` in handshake, login, client_brand, chat, command, payload, disconnect, with `client.address`, `lanius.session_id`, `lanius.protocol_version`, `lanius.server_address`, `lanius.username`, `lanius.client_uuid`, `lanius.client_uuid_kind` (proposed in `record-login-identity`, not yet merged), `lanius.text`, `lanius.command`, and `lanius.duration_ms` on disconnect.
- **Secrets:** SOPS-encrypted files `*.sops.env`, `*.sops.json` and others (root `.sops.yaml`), consumed through `secretGenerator`. `grafana.sops.env` and `grafana-discord.sops.env` are the precedent.
- **fw01:** the Helsinki BGP peer is `10.200.2.1` (`cluster-config-hel01.yaml`). The management address of the OPNsense API is not in the repository.

## Goals / Non-Goals

**Goals**

- One dashboard "Lanius Honeypot" that answers the maintainers' questions about the traffic: what arrives, which protocol versions, which usernames, which commands, which bandwidth.
- Full client UUIDs and source addresses are visible to maintainers inside Grafana only.
- Provisioned from Git with the same mechanism as the other dashboards, so a dashboard change is a reviewed pull request.
- Strix can poll fw01 for the rate-limit table with an encrypted key and one egress rule.

**Non-Goals**

- A public view of any of this. The public API is Strix's and is designed in `add-minecraft-honeypot`.
- Recording rules or alert rules that copy addresses, usernames or UUIDs into Mimir. The dashboard reads the logs and counters as they are.
- Changing the Lanius telemetry contract. The dashboard follows it; a change to the contract is a Lanius change.
- Per-user folder permissions in Git. Grafana does not provision them from files used here.

## Decision drivers

- Data minimisation: source addresses and UUIDs stay in the internal tool and out of public output and out of Mimir.
- The existing convention is the default. A new dashboard should look and ship like the others.
- The honeypot is a live source of attacker-controlled text (usernames, chat, commands). The dashboard must display it as data, never as markup or instructions.
- Each decision should be checkable with a command after merge.

## Decisions

### 1. Provisioning: sidecar ConfigMap from the observability grafana directory

**Context and problem:** the dashboard has to reach Grafana from Git, in the way the other dashboards do.

**Considered options:**

- **A. A JSON file in `services/observability/clusters/feather-core/grafana/dashboards/lanius/`, packed by `configMapGenerator` with `grafana_dashboard: "1"` and `grafana_folder: Lanius`.** The convention of the repository.
- **B. A ConfigMap in namespace `lanius`.** The sidecar searches all namespaces, so it would work, but the list of dashboards lives in the observability kustomization, and the honeypot namespace would then carry a Grafana concern.
- **C. Grafana API or UI.** Not in Git; the dashboard would drift from its definition.
- **D. The chart's `dashboardProviders` file path.** Reserved for remote dashboards (`gnetId`/`url`), as its comment in `release.yaml` says.

**Decision:** A. The ConfigMap name is `grafana-sc-dashboards-lanius` (prefix `grafana-sc-` as in the other entries). The annotation puts the dashboard into a new folder `Lanius`, which the sidecar creates.

**Consequences:** the dashboard is one JSON file and one generator entry. Editing the dashboard in the UI is possible (`editable: true` as for the others) but the change is lost at the next sidecar write, as for every other dashboard; the rule is that edits go through a pull request.

### 2. Folder and access: a dedicated folder `Lanius`, restricted by hand

**Context and problem:** the honeypot data must not be visible to everyone who can log in to Grafana. Folder permissions are not part of the provisioned files.

**Considered options:**

- **A. A dedicated folder `Lanius`, with folder permissions set in the Grafana UI or API to the maintainers' group, and verified by a task.** The restriction is a Grafana setting, so it is a manual step outside Git, like the firewall in `add-minecraft-honeypot`.
- **B. Place the dashboard in an existing folder such as `Security`.** Cannot be restricted without restricting that folder for everyone.
- **C. Rely on the organisation roles only.** The Viewer role of the Entra group sees every folder, so the honeypot would be visible to every member of that group.

**Decision:** A. The maintainer chooses the group before the dashboard is shared (open question in the proposal). The restriction is verified after merge (task 5.2).

**Consequences:** the access control is one manual step that cannot be reviewed in a pull request. The task list says so, and the verification is recorded in the follow-up pull request.

### 3. Public sharing off for the whole instance

**Context and problem:** Grafana can share a dashboard publicly (`public_dashboards`) or as an external snapshot (`snapshots.external_enabled`). Both are enabled by default in this instance because `release.yaml` does not set them. A public link would publish the honeypot's addresses and UUIDs.

**Considered options:**

- **A. Set `[public_dashboards] enabled = false` and `[snapshots] external_enabled = false` in `grafana.ini` in the HelmRelease.** Turns the feature off for every dashboard. Grafana's documentation: `enabled = false` disables existing shared dashboards and prevents new ones; `external_enabled = false` disables the external snapshot publish endpoint.
- **B. Set the feature per dashboard.** Not available; the setting is instance-wide.
- **C. Trust users not to share.** Not a control.

**Decision:** A. It is one value in `release.yaml`, reviewed in Git, and it removes the risk for every dashboard, not only this one.

**Consequences:** if a public dashboard is in use today, it stops working. Task 1.4 checks for existing public dashboards through the Grafana API before the change is merged.

### 4. Datasources and selectors

**Context and problem:** the dashboard must not depend on a datasource name, and the Loki stream label is not verified yet (see `add-minecraft-honeypot` task 1.3).

**Decision:** every panel references its datasource by UID: `mimir` for Prometheus panels, `loki` for Loki panels. The Lanius stream selector is the constant `{job="lanius"}`, as requested. If the check finds `service_name` instead, the dashboard changes that one selector in each Loki query, and the spec records the label that was verified.

Mimir queries (the counters are read with `job="lanius"`, the job of the OTel resource `service.name=lanius`; the `_total` suffix is the Prometheus name of an OTel monotonic counter; both are verified by task 1.1):

- Handshakes over time by intent: `sum by (intent) (rate(lanius_handshakes_total{job="lanius"}[$__rate_interval]))`, time series.
- Every raw protocol number: `sum by (protocol_version) (increase(lanius_handshakes_total{job="lanius"}[$__range]))`, table sorted by value descending, no value mappings, no filter, no limit. A version that no Minecraft release is known for appears with its raw decimal number.
- Admitted logins by country: `sum by (country) (increase(lanius_logins_total{job="lanius"}[$__range]))`. Titled "admitted logins (counter)", because it counts admissions only, not attempts. Attempts are in the Loki table.
- Commands: `sum by (command) (increase(lanius_commands_total{job="lanius"}[$__range]))`, including the `other` bucket.
- Payload kinds: `sum by (kind, source) (increase(lanius_payloads_total{job="lanius"}[$__range]))`.
- Client brands: `sum by (brand) (increase(lanius_client_brands_total{job="lanius"}[$__range]))`.
- Countries of handshakes: `sum by (country) (increase(lanius_handshakes_total{job="lanius"}[$__range]))`.

**Consequences:** `increase` over `$__range` sums across the two replicas because the series are summed by label. The `country` value `unknown` and the `other` buckets are shown as they are.

### 5. Loki panels: login attempts table and the text panels

**Context and problem:** the logs are JSON lines. With `| json`, dotted attribute names become underscores under the `attributes` object, for example `attributes_lanius_username`.

**Decision:**

- Recent login attempts, table, newest first: `{job="lanius"} | json | attributes_lanius_event="login"`. Columns: time, `attributes_client_address` (IP), `attributes_lanius_username` (empty values shown as `(empty)` through a value mapping on the empty string; if Grafana cannot map the empty string, the column header states "empty = no name sent"), `attributes_lanius_client_uuid` (full, not truncated), `attributes_lanius_client_uuid_kind`, `attributes_lanius_protocol_version`. Until `record-login-identity` is deployed, the username is empty for every login and the UUID is missing; the panel still lists the attempts.
- Top usernames: `topk(20, sum by (attributes_lanius_username) (count_over_time({job="lanius"} | json | attributes_lanius_event="login" [$__range])))`. Empty name counted as `(empty)`.
- Top server addresses: `topk(20, sum by (attributes_lanius_server_address) (count_over_time({job="lanius"} | json | attributes_lanius_event="handshake" [$__range])))`.
- Recent commands and chat text: `{job="lanius"} | json | attributes_lanius_event=~"command|chat"`, columns time, event, `attributes_lanius_command` (normalised), `attributes_lanius_text` (raw, truncated by Lanius to the contract length). Shown in a table or logs panel only.

**Security rule:** attacker-controlled text (usernames, chat, commands, client brands) is shown only in table and logs panels, which escape it. It is never placed in a text panel, in a panel title, in a data link or in a variable's value, because a text panel renders markdown and a link could be followed by a maintainer.

**Consequences:** LogQL stream queries are limited by Loki's `maxLines: 1000` for the datasource (set in `release.yaml`), so the tables show at most 1000 lines and the dashboard states that in its description.

### 6. Traffic panels: estimates from payload bytes, and the join problem

**Context and problem:** the parallel Lanius change adds `lanius_bytes_total{direction="in|out"}`, a counter of payload bytes. Its numbers are not wire bytes (no TCP/IP headers, no TLS, no retransmissions), so they are estimates. `disconnect` events carry `lanius.duration_ms` and, in the parallel change, `lanius.bytes_in` and `lanius.bytes_out`, but the contract does not promise `client.address` on them.

**Decision:**

- Throughput by direction: `sum by (direction) (rate(lanius_bytes_total{job="lanius"}[5m])) * 8`, in bit/s. Titled "estimated payload throughput, bit/s".
- Share of 1 Gbit/s: `sum(rate(lanius_bytes_total{job="lanius"}[5m])) * 8 / 1e9`, gauge with maximum 1. Titled "estimated share of 1 Gbit/s (payload only)".
- Top clients by bytes: a Loki table from `disconnect` events. LogQL cannot join a disconnect record to the address of its handshake, because the two records are separate log lines and LogQL has no join. The table is therefore planned for the Lanius side only if the `disconnect` record carries `client.address` (task 1.5 checks it). If it does not, the table is removed from this change, and the per-client bytes move to the Strix side as a follow-up, where the events are copied into PostgreSQL and can be joined by `session_id`.

**Consequences:** the traffic panels are estimates and say so in their titles. The per-client bytes table is conditional; the proposal does not promise it.

### 7. Strix rate-limit panel and fw01 access

**Context and problem:** the parallel change `track-rate-limit-and-traffic` makes Strix poll the OPNsense API of fw01 for the pf overload table `lanius_abuse`. Strix needs a key, an address and one egress rule.

**Considered options for the key:**

- **A. A SOPS-encrypted `strix-opnsense.sops.env` in `products/lanius/clusters/feather-core/lanius/`, through `secretGenerator`, consumed as environment variables.** The repository convention for application secrets (`grafana.sops.env` precedent). The key is encrypted at rest and in Git.
- **B. ExternalSecrets.** Not used in this repository (no `ExternalSecret` manifests exist).
- **C. A plain Secret.** Not allowed: the root `.sops.yaml` regex encrypts every `*.sops.env`, and plain secrets must not be committed.

**Decision:** A. The key is an API key with read access to the table `lanius_abuse` and nothing else. The pull request does not print it; the file is written with the operator's SOPS key outside the conversation.

**Egress:** one rule `strix-allow-opnsense-egress` from the `strix` pods to the OPNsense API address and TCP 443 (or the port the operator configures), and no other address. The address is not in the repository; the design keeps it as a value to be provided by the operator (open question in the proposal). The policy does not allow `0.0.0.0/0`.

**Strix environment:** `OPNSENSE_BASE_URL` (the API base URL, with the address from the operator) and `OPNSENSE_POLL_INTERVAL` (for example `60s`, to be fixed in the Strix change).

**Panel:** if Strix exposes its rate-limit metrics to Mimir (for example a gauge of blocked sources), a panel is added in this change; otherwise it is listed as a follow-up. No panel reads the pf table directly.

**Consequences:** the Strix pods gain a second egress destination. The rule is additive; it has no effect until Strix sends traffic to it.

### 8. Sensitive data in the dashboard

**Context and problem:** the dashboard shows addresses, UUIDs and usernames. Source addresses are personal data under GDPR, and usernames or UUIDs can be linked to a real account, so the dashboard treats all of them as personal data.

**Decision:**

- No panel or query writes data to a recording rule or to a new metric.
- No panel links to an external site with a value from the logs (data links are not used).
- Grafana's export (panel inspect and CSV download) is available to every user of the folder; the folder restriction of decision 2 is the control for it.
- The dashboard description states the purpose and the retention (Loki seven days, Mimir 365 days for the counters).

**Consequences:** nothing in the dashboard is copied outside Grafana. The Mimir counters hold no address, UUID or username, so their 365-day retention is unaffected by this change. The Loki event records, which hold addresses and UUIDs, keep seven days, and this change copies them nowhere.

## Risks / Trade-offs

- **The labels are assumed.** The Loki stream label and the flattened JSON field names come from the request and the Lanius contract, not from a live query. Task 1.2 checks them before the JSON is written.
- **Empty fields look broken until `record-login-identity` lands.** Usernames show `(empty)` and UUIDs are missing. This is the correct state for the deployed honeypot and is documented in the dashboard.
- **Folder restriction is manual.** A mistake in the Grafana UI exposes the folder to the Viewer role. Task 5.2 verifies it with a non-maintainer account.
- **Global sharing off.** Any dashboard that is shared publicly today stops working. Task 1.4 checks this first.
- **Estimates.** The traffic panels are payload only and are labelled that way; nobody should read them as bandwidth.

## Migration Plan

1. Merge this proposal pull request.
2. Preflight tasks in group 1 (read only, against the live Grafana and the Lanius series).
3. Code pull request `feat(grafana): add the internal lanius grafana dashboard`: JSON, generator entry, `grafana.ini` setting, Strix secret, environment and egress rule, with the OPNsense address supplied by the operator.
4. After merge: Flux reconciles, the sidecar writes the folder, the folder permissions are set by hand, and the checks of group 5 run.
5. Follow-up pull request (only when the maintainer asks): tick the task boxes and archive the change.

Rollback: remove the generator entry and the JSON file in one pull request; the sidecar then stops providing the dashboard. Whether Grafana keeps the dashboard's stored version history after its file is gone is verified in task 5.1, not assumed here. The Strix egress rule and the Secret are removed in the same pull request.

## Open Questions

1. Which Entra groups may read folder `Lanius`? (Maintainer.)
2. The OPNsense API address and port (operator).
3. Whether the fw01 access is split into its own change under `feat(products)` (maintainer).
4. The Loki stream label, `job` or `service_name` (task 1.2).
5. Whether `disconnect` records carry `client.address` (task 1.5). If not, the per-client bytes table moves to Strix.
6. Whether Strix exposes rate-limit metrics to Mimir (parallel change).
