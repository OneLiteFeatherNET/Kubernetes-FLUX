## Context

The staging release is a `HelmRelease` `reposilite` in namespace `reposilite-staging`. The overlay `services/development/clusters/feather-core/reposilite-staging/` patches the base `services/development/base/reposilite/release.yml`, which the production overlay `services/development/clusters/feather-core/reposilite` also uses. The base chart is the upstream `reposilite` 1.4.6 from the `HelmRepository` `reposilite` (`foundation/sources/clusters/feather-core/sources/reposilite.yml`).

Facts verified in the Ingot repository, `main` branch, `charts/ingot`:

- Chart 1.1.1 (`Chart.yaml`). The tag `v1.1.1` has no `charts/ingot` directory, so the chart exists only on `main`. The image tag `v1.1.1` does not ship `/api/status/ready`, which `main` checks.
- `mode: split` renders the server (`ingot`, `INGOT_TARGET=server`) and the dashboard (`ingot-dashboard`, `INGOT_BACKEND=http://ingot:8080`, probes on `/healthz`, UID 65532, read-only root filesystem).
- `fullnameOverride` disables the upstream adoption of names (`templates/_helpers.tpl`). With it set to `ingot`, the server selector is `app.kubernetes.io/name: ingot` and the instance is the Helm release name.
- The chart has typed values for the database (`database.existingSecret`, sets `INGOT_LOCAL_DATABASE`), the cluster bus (`clusterBus.url`, `clusterBus.credentialsSecret`, mounted at `/etc/ingot/cluster/nats.creds`), the OpenTelemetry agent (`opentelemetry.*`) and the image digest (`image.digest`). The dashboard image has no digest key.
- The chart refuses env entries that it owns (`INGOT_CLUSTER_URL`, `INGOT_CLUSTER_CREDENTIALS`, `JDK_JAVA_OPTIONS` when the agent is on). Render fails with a message naming the conflict.
- The repository's migration guide (`docs/gitbook/set-up/migrate/migrate-from-upstream-chart.md`) keeps the upstream names, so its steps do not apply once `fullnameOverride` renames the objects. This change therefore writes its own cutover (Decision 6).

Facts verified in this repository:

- The overlay `kustomization.yaml` lists `dashboard.yaml`, which defines Deployment, Service and PodDisruptionBudget named `ingot-dashboard`, and `ingot-nats.yaml`, `ingress.yaml` (Cloudflare tunnel to Service `ingot-dashboard:8080`), `repositories-pvc.yaml` (RWX claim `reposilite-staging-repositories`, mounted at `/app/data/repositories`).
- Layer `services-development` has `prune: true`, `wait: true`, and the HelmRelease patches for `retries-only` (base label), so a failed upgrade retries and does not roll back.
- `ImageUpdateAutomation/ingot-staging` writes to `./services/development/clusters/feather-core/reposilite-staging` with the `Setters` strategy. It finds markers `{"$imagepolicy": "flux-system:ingot-staging:digest"}` in the staging release and `flux-system:ingot-dashboard-staging:digest` in `dashboard.yaml` today.
- No other manifest in the repository points at the staging Service `reposilite` or at the staging pod labels, except the dashboard `INGOT_BACKEND` value, which goes away with `dashboard.yaml`.

## Decision drivers

- Staging names become `ingot-*`, and production stays exactly as it is.
- The chart version that runs is reviewable in this repository, and the image digest keeps following the nightly tag automatically, as today.
- No object is left that Helm and Flux both claim.
- Every current staging setting either has a chart value or a named post renderer patch. Nothing is dropped silently.
- A failed cutover is reversible by one revert.

## Decision 1: chart source and pin

Options:

1. OCI chart `oci://ghcr.io/onelitefeathernet/charts/ingot`. Rejected: not published, and the release that would publish it is on hold.
2. Git tag `v1.1.1`. Rejected: no chart at that tag, and its image lacks the readiness endpoint.
3. Git `branch: main` without a pin. Possible, but every Ingot commit (the repository has hundreds of commits after 1.1.1, most of them in the server code) would upgrade the staging release without a change in this repository. It also puts chart and image out of step with the values reviewed here.
4. Git `branch: main` with `commit: <sha>`. Chosen. The commit is a reviewed change in this repository, so the chart and the values that were tested together stay together. The image is still moved by the image automation, which runs on the nightly tag built from the same `main` branch.

