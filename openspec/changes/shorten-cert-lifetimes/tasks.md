## 1. step-ca claims

- [ ] 1.1 Rebuild `release.sops.yaml` from the live HelmRelease values (projection onto the file's key structure, type check per leaf), set the claims, re-encrypt to the recipients in `.sops.yaml`; diff limited to the claims
- [ ] 1.2 After merge: HelmRelease Ready, three step-ca pods rolled one at a time, `ca.json` in the ConfigMap shows the new claims

## 2. Alerting

- [ ] 2.1 `certificate-expiring-soon`: threshold 14 → 7 days, comment, title and annotations updated

## 3. Re-issue and verify

- [ ] 3.1 Re-issue the 31 step-ca certificates in `envoy` (Issuing condition); all Ready
- [ ] 3.2 Every step-ca TLS secret in the cluster is valid for 30 days
- [ ] 3.3 A request with `duration: 8760h` is refused (temporary test Certificate, deleted afterwards)
- [ ] 3.4 Open the pull request `feat(step-ca): issue 30-day certificates in-cluster and 90-day via ACME`
