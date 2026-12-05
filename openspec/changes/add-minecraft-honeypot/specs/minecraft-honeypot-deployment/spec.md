## ADDED Requirements

### Requirement: The honeypot runs only on the Helsinki edge nodes

THE cluster SHALL schedule the honeypot pod only on edge nodes in zone `hel01`, and the pod SHALL tolerate the edge taint `node-role.feather/edge`. THE cluster SHALL NOT schedule the honeypot on any node outside zone `hel01`.

#### Scenario: Pod placement

- **GIVEN** the change is reconciled
- **WHEN** the honeypot pod is listed with its node
- **THEN** the node is one of `hel01-wrk-ed-01` to `hel01-wrk-ed-03`

#### Scenario: Only Helsinki nodes are eligible

- **GIVEN** the change is reconciled
- **WHEN** the scheduling constraints of the honeypot are read
- **THEN** no node outside zone `hel01` satisfies them

### Requirement: The honeypot has its own public address announced from Helsinki

THE cluster SHALL expose the honeypot through a LoadBalancer Service with an address from the Helsinki address pool, on TCP port 25565 only. THE address SHALL be announced to fw01 through the existing Helsinki announcement, and SHALL NOT be announced from the fr01 site.

#### Scenario: Only the honeypot port is exposed

- **GIVEN** the code pull request is merged
- **WHEN** the Service of the honeypot is listed
- **THEN** it exposes exactly one port, 25565/TCP, and has an external address from the Helsinki pool

#### Scenario: Address announced only from a ready node

- **GIVEN** the honeypot pod runs on `hel01-wrk-ed-01` and not on the other edge nodes
- **WHEN** the routes for the honeypot address are read on fw01
- **THEN** the only next hop is `hel01-wrk-ed-01`

#### Scenario: Address withdrawn without a pod

- **GIVEN** no honeypot pod is ready on any edge node
- **WHEN** the routes for the honeypot address are read on fw01
- **THEN** no route for the honeypot address is present

### Requirement: The client's real source address is preserved

THE honeypot Service SHALL preserve the source address of incoming connections, so that the honeypot sees the address of each scanner and not an address of the cluster.

#### Scenario: Source address seen by the honeypot

- **GIVEN** a client on a public address connects to the honeypot address
- **WHEN** the honeypot records the connection
- **THEN** the recorded address is the client's public address

### Requirement: The honeypot namespace is isolated and restricted

THE honeypot SHALL run in its own namespace and SHALL meet the restricted pod security profile: non-root user, no privilege escalation, read-only root filesystem, default seccomp profile, and no host networking or host paths.

#### Scenario: Pod violating the restricted profile is refused

- **GIVEN** a pod in the honeypot namespace requests host networking
- **WHEN** the pod is created
- **THEN** the cluster refuses the pod

#### Scenario: Compliant pod runs

- **GIVEN** the honeypot pod follows the restricted profile
- **WHEN** the pod is created
- **THEN** it starts and is reported as ready

### Requirement: Network policy admits only the game port in and telemetry out

THE honeypot namespace SHALL admit inbound connections only on TCP 25565 from any source. THE honeypot pod SHALL send traffic only to the telemetry collector and to DNS. All other inbound and outbound traffic SHALL be denied.

#### Scenario: Scanner connects

- **GIVEN** the network policy is applied
- **WHEN** a client on the internet connects to TCP 25565 of the honeypot
- **THEN** the connection reaches the honeypot

#### Scenario: Honeypot tries to reach an external host

- **GIVEN** the network policy is applied
- **WHEN** the honeypot tries to open a connection to an address other than the telemetry collector or DNS
- **THEN** the connection is denied

#### Scenario: Honeypot cannot reach the cluster API

- **GIVEN** the network policy is applied
- **WHEN** the honeypot tries to reach the Kubernetes API
- **THEN** the connection is denied

### Requirement: The honeypot has bounded resources and yields to the platform

THE honeypot container SHALL set CPU and memory requests and limits, and its priority class SHALL be lower than the priority class of the platform workloads, so that under pressure the honeypot is evicted before Envoy or the system DaemonSets.

#### Scenario: Memory pressure on an edge node

- **GIVEN** an edge node runs Envoy and the honeypot
- **WHEN** the node comes under memory pressure
- **THEN** the kubelet evicts the honeypot pod before the Envoy pod

#### Scenario: Limits present

- **GIVEN** the honeypot pod is created
- **WHEN** its containers are listed
- **THEN** every container has a CPU request, a CPU limit, a memory request and a memory limit

### Requirement: Edge-node admission lists the honeypot

THE edge-node workload list SHALL include the honeypot namespace as the only workload added by this change.

#### Scenario: Pod on an edge node

- **GIVEN** the change is reconciled
- **WHEN** the pods on an edge node are listed
- **THEN** each pod belongs to a workload on the edge-node list, including the honeypot

### Requirement: Images are pinned and changed only through Git

THE honeypot and statistics images SHALL be referenced by a fixed version and digest, and SHALL change only through a commit to this repository.

#### Scenario: Image reference

- **GIVEN** the honeypot deployment is merged
- **WHEN** its image reference is read
- **THEN** the reference contains a digest

### Requirement: The operator finds the fw01 steps documented

THE operator SHALL find, in the Outline collection Infrastruktur, the three fw01 steps that expose the honeypot: the port forward from the spare public address on TCP 25565 to the honeypot address, the per-source rate limit on that forward, and the Helsinki import filter that accepts the honeypot address. THE code pull request SHALL NOT be merged before that document exists.

#### Scenario: Runbook exists before merge

- **GIVEN** the code pull request is ready to merge
- **WHEN** the operator looks up the fw01 runbook in Outline
- **THEN** the three steps are present with the honeypot address filled in
