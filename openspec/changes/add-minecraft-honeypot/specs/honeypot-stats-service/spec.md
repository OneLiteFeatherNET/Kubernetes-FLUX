## ADDED Requirements

### Requirement: The statistics service runs in its own namespace with read-only access

THE statistics service SHALL run in its own namespace, SHALL meet the restricted pod security profile, and SHALL have read access only to the metrics store and the event store. It SHALL NOT have any write access to either store.

#### Scenario: Pod runs restricted

- **GIVEN** the statistics deployment is reconciled
- **WHEN** its pod security context is read
- **THEN** it runs as non-root with no privilege escalation and a read-only root filesystem

#### Scenario: No write access

- **GIVEN** the statistics service is running
- **WHEN** its credentials to the stores are read
- **THEN** they grant query access only

### Requirement: The statistics service reaches only its two stores and DNS

THE statistics service SHALL send traffic only to the query endpoints of the metrics store and the event store, and to DNS. All other traffic SHALL be denied.

#### Scenario: Outbound to the internet

- **GIVEN** the network policy is applied
- **WHEN** the statistics service tries to reach an external host
- **THEN** the connection is denied

#### Scenario: Query to the stores

- **GIVEN** the network policy is applied
- **WHEN** the statistics service queries the metrics store
- **THEN** the connection is allowed

### Requirement: Only the statistics endpoint is public

THE public HTTPS route for the statistics service SHALL expose only the statistics endpoint. Health endpoints and every other path SHALL NOT be reachable through the public route.

#### Scenario: Statistics through the public route

- **WHEN** a client requests the statistics endpoint over HTTPS through the public route
- **THEN** the request reaches the statistics service

#### Scenario: Other path through the public route

- **WHEN** a client requests any other path through the public route
- **THEN** the response is 404 and the request does not reach the statistics service

### Requirement: The public route is HTTPS with a valid certificate

THE public route SHALL serve HTTPS with a certificate that a browser accepts, and SHALL NOT serve the statistics endpoint over plain HTTP.

#### Scenario: Plain HTTP request

- **WHEN** a client requests the statistics endpoint over HTTP
- **THEN** the client is redirected to HTTPS or refused

#### Scenario: HTTPS request

- **WHEN** a browser requests the statistics endpoint over HTTPS
- **THEN** the certificate is accepted without a warning

### Requirement: Only the website origins may read the statistics from a browser

THE statistics service SHALL be deployed with the production origins of the OLF website as its CORS allowlist, and with no other origin.

#### Scenario: Website origin allowed

- **GIVEN** the deployed allowlist contains the production website origin
- **WHEN** the website requests the statistics from the browser
- **THEN** the request is accepted

#### Scenario: Foreign origin refused

- **GIVEN** the deployed allowlist contains only the OLF website origins
- **WHEN** a page from another domain requests the statistics from the browser
- **THEN** the browser receives no allow-origin header for that page
