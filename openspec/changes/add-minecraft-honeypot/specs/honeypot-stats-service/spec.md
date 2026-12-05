## ADDED Requirements

### Requirement: The statistics service runs in its own namespace with read-only access to the telemetry stores

THE statistics service SHALL run in its own namespace, SHALL meet the restricted pod security profile, and SHALL have read access only to the metrics store and the event store. It SHALL NOT have any write access to either store. Its only write access is to its own database.

#### Scenario: Pod runs restricted

- **GIVEN** the statistics deployment is reconciled
- **WHEN** its pod security context is read
- **THEN** it runs as non-root with no privilege escalation and a read-only root filesystem

#### Scenario: No write access to the telemetry stores

- **GIVEN** the statistics service is running
- **WHEN** its credentials to the metrics store and the event store are read
- **THEN** they grant query access only

### Requirement: The statistics service reaches only its two query endpoints, its database pooler and DNS

THE statistics service SHALL send traffic only to the query endpoints of the metrics store and the event store, to the session pooler of its database, and to DNS. All other traffic SHALL be denied.

#### Scenario: Outbound to the internet

- **GIVEN** the network policy is applied
- **WHEN** the statistics service tries to reach an external host
- **THEN** the connection is denied

#### Scenario: Query to the stores

- **GIVEN** the network policy is applied
- **WHEN** the statistics service queries the metrics store
- **THEN** the connection is allowed

#### Scenario: Direct connection to the database instances

- **GIVEN** the network policy is applied
- **WHEN** the statistics service tries to reach the read-write service of the database instances
- **THEN** the connection is denied, and the connection to the session pooler is allowed

### Requirement: The statistics service stores its events in its own database through the session pooler

THE statistics service SHALL store its bots, sessions and events in the PostgreSQL database `strix` on the shared cluster, and SHALL connect only through the session pooler `feather-core-cluster-pg-pooler-rw`. It SHALL NOT use the transaction pooler, because its ingestion depends on session-level advisory locks.

#### Scenario: Connection through the session pooler

- **GIVEN** the statistics service has its database connection string
- **WHEN** the service opens its connection
- **THEN** the host is `feather-core-cluster-pg-pooler-rw` and the database is `strix`

#### Scenario: Advisory lock survives the connection

- **GIVEN** one replica holds the ingestion advisory lock
- **WHEN** the same replica runs its next ingestion batch
- **THEN** the lock is still held by that replica's session

### Requirement: Only one replica ingests at a time

WHILE two replicas run, THE statistics service SHALL allow exactly one replica to ingest events from the event store, selected by the database advisory lock. Every replica SHALL serve the public API.

#### Scenario: Two replicas start

- **GIVEN** both replicas start at the same time
- **WHEN** they try to take the advisory lock
- **THEN** exactly one replica holds it and ingests, and both replicas answer API requests

#### Scenario: Ingesting replica stops

- **GIVEN** the replica that holds the lock stops
- **WHEN** the lock is released with the session
- **THEN** the other replica takes the lock and continues ingestion from the stored cursor

### Requirement: Only the public statistics and per-bot endpoints are reachable through the public route

THE public HTTPS route for the statistics service SHALL expose exactly the endpoints `GET /v1/stats`, `GET /v1/bots`, `GET /v1/bots/{ip}` and `GET /v1/activity`. Health endpoints and every other path SHALL NOT be reachable through the public route.

#### Scenario: Statistics through the public route

- **WHEN** a client requests `/v1/stats` over HTTPS through the public route
- **THEN** the request reaches the statistics service

#### Scenario: Bot list and bot detail through the public route

- **WHEN** a client requests `/v1/bots` or `/v1/bots/{ip}` over HTTPS through the public route
- **THEN** the request reaches the statistics service

#### Scenario: Activity feed through the public route

- **WHEN** a client requests `/v1/activity` over HTTPS through the public route
- **THEN** the request reaches the statistics service

#### Scenario: Health endpoints through the public route

- **WHEN** a client requests `/healthz` or `/readyz` through the public route
- **THEN** the response is 404 and the request does not reach the statistics service

#### Scenario: Other path through the public route

- **WHEN** a client requests any other path, for example `/v1/stats/x`, through the public route
- **THEN** the response is 404 and the request does not reach the statistics service

### Requirement: Source addresses are published only in the per-bot views and the activity feed

THE public API SHALL publish a source address only in `GET /v1/bots`, `GET /v1/bots/{ip}` and `GET /v1/activity`. THE response of `GET /v1/stats` SHALL contain no source address, username or raw text.

#### Scenario: Statistics contain no address

- **GIVEN** the database holds events from at least one bot
- **WHEN** a client reads `GET /v1/stats` for any range
- **THEN** the response contains no IP address

#### Scenario: Bot view shows the address

- **GIVEN** a bot has sessions in the database
- **WHEN** a client requests `GET /v1/bots/{ip}` for its address
- **THEN** the response shows that address with the bot's sessions and events

### Requirement: Bot events are kept for 365 days

THE statistics service SHALL keep bots' events and sessions for 365 days after their timestamp, and SHALL delete older rows at least once a day. A bot row SHALL be kept while it has sessions.

#### Scenario: Event older than 365 days

- **GIVEN** an event is 366 days old
- **WHEN** the daily retention job runs
- **THEN** the event is deleted and no public endpoint returns it

#### Scenario: Event within the retention period

- **GIVEN** an event is 364 days old
- **WHEN** the daily retention job runs
- **THEN** the event is kept

### Requirement: The public route is HTTPS with a valid certificate

THE public route SHALL serve HTTPS with a certificate that a browser accepts, and SHALL NOT serve the statistics or the per-bot endpoints over plain HTTP.

#### Scenario: Plain HTTP request

- **WHEN** a client requests a public endpoint over HTTP
- **THEN** the client is redirected to HTTPS or refused

#### Scenario: HTTPS request

- **WHEN** a browser requests a public endpoint over HTTPS
- **THEN** the certificate is accepted without a warning

### Requirement: Only the website origins may read the public API from a browser

THE statistics service SHALL be deployed with the production origins of the OLF website as its CORS allowlist, and with no other origin.

#### Scenario: Website origin allowed

- **GIVEN** the deployed allowlist contains the production website origin
- **WHEN** the website requests the public API from the browser
- **THEN** the request is accepted

#### Scenario: Foreign origin refused

- **GIVEN** the deployed allowlist contains only the OLF website origins
- **WHEN** a page from another domain requests the public API from the browser
- **THEN** the browser receives no allow-origin header for that page
