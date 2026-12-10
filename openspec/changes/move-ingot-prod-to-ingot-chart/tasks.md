## 1. Preflight

- [ ] 1.1 Pick the Ingot `main` commit to pin (the commit staging runs or newer, with passing chart tests) and record its SHA in the code PR
- [ ] 1.2 Render the production overlay with the Ingot chart at that commit (`helm template`) and confirm the names `reposilite`, the selector, env, volumes, init container and the absence of a PodDisruptionBudget from the chart

## 2. Chart source

- [ ] 2.1 Add `foundation/sources/clusters/feather-core/sources/ingot-chart-prod.yaml` with the GitRepository `ingot-chart-prod` (`flux-system`, `ref: {branch: main, commit: <pinned SHA>}`, `interval: 10m`)
- [ ] 2.2 Register it in `foundation/sources/clusters/feather-core/sources/kustomization.yaml`

## 3. Production overlay

- [ ] 3.1 In `services/development/clusters/feather-core/reposilite/kustomization.yaml`, add a JSON 6902 patch that replaces `/spec/chart` of the HelmRelease `reposilite` with `./charts/ingot` from `ingot-chart-prod` and `reconcileStrategy: Revision`
- [ ] 3.2 Add to `release.yaml`: `nameOverride` and `fullnameOverride` `reposilite`, `mode: allInOne`, `probes.readinessPath: /api/status/health`, `rollingUpdate.maxUnavailable: 0`, `deployment.shutdown.preStopSeconds: 10`, `podDisruptionBudget.enabled: false`; keep every other value and the post renderer

## 4. Validation

- [ ] 4.1 Run `./.github/scripts/validate.sh`
- [ ] 4.2 Render the staging overlay before and after and confirm it is byte-identical

## 5. Rollout (after merge)

- [ ] 5.1 Watch the HelmRelease and the rolling update until three pods of the new template are ready; check `https://repo.onelitefeather.dev/` and a download

## 6. Pull request

- [ ] 6.1 Open the code PR `feat(reposilite): run production on the ingot chart`
