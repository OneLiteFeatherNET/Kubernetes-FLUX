## Why

Production (`repo.onelitefeather.dev`, namespace `reposilite`) moves to the Ingot chart while it still runs the image `ingot:1.1.0`, so that the later upgrade to Ingot 2.0.0 is an image change only and can roll without downtime. Today production renders the upstream Reposilite chart 1.4.7. That chart has no readiness drain and no preStop budget, so every rollout cuts the requests a terminating pod still holds, and it cannot express the probes and shutdown settings Ingot 2.0.0 relies on.

A rehearsal on 2026-12-10 ran the exact production values against a copy of the production database (namespace `ingot-rehearsal`, three replicas, continuous download, deploy and dashboard traffic): the chart switch on 1.1.0 lost 2 of about 1100 requests, both when an old upstream pod without preStop was killed; the following image change from 1.1.0 to 2.0.0-SNAPSHOT lost none.

## What Changes

- A second Flux `GitRepository` `ingot-chart-prod` in `flux-system` for `https://github.com/OneLiteFeatherNET/ingot`, pinned to one commit of `main`. Production gets its own pin so that bumping the staging pin (`ingot-chart`) never moves production.
- The production overlay `services/development/clusters/feather-core/reposilite/` replaces the chart reference of the base HelmRelease with `./charts/ingot` from `ingot-chart-prod` (`reconcileStrategy: Revision`), as the staging overlay does.
- Production values gain the keys that keep the upstream names and make the rollout gapless: `nameOverride` and `fullnameOverride` `reposilite`, `mode: allInOne`, `probes.readinessPath: /api/status/health` (1.1.0 has no `/api/status/ready`), `rollingUpdate.maxUnavailable: 0`, `deployment.shutdown.preStopSeconds: 10`, and `podDisruptionBudget.enabled: false` because the PodDisruptionBudget stays in `pdb.yaml`.
- Image, env, volumes, OpenTelemetry init container, autoscaling, affinity, the post renderer (`priorityClassName: feather-standard`), the Ingress, the PodDisruptionBudget and the secrets stay as they are.

**Commit type and scope:** the code ships as `feat(reposilite)`. It makes production run Ingot's own chart. It is one type and one change.

## Out of scope

- The image upgrade to Ingot 2.0.0 and the settings that need it (readiness on `/api/status/ready`, `drainSeconds`, `INGOT_TRUSTED_PROXIES`): a later change after the 2.0.0 release.
- Split mode, a cluster bus and the PostgreSQL move of production.
- The base `services/development/base/reposilite/` and the staging overlay.

## Impact

- Layers: `foundation-sources` (one GitRepository) and `services-development` (the production HelmRelease). No new layer, no dependency change.
- Runtime: one rolling update of the production pods. Deployment, Service, ServiceAccount and HorizontalPodAutoscaler keep the name `reposilite` and the selector `app.kubernetes.io/name: reposilite, app.kubernetes.io/instance: reposilite`, so no object is replaced and the Cloudflare ingress backend does not change. Expected cost: up to one failed request per old pod while the old pods, which have no preStop, are terminated; Maven and Gradle retry such requests.
- Rollback: revert the code PR. The names and selector are the same in both charts, so Helm rolls back to the upstream chart with another rolling update.
