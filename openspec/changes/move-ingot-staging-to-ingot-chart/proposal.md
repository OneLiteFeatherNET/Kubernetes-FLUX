## Why

The Ingot staging instance in namespace `reposilite-staging` runs on the upstream Reposilite Helm chart (`reposilite` 1.4.6 from the HelmRepository `reposilite`). Its pods are therefore named `reposilite-*`, although the software they run is Ingot. Ingot ships its own chart in `charts/ingot` of its repository, with a split server and dashboard mode, names that follow Ingot, and the hardening the dashboard needs. This change moves the staging release onto that chart, so the workloads are named `ingot-*`.

The chart is not published yet: the OCI reference `oci://ghcr.io/onelitefeathernet/charts/ingot` does not exist, because the chart is released with the Ingot release that is on hold. The staging release therefore takes the chart from Git, from a pinned commit of the Ingot repository.

Namespace, database (MariaDB `reposilite_staging`), buckets, the repositories volume and the data stay as they are. The PostgreSQL move (`add-ingot-staging-postgres`) and the namespace rename are later, separate changes. The production instance in namespace `reposilite` uses the same base release and must not change.

## What Changes

- A Flux `GitRepository` `ingot-chart` in `flux-system` for `https://github.com/OneLiteFeatherNET/ingot`, pinned to `branch: main` and a commit, in the sources layer next to the other chart sources.
- The staging overlay `services/development/clusters/feather-core/reposilite-staging/` replaces the chart reference of the base HelmRelease with the Ingot chart from that GitRepository (`chart: ./charts/ingot`, `reconcileStrategy: Revision`). The base stays unchanged and keeps serving production.
- Staging values move to the Ingot chart (`mode: split`, `fullnameOverride: ingot`, the typed `database`, `clusterBus` and `opentelemetry` blocks, `dashboard` block with two replicas). The few settings the chart cannot express move to a post renderer, as today.
- The dashboard Deployment, Service and PodDisruptionBudget in `dashboard.yaml` are replaced by the chart's dashboard workload. The Service name `ingot-dashboard` and port 8080 stay, so the Cloudflare tunnel ingress is unchanged.
- The NATS credentials Secret gets the key `nats.creds`, which is the file name the chart expects. The Secret name and its encrypted content do not change.
- The HelmRelease keeps its name `reposilite` and its Helm release name, so the chart switch is an upgrade of one release, not a new one.
- Cutover runbook: the old upstream objects (Deployment, Service, ServiceAccount `reposilite`) are removed by Helm, and the old `ingot-dashboard` objects are removed by Flux prune or by hand, because the chart's dashboard has the same names. Expected: a short staging downtime, accepted.

**Commit type and scope:** the code ships as `feat(reposilite-staging)`. It makes staging run Ingot's own chart, a new capability of that environment. It is one type and one change, and it does not touch prod, so it is not split.

## Out of scope

- The production overlay `services/development/clusters/feather-core/reposilite` and the base `services/development/base/reposilite/`.
- The PostgreSQL move of staging and the namespace rename `reposilite-staging` to `ingot-staging` (later changes).
- Changes to the image automation (`ingot-staging`, `ingot-dashboard-staging`): the digest markers move to the new places, but the automation itself is kept as it is.
- Changes to the Ingot repository, its chart or its release. The pin is a commit of its `main` branch as it is.
- Automating the bump of the chart commit pin. It stays a reviewed change in this repository (see design).

## Impact

- Layers: `foundation-sources` (one GitRepository) and `services-development` (the staging HelmRelease and its dashboard objects). No new layer, no rename, no dependency change.
- Runtime: staging pods are replaced once and renamed to `ingot-*`. The server Service `reposilite` and the dashboard backend address `reposilite.reposilite-staging.svc` are replaced by `ingot`; the dashboard Service keeps its name. Staging is down for a short window during the switch, which is accepted.
- Production: no change. Its HelmRelease, base and overlay are byte-identical before and after the change.
- Rollback: revert the code PR. The cutover runs the same steps backwards (see design).
