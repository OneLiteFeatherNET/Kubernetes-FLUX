## 1. Preflight

- [ ] 1.1 Pick the Ingot `main` commit to pin: the newest commit that changes `charts/ingot` and passes the chart tests, and record its SHA in the code PR
- [ ] 1.2 Confirm the nightly digest of `ghcr.io/onelitefeathernet/ingot` serves `/api/status/ready` (registry read, not the cluster); if not, set `probes.readinessPath` to `/api/status/health` for the cutover
- [ ] 1.3 Render the chart at the pinned commit with the new staging values (`helm template`) and check the names `ingot` and `ingot-dashboard`, the selector, the env list and the mounts for conflicts
- [ ] 1.4 Record the upstream objects to remove (`kubectl get deploy,svc,sa,pdb -n reposilite-staging`, read only) and whether `ingot-dashboard` objects exist and who owns them
- [ ] 1.5 Check how flux-local treats a HelmRelease whose chart comes from a GitRepository, and decide whether `.github/flux-local-exclude.txt` needs `clusters/feather-core::services-development::reposilite-staging/reposilite`

## 2. Chart source

- [ ] 2.1 Add `foundation/sources/clusters/feather-core/sources/ingot-chart.yaml` with the GitRepository `ingot-chart` (`flux-system`, `https://github.com/OneLiteFeatherNET/ingot`, `ref: {branch: main, commit: <pinned SHA>}`, `interval: 10m`)
- [ ] 2.2 Register `ingot-chart.yaml` in `foundation/sources/clusters/feather-core/sources/kustomization.yaml`

## 3. Staging overlay

- [ ] 3.1 In `services/development/clusters/feather-core/reposilite-staging/kustomization.yaml`, add a JSON 6902 patch for the HelmRelease `reposilite` that replaces `/spec/chart` with the GitRepository chart source (`chart: ./charts/ingot`, `sourceRef` to `ingot-chart`, `reconcileStrategy: Revision`)
- [ ] 3.2 Rewrite the staging values in `release.yaml` as in the design table: `mode: split`, `fullnameOverride: ingot`, `image.digest` with the `ingot-staging` marker, `database`, `clusterBus`, `opentelemetry`, `dashboard` block (two replicas, probes, resources, affinity, labels, `rollingUpdate`), `podDisruptionBudget.enabled: true`, and the affinity label `ingot`
- [ ] 3.3 Remove from `env` the variables the chart owns: `INGOT_CLUSTER_URL`, `INGOT_CLUSTER_CREDENTIALS`, `REPOSILITE_LOCAL_DATABASE`, `JDK_JAVA_OPTIONS`, and the `OTEL_*` variables. Keep `JAVA_OPTS`, `INGOT_LOCAL_DEFAULTFRONTEND`, `INGOT_TRUSTED_PROXIES`
- [ ] 3.4 Keep the post renderer for what the chart cannot express: `priorityClassName: feather-low` and `enableServiceLinks: false` on `ingot` and `ingot-dashboard`, `defaultMode: 288` on the volume `ingot-cluster-credentials`, and the `images` entry for `ghcr.io/onelitefeathernet/ingot-dashboard` with the `ingot-dashboard-staging` marker
- [ ] 3.5 Remove `dashboard.yaml` and its entry in `kustomization.yaml`, and change the Secret generator key of `ingot-nats-creds` from `ingot-staging.creds` to `nats.creds` (the encrypted file is unchanged)
- [ ] 3.6 Confirm `ingress.yaml`, `ingot-nats.yaml` and `repositories-pvc.yaml` need no change (the Cloudflare ingress still targets `ingot-dashboard:8080`)

## 4. Validation

- [ ] 4.1 Run `./.github/scripts/validate.sh`
- [ ] 4.2 Run `kubectl kustomize` on the staging overlay and check that no object named `reposilite` or `reposilite-*` workload remains and that the three image markers are where the design says
- [ ] 4.3 Render the production overlay `services/development/clusters/feather-core/reposilite` before and after the change and confirm the output is byte-identical
- [ ] 4.4 Run `.github/scripts/check-sops-encryption.py` only if an encrypted file changed (none is expected)

## 5. Cutover runbook (maintainer, after the code PR is merged)

- [ ] 5.1 Announce the short staging downtime in the team channel before the merge
- [ ] 5.2 After the merge, watch the HelmRelease `reposilite` in `reposilite-staging`; if the upgrade fails on the `ingot-dashboard` ownership, delete the three old objects by hand, then reconcile the HelmRelease once
- [ ] 5.3 Verify the pods are named `ingot-*`, the upstream Deployment and Service `reposilite` are gone, and `https://repo-staging.onelitefeather.dev` answers through the dashboard
- [ ] 5.4 Verify the server logs show the cluster bus connection and the database connection without errors

## 6. Code pull request

- [ ] 6.1 Open the code pull request under the title `feat(reposilite-staging): run the staging instance on the ingot chart`; no files under `openspec/` in it
