## Context

Production runs `ghcr.io/onelitefeathernet/ingot:1.1.0` from the upstream chart `reposilite` 1.4.7 with three to five replicas, MariaDB through MaxScale, S3 buckets on Ceph RGW, a shared configuration file from Git, and the Cloudflare tunnel Ingress `reposilite-cloudflare-tunnel` on Service `reposilite:8080`. Staging already runs the Ingot chart from the pinned GitRepository `ingot-chart` (change `move-ingot-staging-to-ingot-chart`).

## Decision drivers

- No downtime: the Service `reposilite`, its endpoints and the Ingress backend must stay throughout.
- The Deployment selector is immutable: a changed selector would force a replace.
- Separate risks: chart switch first on the known image, version change later.
- Staging pin bumps must not move production.

## Options

1. **In-place chart switch on the same HelmRelease with the name overrides (chosen).** Same names and selector, an ordinary rolling update. Rehearsed: 2 failed of about 1100 requests, at the kill of old pods without preStop.
2. **Second HelmRelease beside the old one, then flip the Ingress backend.** Two server sets on one database during the switch, a new Service, an Ingress change and a later cleanup. More moving parts for the same result.
3. **Chart switch and image upgrade in one step.** Mixes two risks, and a failure would not tell which change caused it.
4. **Do nothing.** The upgrade to 2.0.0 would run on the upstream chart, without preStop and with a readiness probe on `/`, so every pod kill drops requests.

## Decision

Option 1 with its own GitRepository `ingot-chart-prod`. Values that make the switch safe:

| Value | Why |
|---|---|
| `nameOverride`, `fullnameOverride`: `reposilite` | Keeps names and the immutable selector, independent of the chart's lookup-based adoption, which is not available in Flux dry runs. |
| `mode: allInOne` | Split mode would rename the server to `reposilite-server` and need a dashboard and a bus. |
| `probes.readinessPath: /api/status/health` | `/api/status/ready` returns 404 on 1.1.0. |
| `rollingUpdate.maxUnavailable: 0` | A new pod must be ready before an old one goes. |
| `deployment.shutdown.preStopSeconds: 10` | The pod stays in the endpoints while kube-proxy and the tunnel remove it. |
| `podDisruptionBudget.enabled: false` | The PodDisruptionBudget `reposilite` is owned by Flux in `pdb.yaml`; Helm must not take it over. |

## Consequences

- The first rollout still kills the old upstream pods without preStop: up to one failed request per pod.
- Every later rollout, including the upgrade to 2.0.0, gets preStop and the readiness gate.
- Chart updates in production happen by bumping `ingot-chart-prod` in a reviewed change, until the chart is published as OCI.
