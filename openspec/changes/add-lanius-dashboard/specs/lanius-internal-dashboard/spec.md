## ADDED Requirements

### Requirement: The dashboard is provisioned from Git into its own folder

THE Lanius dashboard SHALL be provisioned from a JSON file in `services/observability/clusters/feather-core/grafana/dashboards/lanius/` through a ConfigMap with label `grafana_dashboard: "1"` and annotation `grafana_folder: Lanius`, and SHALL NOT be created through the Grafana API or the UI.

#### Scenario: Dashboard appears after reconciliation

- **GIVEN** the change is merged and Flux has reconciled the observability layer
- **WHEN** the Grafana sidecar has written the ConfigMap
- **THEN** a dashboard titled "Lanius Honeypot" exists in folder `Lanius`

#### Scenario: Edit outside Git

- **GIVEN** a maintainer edits the dashboard in the Grafana UI
- **WHEN** the sidecar next writes the ConfigMap
- **THEN** the edit is replaced by the version in Git

### Requirement: Panels read only the Mimir and Loki datasources by UID

EVERY panel and variable of the dashboard SHALL reference its datasource by UID, `mimir` for Prometheus queries and `loki` for log queries, and SHALL NOT reference any other datasource.

#### Scenario: Datasource references

- **GIVEN** the dashboard JSON is rendered
- **WHEN** the datasource of each panel and target is read
- **THEN** every value is `{"type":"prometheus","uid":"mimir"}` or `{"type":"loki","uid":"loki"}`

### Requirement: Public sharing is disabled for the whole Grafana instance

THE Grafana configuration SHALL set `[public_dashboards] enabled = false` and `[snapshots] external_enabled = false`, so that no dashboard, including the Lanius dashboard, can be shared publicly or as an external snapshot.

#### Scenario: Share menu

- **GIVEN** the setting is applied
- **WHEN** a maintainer opens the share menu of the Lanius dashboard
- **THEN** no public dashboard link and no external snapshot can be created

#### Scenario: Existing public links

- **GIVEN** the setting is applied
- **WHEN** an unauthenticated client requests a previously shared public dashboard URL
- **THEN** the request is refused

### Requirement: Folder Lanius is readable only by the maintainers

THE folder `Lanius` SHALL grant read access only to the maintainers' group, and the restriction SHALL be set in Grafana and verified by a maintainer, because folder permissions are not provisioned from Git.

#### Scenario: Non-maintainer account

- **GIVEN** a Grafana account that is not a maintainer and has the Viewer role
- **WHEN** it opens folder `Lanius`
- **THEN** Grafana denies access and the dashboard is not listed

#### Scenario: Maintainer account

- **GIVEN** a maintainer account
- **WHEN** it opens folder `Lanius`
- **THEN** the dashboard is listed and its panels load

### Requirement: Mimir panels show every raw protocol version without mapping

THE dashboard SHALL show the handshakes by `protocol_version` in a table that lists every value that the counter `lanius_handshakes_total` carries, as its raw decimal string, with no value mapping and no filter, sorted by count in descending order.

#### Scenario: Protocol version without a known Minecraft release

- **GIVEN** the honeypot has counted handshakes with protocol version `999`
- **WHEN** the table is shown for the selected range
- **THEN** a row shows `999` with its count, and the row is not hidden or renamed

#### Scenario: Descending order

- **GIVEN** two protocol versions with 10 and 3 handshakes
- **WHEN** the table is shown
- **THEN** the row with 10 is listed first

### Requirement: Mimir panels show intent, logins, commands, payloads, brands and countries

THE dashboard SHALL show handshakes over time by `intent`, admitted logins by `country`, commands by `command`, payloads by `kind` and `source`, client brands by `brand`, and handshakes by `country`, each from the counters of the Lanius telemetry contract with `job="lanius"`.

#### Scenario: Admitted logins are not attempts

- **GIVEN** the logins panel is shown
- **WHEN** its title is read
- **THEN** it says that it counts admitted logins, and the login attempts are shown in the Loki table

### Requirement: The login attempts table shows the full client identity to maintainers

THE dashboard SHALL show recent login attempts in a Loki table with time, `attributes_client_address`, `attributes_lanius_username`, the full `attributes_lanius_client_uuid`, `attributes_lanius_client_uuid_kind` and `attributes_lanius_protocol_version`, and SHALL NOT truncate the UUID or mask the address.

#### Scenario: Empty username

- **GIVEN** a login attempt was recorded with an empty username
- **WHEN** the table is shown
- **THEN** the username column shows `(empty)`

#### Scenario: Full UUID

- **GIVEN** a login attempt carries a client UUID
- **WHEN** the table is shown
- **THEN** the complete UUID appears in its column

### Requirement: Top lists are computed over the selected range

THE dashboard SHALL show the top 20 usernames and the top 20 server addresses from the `login` and `handshake` events of the stream `{job="lanius"}`, counted over the selected time range.

#### Scenario: Range beyond retention

- **GIVEN** the selected range is longer than seven days
- **WHEN** the top usernames are shown
- **THEN** only the events still retained by Loki are counted, and the panel description states the seven-day retention

### Requirement: Commands and chat text are displayed as data only

THE dashboard SHALL show recent commands and chat messages only in table or logs panels, and SHALL NOT place attacker-controlled text (usernames, chat, commands, client brands) in a text panel, a panel title, a data link or a variable value.

#### Scenario: Chat text containing markup

- **GIVEN** a chat message contains markdown or HTML markup
- **WHEN** the table is shown
- **THEN** the text is displayed as plain text and no link or element is rendered from it

### Requirement: Traffic panels are labelled as estimates of payload bytes

THE traffic panels SHALL compute throughput from the counter `lanius_bytes_total` by `direction`, SHALL state in their titles that the values are estimated payload throughput, and SHALL NOT claim wire or link utilisation.

#### Scenario: Share of 1 Gbit/s

- **GIVEN** the gauge of the share of 1 Gbit/s is shown
- **WHEN** its title is read
- **THEN** it says "estimated share of 1 Gbit/s (payload only)"

#### Scenario: Per-client bytes conditional on the record

- **GIVEN** the `disconnect` record does not carry `client.address`
- **WHEN** the dashboard is reviewed before merge
- **THEN** the per-client bytes table is not included, and the Strix side is listed as the owner of that view

### Requirement: No new copy of addresses, UUIDs or usernames is created

THE dashboard change SHALL NOT define recording rules, alert rules or metrics that copy source addresses, client UUIDs or usernames into Mimir, and SHALL NOT export them to any other system.

#### Scenario: Review of the change

- **GIVEN** the code pull request is open
- **WHEN** the generator entries and the JSON are reviewed
- **THEN** no recording rule, alert rule or new metric references `client.address`, `client_uuid` or `username`

### Requirement: Strix reaches the fw01 API only for the rate-limit table

THE `strix` pods SHALL reach only the OPNsense API address of fw01 on its configured TCP port, in addition to the existing egress rules, and SHALL receive the API key only as a SOPS-encrypted Secret mounted through environment variables.

#### Scenario: Egress to the API

- **GIVEN** the network policy `strix-allow-opnsense-egress` is applied
- **WHEN** a Strix pod connects to the OPNsense API address on the configured port
- **THEN** the connection is allowed

#### Scenario: Egress elsewhere

- **GIVEN** the network policy is applied
- **WHEN** a Strix pod connects to any other external address
- **THEN** the connection is denied

#### Scenario: Secret in Git

- **GIVEN** the repository is reviewed
- **WHEN** the file `strix-opnsense.sops.env` is read
- **THEN** it is SOPS-encrypted and contains no plain key or secret
