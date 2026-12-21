## ADDED Requirements

### Requirement: Opt-in root distribution

WHEN a namespace carries the label `trust.onelitefeather.net/olf-root: "true"`, THE cluster SHALL provide a ConfigMap `onelitefeather-root-ca` in that namespace whose key `ca.crt` contains exactly the OneLiteFeather root certificate (SHA-256 `8E:D1:3E:45:9B:5F:B2:2D:F3:CA:A5:F9:9F:4C:19:D9:B4:0A:46:85:43:62:36:E8:A5:60:9E:61:ED:1A:19:0E`).

#### Scenario: Labelled namespace receives the root

- **GIVEN** namespace `lanius` with the label `trust.onelitefeather.net/olf-root: "true"`
- **WHEN** trust-manager reconciles the Bundle `onelitefeather-root-ca`
- **THEN** ConfigMap `lanius/onelitefeather-root-ca` exists
- **AND** its `ca.crt` has the SHA-256 fingerprint above

#### Scenario: Unlabelled namespace receives nothing

- **GIVEN** a namespace without the label
- **WHEN** trust-manager reconciles
- **THEN** no ConfigMap `onelitefeather-root-ca` exists in that namespace

### Requirement: Root only

THE Bundle `onelitefeather-root-ca` SHALL NOT include public or distribution CAs.

#### Scenario: Bundle content

- **GIVEN** the Bundle `onelitefeather-root-ca`
- **WHEN** its target ConfigMap is read
- **THEN** `ca.crt` contains exactly one certificate

### Requirement: Lanius uses the distributed root

Strix in namespace `lanius` SHALL read its OPNsense CA from ConfigMap `onelitefeather-root-ca`, and THE repository SHALL NOT contain a separate copy of the root under `products/lanius/`.

#### Scenario: Strix still verifies fw01

- **GIVEN** Strix mounts `onelitefeather-root-ca` at `/etc/strix/opnsense-ca`
- **WHEN** Strix calls `https://fw01.onelite.feather:8444`
- **THEN** the TLS handshake verifies against the root
- **AND** Strix reports no certificate error
