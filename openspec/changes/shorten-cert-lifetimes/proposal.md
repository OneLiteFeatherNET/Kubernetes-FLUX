## Why

Every certificate the OneLiteFeather CA (step-ca) issues to the cluster lives two years: no `Certificate` sets `spec.duration`, so step-ca's `defaultTLSCertDuration` (17520h) applies, and `maxTLSCertDuration` allows up to 15 years. A leaked key stays usable for up to two years, and renewal runs so rarely that a broken renewal path would go unnoticed for months. step-ca is highly available since 2026-12-21, so short lifetimes no longer risk mass expiry from a single CA pod.

## What Changes

- step-ca claims (in the SOPS-encrypted `release.sops.yaml`):
  - JWK provisioner `admin@onelitefeather.net` (used by step-issuer/cert-manager): default 720h (30 days), max 2160h (90 days).
  - ACME provisioner `acme` (Proxmox, CheckMK, later OPNsense): default and max 2160h (90 days). Not shorter: Proxmox renews only when fewer than 30 days remain.
  - Global: default 720h, max 2160h, so no future provisioner inherits multi-year certificates.
- The 31 existing step-ca certificates (all in namespace `envoy`, hot-reloaded by Envoy) are re-issued once after rollout.
- Grafana alert `certificate-expiring-soon` drops from 14 to 7 days. With 30-day certificates renewing at 10 days left, 14 days would fire before every normal renewal.

**Commit types and scopes:** this proposal ships as `docs(openspec)`; the implementation as `feat(step-ca)`.

## Out of scope and non-goals

- No lifetimes below 30 days. cert-manager backs off failed issuance up to 32h; 10 days of slack covers that and a long weekend.
- SSH certificate claims stay unchanged (item "SSH certificates" is a separate change).
- Certificates issued outside cert-manager and ACME (e.g. the hand-issued OPNsense GUI certificate until 2030) are not re-issued here; they move to ACME in a later change.

## Impact

- New capability `certificate-lifetimes` (see `specs/certificate-lifetimes/spec.md`).
- Changed: `foundation/certificates/clusters/feather-core/step-certificates/release.sops.yaml`, `services/observability/clusters/feather-core/grafana/alerting/rules.yaml`.
