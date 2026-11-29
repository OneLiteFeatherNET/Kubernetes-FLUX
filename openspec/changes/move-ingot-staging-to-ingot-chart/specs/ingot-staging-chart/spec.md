## ADDED Requirements

### Requirement: Staging runs the Ingot chart from a pinned Git commit

THE staging HelmRelease `reposilite` in namespace `reposilite-staging` SHALL render the chart `./charts/ingot` from the GitRepository `ingot-chart` in `flux-system`, and that GitRepository SHALL pin the Ingot repository `main` branch to one commit.

#### Scenario: The chart comes from Git at the pinned commit

- **GIVEN** the code PR is applied and Flux has reconciled the GitRepository
- **WHEN** the HelmRelease `reposilite` is inspected
- **THEN** `spec.chart.spec.sourceRef` names the GitRepository `ingot-chart`, `spec.chart.spec.chart` is `./charts/ingot`, and the revision of the chart artifact is the pinned commit

#### Scenario: No OCI or upstream chart is used by staging

- **GIVEN** the code PR is applied
- **WHEN** the staging overlay is rendered
- **THEN** no HelmRepository or OCIRepository is referenced by the staging HelmRelease, and the chart version field is absent

### Requirement: Staging workloads are named by Ingot

THE staging overlay SHALL render the server workload as Deployment, Service, ServiceAccount and PodDisruptionBudget `ingot`, and the dashboard workload as Deployment, Service and PodDisruptionBudget `ingot-dashboard`, and SHALL NOT render any workload named `reposilite` in namespace `reposilite-staging`.

#### Scenario: Pods carry the Ingot names

- **GIVEN** the cutover has completed
- **WHEN** the pods of namespace `reposilite-staging` are listed
- **THEN** the server pods are named `ingot-<hash>`, the dashboard pods `ingot-dashboard-<hash>`, and no pod is named `reposilite-*`

#### Scenario: The server selector follows the Ingot name

- **GIVEN** the code PR is applied
- **WHEN** the Deployment `ingot` is rendered
- **THEN** its selector is `app.kubernetes.io/name: ingot` and `app.kubernetes.io/instance: reposilite`

### Requirement: The dashboard is served by the chart and reaches the server

THE dashboard workload SHALL run in split mode, SHALL run two replicas, SHALL run as UID 65532 with a read-only root filesystem, and SHALL reach the server at `http://ingot:8080`.

#### Scenario: The dashboard answers through its unchanged Service

- **GIVEN** the cutover has completed
- **WHEN** the Service `ingot-dashboard` is requested on port 8080 at `/healthz`
- **THEN** it answers 200, and the path `/` through the Cloudflare tunnel ingress for `repo-staging.onelitefeather.dev` reaches the dashboard

#### Scenario: The dashboard has no hand-written backend address

- **GIVEN** the code PR is applied
- **WHEN** the dashboard Deployment is rendered
- **THEN** its environment has `INGOT_BACKEND` set by the chart and no variable that points at the Service `reposilite`

### Requirement: Image digests keep following the nightly tags

THE server digest SHALL be the value `image.digest` in the staging HelmRelease, and the dashboard digest SHALL be an `images` entry of the staging HelmRelease post renderer. Both SHALL carry the image automation markers of `ingot-staging` and `ingot-dashboard-staging`, and no other file of the staging overlay SHALL carry them.

#### Scenario: The automation finds its markers

- **GIVEN** a new nightly digest of either image
- **WHEN** the ImageUpdateAutomation runs on the staging overlay
- **THEN** it writes the new digest into the marker of `release.yaml` and commits it on `main`

#### Scenario: Production keeps its image

- **GIVEN** the code PR is applied
- **WHEN** the production overlay is rendered
- **THEN** its output is byte-identical to the output before the change

### Requirement: The old dashboard objects do not survive the cutover

THE staging overlay SHALL NOT list `dashboard.yaml`, and after the cutover no object named `ingot-dashboard` SHALL be owned by Flux kustomize and by Helm at the same time.

#### Scenario: Helm owns the dashboard objects

- **GIVEN** the cutover has completed
- **WHEN** the Deployment `ingot-dashboard` is inspected
- **THEN** it carries the Helm ownership annotations of release `reposilite` in namespace `reposilite-staging`, and no Flux kustomize label

### Requirement: Data, database and buckets stay as they are

THE code PR SHALL NOT change the MariaDB database `reposilite_staging`, the buckets, the RWX claim `reposilite-staging-repositories`, the NATS broker, or the encrypted content of any SOPS file. The database connection SHALL come from the key `DATABASE` of Secret `reposilite-secrets` through `database.existingSecret`.

#### Scenario: The server reads the same database

- **GIVEN** the cutover has completed
- **WHEN** the server pod environment is inspected
- **THEN** `INGOT_LOCAL_DATABASE` is set from the key `DATABASE` of Secret `reposilite-secrets`, and no second database variable is set

#### Scenario: The repositories volume is kept

- **GIVEN** the code PR is applied
- **WHEN** the RWX claim `reposilite-staging-repositories` is inspected
- **THEN** it is the same object as before, and the server pods mount it at `/app/data/repositories`

### Requirement: The cluster bus keeps its credentials and broker

THE server SHALL reach the NATS broker `ingot-nats` with the Secret `ingot-nats-creds`, mounted by the chart, and the file SHALL be named `nats.creds` with the mode 0440.

#### Scenario: The server authenticates to the broker

- **GIVEN** the cutover has completed
- **WHEN** the server pods connect to the cluster bus
- **THEN** `INGOT_CLUSTER_CREDENTIALS` names `/etc/ingot/cluster/nats.creds`, and the connection succeeds

### Requirement: Production is not changed

THE code PR SHALL NOT edit the base `services/development/base/reposilite/` or the production overlay `services/development/clusters/feather-core/reposilite`.

#### Scenario: The production HelmRelease keeps the upstream chart

- **GIVEN** the code PR is applied
- **WHEN** the HelmRelease `reposilite` in namespace `reposilite` is inspected
- **THEN** it still uses the HelmRepository `reposilite` and the chart `reposilite` at version `=1.4.6`

### Requirement: Rollback is one revert

THE code PR SHALL be revertible without a data change or a manual state repair beyond the deletion of the chart-owned dashboard objects.

#### Scenario: Reverting restores the upstream release

- **GIVEN** the code PR is reverted on `main`
- **WHEN** Flux reconciles the staging overlay
- **THEN** the HelmRelease uses the upstream chart again and the Deployment and Service `reposilite` exist
