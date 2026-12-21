## Context

All 31 cert-manager certificates from step-ca are two-year certificates in namespace `envoy`. ACME clients outside the cluster (Proxmox `pve-02`, CheckMK `monitoring01`) hold one-year certificates. step-issuer passes `CertificateRequest.spec.duration` to step-ca when set; otherwise the provisioner default applies.

## Decision drivers

- Shorter exposure of a leaked key; renewal exercised often enough to notice breakage.
- No expiry from a CA outage or cert-manager's issuance backoff (1h doubling, capped at 32h).
- Proxmox ACME renews only below 30 days remaining.
- No change per `Certificate` resource: the CA default carries the policy.

## Considered options

1. **30 days in-cluster, 90 days ACME** — chosen.
2. 7 days in-cluster, 30 days ACME — rejected: ~2 days of slack, a failure on Friday evening can expire before Monday; 30 days ACME makes Proxmox renew daily.
3. 24 hours in-cluster, 7 days ACME — rejected: 8 hours of slack, below cert-manager's own backoff after a few failures; Proxmox incompatible.

## Decision

Option 1, set as provisioner claims plus global ceiling. The SOPS file is rebuilt from the live HelmRelease values (no private age key on the operator machine) and re-encrypted to the public recipients in `.sops.yaml`.

## Consequences

- Good: two-year keys disappear within one renewal cycle; every certificate renews monthly.
- Neutral: about one issuance per certificate per 20 days (31 today), trivial load.
- Bad: a renewal failure becomes visible within days instead of months — intended, covered by the 7/3-day alerts.
