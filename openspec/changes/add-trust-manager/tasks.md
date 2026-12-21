## 1. trust-manager (operators layer)

- [ ] 1.1 `foundation/certificates/base/trust-manager/`: `kustomization.yaml`, HelmRelease `trust-manager` (namespace `cert-manager`, chart `trust-manager` `=v0.26.0` from `jetstack`, label `flux.onelitefeather.dev/remediation: retries-only`, `dependsOn: cert-manager`)
- [ ] 1.2 Overlay `foundation/certificates/clusters/feather-core/trust-manager/`: values `app.trust.namespace: cert-manager`, `secretTargets.enabled: false`, `priorityClassName: system-cluster-critical`, resources requests/limits, fr-rosenau affinity like cert-manager
- [ ] 1.3 List the overlay in `foundation/layers/feather-core/certificates-operators/kustomization.yaml`

## 2. Bundle (certificates layer)

- [ ] 2.1 `foundation/certificates/clusters/feather-core/trust-bundles/`: Bundle `onelitefeather-root-ca` (inline root PEM, `useDefaultCAs: false`, target ConfigMap key `ca.crt`, namespaceSelector `trust.onelitefeather.net/olf-root: "true"`)
- [ ] 2.2 Check the inline PEM's SHA-256 fingerprint equals `8E:D1:3E:…:19:0E` before commit
- [ ] 2.3 List it in `foundation/layers/feather-core/certificates/kustomization.yaml`

## 3. Lanius

- [ ] 3.1 Label namespace `lanius` with `trust.onelitefeather.net/olf-root: "true"`
- [ ] 3.2 Strix volume `opnsense-ca` → ConfigMap `onelitefeather-root-ca`
- [ ] 3.3 Remove `onelitefeather-root-ca.crt` and the `strix-opnsense-ca` configMapGenerator

## 4. Verify

- [ ] 4.1 `.github/scripts/validate.sh` green
- [ ] 4.2 After merge: trust-manager Ready; `lanius/onelitefeather-root-ca` exists with the expected fingerprint; no such ConfigMap in an unlabelled namespace (e.g. `default`)
- [ ] 4.3 Strix pods restarted and Ready; Strix logs show no TLS error against `fw01.onelite.feather:8444`
- [ ] 4.4 Open the pull request `feat(certificates): distribute the OneLiteFeather root with trust-manager`
