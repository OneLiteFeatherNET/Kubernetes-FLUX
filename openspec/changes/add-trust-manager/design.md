## Context

The OneLiteFeather CA (step-ca, HA since 2026-12-21) signs the internal `*.apps.onelite.feather` names and a growing set of hosts outside the cluster (OPNsense `fw01`, Proxmox `pve-02`, CheckMK `monitoring01`). Inside the cluster only Lanius/Strix verifies such an endpoint today, with a hand-copied root.

## Decision drivers

- One source for the root inside the cluster; a root change (not before 2035) is one edit.
- No ConfigMap in namespaces that do not need it.
- No new bootstrap dependency: nothing on the way to step-ca may need the bundle.

## Considered options

1. **trust-manager, opt-in by namespace label** — chosen.
2. trust-manager into all namespaces — rejected: a ConfigMap in 60+ namespaces for one consumer; every new namespace gets it unasked.
3. No trust-manager, keep per-app copies — rejected: copies drift and multiply with every new internal endpoint.

## Decision

Option 1. Details:

- **Source inline, not from step-ca.** trust-manager reads sources only from its trust namespace (`cert-manager`); the root lives in `step-ca`. The root is public and stable until 2035, so an inline PEM in Git is the simplest correct source. A test (fingerprint check) guards against a typo.
- **Bundle in the certificates layer.** The CRD arrives with the HelmRelease in `foundation-certificates-operators` (`wait: true`); a Bundle in the same layer would fail dry-run on a fresh cluster. `foundation-certificates` depends on the operators layer.
- **Webhook certificate.** The chart issues its webhook certificate through cert-manager (self-signed Issuer). The HelmRelease therefore `dependsOn` the cert-manager HelmRelease.
- **Label** `trust.onelitefeather.net/olf-root: "true"`.

## Consequences

- Good: one place for the root; new consumers add one namespace label and a volume.
- Neutral: one more small controller (1 replica is enough; it only writes ConfigMaps, outages delay updates but do not break existing ConfigMaps).
- Bad: the root PEM exists twice in Git (step-ca SOPS values and the Bundle). Acceptable: it is public and changes once per decade.