Decision: GitRepository `ingot-chart` in `flux-system`, `url: https://github.com/OneLiteFeatherNET/ingot`, `ref: {branch: main, commit: <sha>}`, `interval: 10m`. The SHA is the `main` commit at code time, chosen as the newest commit that touches `charts/ingot` and passes the chart tests. The HelmRelease uses `chart.spec: {chart: ./charts/ingot, sourceRef: {kind: GitRepository, name: ingot-chart, namespace: flux-system}, reconcileStrategy: Revision}`. There is no `version`, because a Git chart has none.

Consequences: moving the pin is a one-line pull request in this repository. Renovate is not assumed to bump a commit pin of a GitRepository; a manual bump is the expected path, and the maintainers decide the cadence. A branch follow is the alternative if they prefer automatic chart updates; it is a one-line change later.

Placement: the source lives in `foundation/sources/clusters/feather-core/sources/ingot-chart.yaml`, listed in its `kustomization.yaml`, next to the `HelmRepository` `reposilite` and the `ingot-image-automation.yaml`. The name `ingot-chart` avoids a clash with the `ImageRepository` `ingot`. `services-development` reaches `foundation-sources` through its dependency chain.

## Decision 2: names

Options:

1. Keep the upstream names (no `fullnameOverride`). Rejected: the chart would keep `reposilite-*` (the adoption logic), which is the state we leave.
2. `fullnameOverride: ingot`. Chosen. Server objects `ingot` (Deployment, Service, ServiceAccount, PDB), dashboard objects `ingot-dashboard`. Pods `ingot-<hash>` and `ingot-dashboard-<hash>`.
3. `nameOverride` and `fullnameOverride` both `ingot`. Not needed, since `ingot` is the chart name.

Keep the Helm release name `reposilite` (the base `releaseName`). Renaming the HelmRelease or the release to `ingot` would make Flux uninstall the old release and install a new one, which removes the release history and widens the window. The release name appears only in labels (`app.kubernetes.io/instance: reposilite`), not in pod or Service names.

Consequence: the server selector changes from `{name: reposilite, instance: reposilite}` to `{name: ingot, instance: reposilite}`. A Deployment selector is immutable, but the Deployment is a new object with a new name, so this is no conflict. The pod anti-affinity in the values uses the new label.

## Decision 3: dashboard

Options:

1. Keep `dashboard.yaml` and render the chart in `allInOne` mode with `INGOT_LOCAL_DEFAULTFRONTEND=false`. This avoids the name clash, and the frontend stays a separate object. Rejected: the chart's split mode is the documented topology, it sets `INGOT_TARGET=server`, and the dashboard would stay outside the chart, so the next chart change would not reach it.
2. Use the chart's split-mode dashboard and delete `dashboard.yaml`. Chosen. Every setting of the current dashboard maps to a value (see table): UID 65532, read-only root filesystem, probes on `/healthz`, two replicas, the same resources and the anti-affinity. The one exception is the image digest: the dashboard image has no digest key, so its marker moves into a post renderer `images` entry, as the server marker is today.

The name clash: the chart renders `ingot-dashboard` (Deployment, Service, PDB), and `dashboard.yaml` owns the same three names through Flux. Helm does not adopt objects without its ownership annotations, so the first upgrade fails while the old objects exist. Handling:

- The code PR deletes `dashboard.yaml` from the overlay. Flux prunes the three objects in the `services-development` reconcile.
- The release has the `retries-only` label, so the failed upgrade retries without rolling back. The retry interval is the HelmRelease interval (10 minutes), which is too long for a dashboard that is already down. So the runbook asks the maintainer to delete the three objects by hand right after the merge if they are still present, and then to reconcile the HelmRelease once.
- Before the merge, the maintainer confirms with a read-only `kubectl get` which of the three objects exist.

## Decision 4: value mapping

Staging value to Ingot chart value. Anything not listed is carried over under the same key.

