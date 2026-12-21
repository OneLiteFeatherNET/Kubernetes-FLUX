## Why

Workloads that talk TLS to internal services signed by the OneLiteFeather CA (step-ca, root SHA-256 `8E:D1:3E:45:…:19:0E`) need the root certificate to verify them. Today each workload carries its own copy: `products/lanius` ships `onelitefeather-root-ca.crt` through a `configMapGenerator` so Strix can verify the OPNsense API on `fw01.onelite.feather:8444`. More internal endpoints get step-ca certificates soon (Proxmox, OPNsense, CheckMK via ACME), so per-app copies would multiply. trust-manager distributes the root once, from one place, into the namespaces that ask for it.

## What Changes

- trust-manager installed from the official `jetstack/trust-manager` chart, pinned (`v0.26.0`), in namespace `cert-manager` (its trust namespace), through the existing `jetstack` HelmRepository. Layer: `foundation-certificates-operators`.
- One `Bundle` `onelitefeather-root-ca` (layer `foundation-certificates`, after the CRD exists):
  - source: the root certificate inline (public, valid until 2035-03-13); no default/public CAs (`useDefaultCAs: false`);
  - target: ConfigMap `onelitefeather-root-ca`, key `ca.crt`;
  - only namespaces labelled `trust.onelitefeather.net/olf-root: "true"` (opt-in).
- Lanius is the first consumer: namespace `lanius` gets the label, Strix mounts `onelitefeather-root-ca` instead of `strix-opnsense-ca`; the local copy and its `configMapGenerator` are removed.

**Commit types and scopes:** this proposal ships as `docs(openspec)`; the implementation as `feat(certificates)` (trust-manager, Bundle) together with the Lanius switch, which is part of the same feature.

## Out of scope and non-goals

- No bundle that includes the public CAs. A workload that replaces its whole trust store gets a second Bundle in a later change.
- No distribution into all namespaces; opt-in only.
- No Secret targets (`secretTargets` stays disabled).
- No change to step-ca, cert-manager issuers or existing Certificates.

## Impact

- New capability `internal-trust-distribution` (see `specs/internal-trust-distribution/spec.md`).
- New files: `foundation/certificates/base/trust-manager/`, `foundation/certificates/clusters/feather-core/trust-manager/` (operators layer), `foundation/certificates/clusters/feather-core/trust-bundles/` (certificates layer).
- Changed: both layer entries, `products/lanius/clusters/feather-core/lanius/{namespace,strix,kustomization}.yaml`; removed: `products/lanius/clusters/feather-core/lanius/onelitefeather-root-ca.crt`.
