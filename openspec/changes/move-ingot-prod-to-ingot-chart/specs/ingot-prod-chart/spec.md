## ADDED Requirements

### Requirement: Production runs the Ingot chart from its own pinned Git commit

THE production HelmRelease `reposilite` in namespace `reposilite` SHALL render the chart `./charts/ingot` from the GitRepository `ingot-chart-prod` in `flux-system`, and that GitRepository SHALL pin the Ingot repository `main` branch to one commit that is independent of the staging pin.

#### Scenario: The chart comes from the production pin

- **GIVEN** the code PR is applied and Flux has reconciled the GitRepository
- **WHEN** the HelmRelease `reposilite` in namespace `reposilite` is inspected
- **THEN** `spec.chart.spec.sourceRef` names `ingot-chart-prod` and the chart artifact revision is the pinned commit

#### Scenario: A staging pin bump leaves production unchanged

- **GIVEN** the GitRepository `ingot-chart` is pinned to a newer commit
- **WHEN** Flux reconciles
- **THEN** the production HelmRelease keeps its chart revision and no production pod is replaced

### Requirement: Production keeps its object names and selector

WHEN the production HelmRelease switches from the upstream chart to the Ingot chart, THE Deployment, Service, ServiceAccount and HorizontalPodAutoscaler SHALL keep the name `reposilite` and the Deployment SHALL keep the selector `app.kubernetes.io/name: reposilite, app.kubernetes.io/instance: reposilite`.

#### Scenario: The switch is a rolling update

- **GIVEN** production runs the upstream chart
- **WHEN** the code PR is reconciled
- **THEN** the Deployment `reposilite` is updated in place, no Deployment or Service is deleted, and the Ingress `reposilite-cloudflare-tunnel` keeps its backend `reposilite:8080`

### Requirement: Production rollouts keep serving

WHILE a rollout of the production Deployment runs, THE Deployment SHALL keep every old pod until a new pod is ready, and every pod SHALL wait 10 seconds in preStop before it receives SIGTERM.

#### Scenario: A new pod must be ready first

- **GIVEN** three ready production pods
- **WHEN** the pod template changes
- **THEN** at no point fewer than three pods are ready, and the readiness probe of a new pod uses `/api/status/health`
