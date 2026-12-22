## ADDED Requirements

### Requirement: Own certificate per firewall

EACH Helsinki firewall SHALL serve on port 8444 a certificate issued by the OneLiteFeather CA that names the firewall itself (`fwNN.onelite.feather`, `fwNN.hel.int.onelitefeather.net`) and the CARP VIP names (`fw.onelite.feather`, `fw.hel.int.onelitefeather.net`).

#### Scenario: fw02 answers with its own name

- **GIVEN** the push job has run and the nightly GUI restart has passed
- **WHEN** a client connects to `fw02.onelite.feather:8444` and verifies against the root
- **THEN** the handshake succeeds

#### Scenario: VIP after failover

- **GIVEN** fw02 is CARP MASTER
- **WHEN** a client connects to `fw.onelite.feather:8444`
- **THEN** the certificate verifies for `fw.onelite.feather`

### Requirement: Automatic renewal without rule changes

WHEN cert-manager has renewed a firewall certificate, THE push job SHALL install it on that firewall within 6 hours through the Trust API, and THE renewal SHALL NOT change the firewall's filter or NAT rule set.

#### Scenario: Renewal reaches the firewall

- **GIVEN** cert-manager renewed `fw01-gui`
- **WHEN** the next push job runs
- **THEN** it logs `fw01.onelite.feather: pushed new certificate`
- **AND** the following run logs `up to date`

### Requirement: Least privilege

THE API user `cert-push` SHALL hold only the privilege "System: Trust: Certificates".

#### Scenario: Other API refused

- **GIVEN** the `cert-push` API key
- **WHEN** it calls `GET /api/core/service/search`
- **THEN** the firewall answers 403

### Requirement: Push failure is visible

WHEN the push CronJob has not succeeded for 13 hours, THE alert `opnsense-cert-push-stale` SHALL fire.

#### Scenario: Firewall unreachable

- **GIVEN** both runs in 12 h failed
- **WHEN** the alert evaluates after 13 h
- **THEN** `opnsense-cert-push-stale` fires
