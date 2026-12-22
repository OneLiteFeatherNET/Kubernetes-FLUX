## 1. step-ca claims

- [x] 1.1 Rebuild `release.sops.yaml` from the live HelmRelease values (projection onto the file's key structure, type check per leaf), set the claims, re-encrypt to the recipients in `.sops.yaml`; diff limited to the claims
- [x] 1.2 After merge: HelmRelease Ready, three step-ca pods rolled one at a time, `ca.json` in the ConfigMap shows the new claims

## 2. Alerting

- [x] 2.1 `certificate-expiring-soon`: threshold 14 → 7 days, comment, title and annotations updated

## 3. Re-issue and verify

- [x] 3.1 Re-issue the 31 step-ca certificates in `envoy` (Issuing condition); all Ready
- [x] 3.2 Every step-ca TLS secret in the cluster is valid for 30 days
- [x] 3.3 A request with `duration: 8760h` is refused (temporary test Certificate, deleted afterwards)
- [x] 3.4 Open the pull request `feat(step-ca): issue 30-day certificates in-cluster and 90-day via ACME`
- [x] 3.5 ACME check on Proxmox `pve-02` (forced order 2026-12-22): new certificate valid 90 days, served on :8006, verifies against the root
