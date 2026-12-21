## ADDED Requirements

### Requirement: In-cluster certificate lifetime

WHEN cert-manager requests a certificate from step-ca through provisioner `admin@onelitefeather.net` without a duration, THE CA SHALL issue it with a validity of 30 days, and THE CA SHALL reject durations above 90 days.

#### Scenario: Default lifetime

- **GIVEN** a `Certificate` with `issuerRef` `StepClusterIssuer/step-ca-issuer` and no `spec.duration`
- **WHEN** cert-manager issues it
- **THEN** the certificate's notAfter minus notBefore is 30 days (±1 minute backdate)

#### Scenario: Too long a duration

- **GIVEN** a `Certificate` with `spec.duration: 8760h`
- **WHEN** cert-manager issues it
- **THEN** step-ca refuses the request

### Requirement: ACME certificate lifetime

WHEN an ACME client orders a certificate through provisioner `acme`, THE CA SHALL issue it with a validity of 90 days at most.

#### Scenario: Proxmox renewal

- **GIVEN** Proxmox `pve-02` renews its ACME certificate
- **WHEN** the order completes
- **THEN** the new certificate is valid for 90 days

### Requirement: Expiry alerting fits the lifetime

THE warning alert `certificate-expiring-soon` SHALL fire only below 7 days remaining, so that a certificate renewing normally at 10 days remaining never fires it.

#### Scenario: Normal renewal stays quiet

- **GIVEN** a 30-day certificate that renews at 10 days remaining
- **WHEN** the alert rules evaluate
- **THEN** no certificate alert fires
