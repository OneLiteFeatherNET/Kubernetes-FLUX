## ADDED Requirements

### Requirement: The Simulation row is appended to the existing dashboard

THE Lanius Honeypot dashboard SHALL contain an expanded row titled "Simulation" below its last existing panel, and SHALL keep the existing panels with ids 1 to 15, their queries, titles and grid positions unchanged.

#### Scenario: Existing panels unchanged

- **GIVEN** the change is merged
- **WHEN** the dashboard JSON is compared with the version on `main`
- **THEN** the only additions are the row and the panels with ids 16 to 19, and no existing line is removed or modified

#### Scenario: Row is expanded

- **GIVEN** a maintainer opens the dashboard
- **WHEN** the Simulation row is shown
- **THEN** its three panels render without expanding the row

### Requirement: Simulated players are shown per pod and as the website maximum

THE dashboard SHALL show `lanius_simulated_players` as one series per pod and, in the same panel, the maximum across pods, and SHALL NOT show a sum across pods.

#### Scenario: Two pods

- **GIVEN** pod A reports 12 simulated players and pod B reports 7
- **WHEN** the players panel is shown
- **THEN** the per-pod series show 12 and 7, and the maximum series shows 12

#### Scenario: No sum in the query

- **GIVEN** the players panel is read
- **WHEN** its target expressions are inspected
- **THEN** no expression applies `sum` to `lanius_simulated_players`

### Requirement: Interaction rates are split by kind

THE dashboard SHALL show the rate of `lanius_simulation_interactions_total` per `kind` in a timeseries panel, and SHALL NOT combine the kinds into one series.

#### Scenario: Answered mention

- **GIVEN** a visitor mentions a simulated player and the player answers
- **WHEN** the rate panel is shown
- **THEN** the `mention` series and the `reply` series each rise, and the panel does not present them as one number

### Requirement: Counts over the selected range are split by kind without a total

THE dashboard SHALL show the increase of `lanius_simulation_interactions_total` over the selected range per `kind`, rounded, in a bar gauge panel, and SHALL NOT show a total across kinds.

#### Scenario: No total

- **GIVEN** the in-range panel is read
- **WHEN** its target expressions and transformations are inspected
- **THEN** no expression or transformation adds the kinds together

### Requirement: Descriptions state what the counts are not

EVERY panel of the Simulation row SHALL state in its description what it counts; THE interaction panels SHALL state that an answered mention or whisper is counted twice; THE players panel SHALL state that the website shows the maximum across pods, never the sum.

#### Scenario: Interaction panel description

- **GIVEN** the description of the rate panel or the in-range panel
- **WHEN** it is read
- **THEN** it says that a mention or whisper that gets a reply counts as two interactions, and that the kinds do not give a number of bots

#### Scenario: Players panel description

- **GIVEN** the description of the players panel
- **WHEN** it is read
- **THEN** it says that the website shows the maximum across pods and that the values are never summed

### Requirement: The simulation panels read Mimir only and show no personal data

THE simulation panels SHALL query only the datasource with UID `mimir`, SHALL NOT use Loki, and SHALL show only counts, the pod label and the `kind` label, never usernames, client addresses or UUIDs.

#### Scenario: Datasource references

- **GIVEN** the panels with ids 16 to 19 are rendered
- **WHEN** the datasource of each panel and target is read
- **THEN** every value is `{"type":"prometheus","uid":"mimir"}`

#### Scenario: Labels shown

- **GIVEN** the panels with ids 17 to 19 are shown
- **WHEN** their legends are read
- **THEN** they show only pod names and interaction kinds

### Requirement: Absent series show no data

IF the simulation is off, THEN the simulation panels SHALL show no data, and their queries SHALL NOT substitute zero.

#### Scenario: Simulation off

- **GIVEN** the simulation is off in a pod
- **WHEN** the players panel is shown
- **THEN** that pod has no series, and no zero line is drawn for it

#### Scenario: No fallback expression

- **GIVEN** the simulation panels are read
- **WHEN** their expressions are inspected
- **THEN** no expression uses `or vector(0)` or a similar fallback