| Staging (upstream chart) | Ingot chart | Note |
|---|---|---|
| `image.name`, `image.tag: nightly` | `image.name`, `image.digest` set by the image automation | The marker moves from the post renderer to the value. `tag` is not used when `digest` is set. |
| `deployment.replicas: 2` | `deployment.replicas: 2` | |
| `deployment.podSecurityContext` (enabled, 1000/1000/1000, RuntimeDefault) | same keys | |
| `deployment.containerSecurityContext` (enabled, 1000/1000, drop ALL, read-only rootfs) | same keys | |
| `deployment.podLabels` (`logs.onelitefeather.net/env`, `/format`) | same keys | |
| `deployment.initContainers` (`otel-agent`) and `additionalVolumes`/`Mounts` `otel-agent` | `opentelemetry.enabled: true`, `opentelemetry.agentImage` (same tag 2.30.0), `opentelemetry.resources` (same) | The chart renders the init container and the mount. Remove both from the staging values. |
| `deployment.additionalVolumes` `tmp`, `logging` (emptyDir) and their mounts at `/tmp`, `/var/log/reposilite/` | same keys | The chart mounts its own `/tmp` only with a security profile, an extra CA or scalable mode, none of which is set here, so no duplicate mount. |
| `deployment.additionalVolumes` `repositories` (PVC `reposilite-staging-repositories`) and mount `/app/data/repositories` | same keys | The claim is not touched. The chart's data volume `data` at `/app/data` stays an emptyDir (`persistence.enabled: false`). |
| `deployment.additionalVolumes` `ingot-nats-creds` and its mount | `clusterBus.credentialsSecret: ingot-nats-creds`, `clusterBus.url: nats://ingot-nats.reposilite-staging.svc.cluster.local:4222` | The chart mounts the Secret at `/etc/ingot/cluster` and sets `INGOT_CLUSTER_CREDENTIALS=/etc/ingot/cluster/nats.creds`. The Secret key becomes `nats.creds`. Remove `INGOT_CLUSTER_URL` and `INGOT_CLUSTER_CREDENTIALS` from `env`, because the chart owns them. |
| `env` `REPOSILITE_LOCAL_DATABASE` from `reposilite-secrets/DATABASE` | `database.existingSecret: reposilite-secrets`, `database.secretKey: DATABASE` | Sets `INGOT_LOCAL_DATABASE` from the same key. The MariaDB connection string does not change. The old variable is dropped, since the typed value replaces it. |
| `env` `JDK_JAVA_OPTIONS=-javaagent:/otel/javaagent.jar` | `opentelemetry.enabled` | The chart owns `JDK_JAVA_OPTIONS` when the agent is on. Remove it from `env`. |
| `env` `OTEL_SERVICE_NAME=reposilite-staging`, `OTEL_TRACES_EXPORTER`, `OTEL_METRICS_EXPORTER`, `OTEL_LOGS_EXPORTER`, `OTEL_EXPORTER_OTLP_ENDPOINT`, `OTEL_EXPORTER_OTLP_PROTOCOL` | `opentelemetry.serviceName: reposilite-staging`, `.tracesExporter: otlp`, `.metricsExporter: otlp`, `.logsExporter: none`, `.endpoint: http://alloy-receiver.grafana.svc.cluster.local:4317`, `.protocol: grpc` | The service name stays `reposilite-staging`, so the telemetry series and dashboards do not change. The chart rejects these variables in `env`. |
| `env` `JAVA_OPTS=-Xmx256M -Dreposilite.s3.pathStyleAccessEnabled=true` | same (in `env`) | |
| `env` `INGOT_LOCAL_DEFAULTFRONTEND=false` | same (in `env`) | Not owned by the chart. |
| `env` `INGOT_TRUSTED_PROXIES` | same (in `env`) | Not owned by the chart. |
| probes: port 8080, path `/` | `probes.port: ""`, `probes.path` and `serverPath` `/api/status/health`, readiness `/api/status/ready` from `probes.split.readiness` | Path change, see Decision 5. |
| `resources` (server) | same | |
| `rollingUpdate` (1/1) | same | |
| `affinity` (node region `fr-rosenau`, pod anti-affinity by `app.kubernetes.io/name`) | same, anti-affinity label `ingot` | The label follows the new selector. |
| `persistence.enabled: false` | same | |
| `autoscaling.enabled: false` | same | Inert, kept as it is. |
| `ingress.enabled: false` | same | The Cloudflare ingress stays in the overlay. |
| `priorityClassName: feather-low` (post renderer) | post renderer, see below | Not a chart value. |
| dashboard: `ingot-dashboard` Deployment, 2 replicas, UID 65532, probes `/healthz`, resources, anti-affinity, `INGOT_BACKEND` | `dashboard.replicas: 2`, `dashboard.podSecurityContext`/`containerSecurityContext` (chart defaults), `dashboard.probes`, `dashboard.resources` (chart defaults equal current), `dashboard.affinity` with labels `app.kubernetes.io/name: ingot`, `app.kubernetes.io/instance: reposilite-dashboard`, `dashboard.rollingUpdate.maxUnavailable: 1`, `dashboard.podLabels`/`labels` for `app.kubernetes.io/part-of: ingot` and the log label | `INGOT_BACKEND=http://ingot:8080` is set by the chart. Remove the hand-written variable. |
| PDB `ingot-dashboard` (minAvailable 1) | `podDisruptionBudget.enabled: true` | Renders a PDB for the dashboard and, in split mode, also for the server (`ingot`, maxUnavailable 1). The server PDB is a new object (see open questions). |
| `shutdown`, `sharedConfiguration`, `extraCaCerts`, `jvm`, `httpRoute`, `serviceMonitor`, `prometheusRule`, `networkPolicy` | defaults | Not part of staging today. |

Settings the chart cannot express, kept in the post renderer of the staging HelmRelease (strategic merge patches, kustomize):

- `priorityClassName: feather-low` on the Deployment `ingot`.
- `enableServiceLinks: false` on the Deployments `ingot` and `ingot-dashboard` (both set it today).
- `defaultMode: 288` (0440) on the volume `ingot-cluster-credentials` of the Deployment `ingot`, so the NATS seed stays readable by the service user only, as now.
- The digest of the dashboard image: `images` entry for `ghcr.io/onelitefeathernet/ingot-dashboard` with the marker `{"$imagepolicy": "flux-system:ingot-dashboard-staging:digest"}`.

The base HelmRelease changes only in the staging overlay, through a JSON 6902 patch that replaces `/spec/chart`, because the base `version` field and the `HelmRepository` source must go. The base file and the production overlay do not change.

## Decision 5: readiness and probes

The Ingot readiness endpoint is `/api/status/ready` on `main`, and the nightly image is built from `main`. The chart uses the split readiness block with a 3 second timeout and 2 failures, so one slow database check does not take a replica out of rotation. Staging takes these chart defaults. The current readiness of the upstream chart (1 failure, 1 second timeout) is not kept.

The nightly digest pinned today must serve `/api/status/ready`. The task list checks this before merge. If it does not, the readiness path is set to `/api/status/health` for the cutover (`probes.readinessPath`), as the chart documents.

## Decision 6: cutover

Sequence, one merge:

1. Merge the code PR. Flux applies the new overlay: the GitRepository, the HelmRelease with the Ingot chart, the removal of `dashboard.yaml` objects (pruned), the new Secret key.
2. Helm upgrades release `reposilite`. It creates `ingot` (Deployment, Service, ServiceAccount, PDB) and `ingot-dashboard` (Deployment, Service, PDB). It removes the upstream objects it owned: Deployment, Service and ServiceAccount `reposilite`.
3. If the `ingot-dashboard` objects of `dashboard.yaml` are still present when Helm runs, Helm fails with an ownership error. The maintainer deletes the three old objects and reconciles the HelmRelease once.
4. Expected downtime: from the removal of the upstream Service and the pods until the new `ingot` pods are ready, plus the time the dashboard is down. Staging only; accepted.

No data moves. The MariaDB database, the buckets, the RWX repositories claim, the NATS broker and its credentials stay as they are. The dashboard reaches the server at `http://ingot:8080`, which the chart sets. The Cloudflare tunnel ingress keeps `ingot-dashboard:8080`, so it needs no change.

## Decision 7: rollback

Revert the code PR. Flux then applies the upstream HelmRelease again, and Helm removes the `ingot` objects and recreates `reposilite`. The same ownership step applies in reverse: the chart-owned `ingot-dashboard` objects must be deleted by hand before Flux re-applies `dashboard.yaml`, or the reapplied objects fail against Helm. The `ingot-chart` GitRepository can stay. A `helm rollback reposilite <revision>` is the fallback when Flux is suspended.

## Verification before the merge

- `kubectl kustomize services/development/clusters/feather-core/reposilite-staging` builds, and `./.github/scripts/validate.sh` passes.
- `kubectl kustomize services/development/clusters/feather-core/reposilite` is byte-identical before and after the change (production).
- `helm template` of the chart at the pinned commit, with the rendered staging values, names the objects `ingot` and `ingot-dashboard`, has no `reposilite` names left, has the selector `app.kubernetes.io/name: ingot`, and has no duplicate mount or env name. It fails only where the chart is designed to fail.
- The image automation markers are exactly three in the overlay: one `ingot-staging` digest and one `ingot-dashboard-staging` digest (both in `release.yaml`), and none in `dashboard.yaml` (deleted).

## Consequences

- Staging runs Ingot's chart, pinned to a reviewed commit. Chart upgrades need a pin PR; image upgrades stay automatic.
- The dashboard, the server and their PDBs are rendered by one chart. The post renderer keeps four small patches, all listed above.
- The NATS credential Secret key changes name. The encrypted file is unchanged, so no SOPS rekey is needed.
- The flux-local CI job may not render a HelmRelease whose chart comes from a GitRepository outside the cluster. If it cannot, the HelmRelease is added to `.github/flux-local-exclude.txt`, and the code PR records why.
