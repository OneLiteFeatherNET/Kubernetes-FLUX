## Context

Two services from the OneLiteFeather honeypot project need to run in `feather-core`:

- **Lanius** (repository `Lanius`, change `add-honeypot-server`): a low-interaction Minecraft Java honeypot. It must receive TCP 25565 from the internet with the real client address, and it exports telemetry to the in-cluster Alloy receiver.
- **Strix** (repository `Strix`, change `add-stats-api`): a small Go API that reads Mimir and Loki, copies the honeypot's events from Loki into PostgreSQL (Loki keeps seven days, the per-bot views need 365), and serves totals and per-bot views for the website. It needs a public HTTPS hostname.

The public address is a spare Hetzner IPv4 address. Its TCP 25565 is forwarded by fw01 (OPNsense in Helsinki, managed by hand, outside this repository) to a LoadBalancer VIP of the Cilium pool `lb-fr01`. The VIP is announced only from the Helsinki edge nodes, as in the change `add-helsinki-anycast-ingress`, so the honeypot runs on the Helsinki edge nodes.

Facts checked on 2026-12-05 (live cluster read-only, and the repository):

- **Edge nodes:** `hel01-wrk-ed-01..03` are Ready, labelled `topology.kubernetes.io/zone: hel01`, tainted `node-role.feather/edge=true:NoSchedule`. The live CiliumBGPClusterConfig `hel01` and the advertisement `hel01-ingress` exist; the Envoy Service carries `bgp.onelite.feather/site: hel01`.
- **Pool and VIPs:** live IPv4 allocations in `lb-fr01` are `10.200.90.1`, `.3`, `.4`, `.5`, `.7`, `.8` and `.10` (step-ca, which the repository grep did not show). The repository also pins `.6` (Harbor annotation, not a live LoadBalancer) and `.11` (grus-dev proxy, not yet live). `10.200.90.9` appears nowhere, live or in the repository.
- **Priority classes:** `feather-high` (100000) exists; `cloudnet-workload` (0) and `feather-standard` (1000) are lower.
- **Metrics and logs:** `alloy-receiver` runs in namespace `grafana`, selector `app.kubernetes.io/instance=alloy-receiver`, ports 4317 and 4318 with the same target ports. Mimir retention is 365 days and the gateway is `mimir-gateway` (port 80, container port 8080). Loki retention is 168 hours; the gateway is `loki-gateway` (port 80, container port 8080); `auth_enabled: false`; `ingestion_rate_mb: 8` with a burst of 16 MB for the whole tenant.
- **Public tunnel:** the Cloudflare Tunnel Ingress controller runs in `cloudflare-tunnel-ingress-controller`. Its connector pods carry `app=controlled-cloudflared-connector` and `strrl.dev/cloudflare-tunnel-ingress-controller=controlled-cloudflared-connector`, and they run on fr01.
- **Loki labels:** Alloy's `otelcol.exporter.loki` does not turn attributes into labels without hint attributes (`loki.resource.labels`, `loki.attribute.labels`; Context7, Grafana Alloy documentation). Loki derives `service_name` from the existing labels (`discover_service_name` in the Loki release).
- **Firewall state (fw01):** the Helsinki change added `HEL01-IN` (import of the VIP prefixes, local preference 200), `HEL01-OUT` and `TO-SITES-OUT`. Task 5.2 of that change (community plus pool range) is not confirmed on fw01 from the repository; the operator confirms it.
- **Database (repository, not checked live):** the shared CloudNativePG cluster `feather-core-cluster-pg` in `cnpg-system` (3 instances, `max_connections: 200`, 75 Gi on `ceph-rbd-fr01`). Session pooler `feather-core-cluster-pg-pooler-rw` (pooler label `cnpg.io/poolerName`), transaction pooler `-pooler-rw-tx`. Roles are listed in `cluster.yaml` with a basic-auth Secret `role-<name>`, databases are `Database` objects under `database/` (precedent: `ingot_staging`). A daily `ScheduledBackup` and the WAL archive go to the object store `s3-store`, which sets no `retentionPolicy`. No NetworkPolicy selects `cnpg-system` pods. The only other CloudNativePG cluster is the load-test cluster `ingot-loadtest-pg`, which disables backups.

## Goals / Non-Goals

**Goals**

- Lanius runs in its own namespace on two Helsinki edge nodes, reachable on the spare public address at TCP 25565 with the real client address.
- Lanius telemetry reaches Mimir and Loki with the names the contract defines, verified on the live cluster before the public exposure.
- Strix is reachable only as `GET /v1/stats`, `GET /v1/bots`, `GET /v1/bots/{ip}` and `GET /v1/activity` on a public HTTPS hostname, and internally for everything else.
- Strix keeps the bot events for 365 days in its own database `strix` on the shared cluster, reached through the session pooler only (decision 11).
- Each pod runs under the restricted Pod Security profile, with no service account token and an egress policy that allows only the required endpoints.
- The firewall steps (port forward, source limits, BGP filter) are written as manual tasks with verification commands.

**Non-Goals**

- Running Lanius on fr01 or with more than the Helsinki edge nodes as hosts.
- Changing CloudNet placement, the Envoy gateway, the Helsinki BGP design or the database VIPs.
- Putting fw01, Hetzner or the pf rules under GitOps.
- A DNS record for the honeypot address. Scanners find the address without a name.
- Alerting and dashboards (follow-up).

## Decision drivers

- The real client address reaches the pod; the path stays short and symmetric through fw01.
- Nothing that receives attacker input can reach anything except telemetry and DNS.
- Measurement must not break Helsinki's other workloads: the honeypot is preemptible relative to platform components and is not allowed to starve CloudNet's guard rails.
- Exposure is the last step, after the internal path has been verified.

## Decisions

### 1. VIP `10.200.90.9`

**Context and problem:** the Service needs one fixed address from `lb-fr01` that the fw01 port forward and the BGP filter can name.

**Considered options:**

- **`10.200.90.2`.** Free, but the lowest free address is the one Cilium hands to the next unpinned LoadBalancer. Reserving it would make a later accidental collision more likely.
- **`10.200.90.6`.** Reserved by the repository for Harbor's LoadBalancer annotation. Taken on paper.
- **`10.200.90.9`.** Free in the live allocation list and nowhere in the repository. Chosen.
- **`10.200.90.12` to `.15`.** Free, but at the top of the pool; the pool's upper block is the one most likely to be split off later.

**Decision:** `10.200.90.9`, pinned with `lbipam.cilium.io/ips: "10.200.90.9"`.

**Consequences:** the address is recorded in the BGP filter and the port forward. Because the repository grep missed `.10` and the live list is the authority, task 1.1 repeats both checks immediately before the code pull request is opened.

### 2. Placement: Helsinki edge nodes, `externalTrafficPolicy: Local`

**Context and problem:** the honeypot must see the real client address and must not depend on the inter-site link.

**Considered options (summary; the decision is also recorded in Lanius `design.md`, decision 1):**

- **A. Pods on hel01 nodes, Service `externalTrafficPolicy: Local`.** Source address kept; Cilium announces the VIP only from nodes with a ready pod. Chosen.
- **B. Pods on fr01, `externalTrafficPolicy: Cluster`.** The source address is replaced; traffic crosses the link twice; the Helsinki routing design is not used.
- **C. PROXY protocol through an extra relay.** A component outside GitOps, or a second hop, for no gain.

**Decision:** A. Two replicas, one per two of the three edge nodes, through a `topologySpreadConstraints` rule on the hostname. A toleration for `node-role.feather/edge` and a node selector on `topology.kubernetes.io/zone: hel01`.

**Consequences:** if no hel01 node has a ready Lanius pod, the VIP is withdrawn and fw01 has no route for it; the honeypot is offline. This is intended. There is no fallback to fr01.

### 3. BGP labels: `bgp.onelite.feather/site: hel01` and `bgp.onelite.feather/no-advertise: "true"`

**Context and problem:** the VIP must be announced to fw01 with the site community, and must never reach the fr01 peers (`mkgfire-v4`), which select every LoadBalancer IP without the `no-advertise` label.

**Decision:** the Service carries both labels. `bgp.onelite.feather/site: hel01` selects the advertisement `hel01-ingress`, which tags the route with `64606:901`. `bgp.onelite.feather/no-advertise: "true"` removes the VIP from `lb-ips`, so fr01 never advertises it even if a pod ever ran there. The label `onelite.feather/bgp: "announce"`, which the Envoy Service also carries, is set for parity; no selector in the repository uses it.

**Consequences:** the fw01 filter must accept `10.200.90.9/32` with community `64606:901`. The filter is either the prefix list of the Helsinki change or, after its task 5.2, the community plus the pool range. Manual task 5.2 of this change verifies it.

### 4. Public exposure of the honeypot: pf port forward with source limits (manual)

**Context and problem:** scanners arrive from the internet at a public address. A single source can open many connections, which costs CPU on the edge node and pod memory; the firewall is the cheapest place to cut that.

**Considered options:**

- **A. pf `rdr` on the WAN with `max-src-conn`, `max-src-conn-rate` and an overload table that flushes states (chosen).** Native to fw01, no new component, configured by hand like the rest of fw01.
- **B. No limits.** Simplest, but one scanner can hold the pod's connection budget.
- **C. Limits only in Minestom.** Connections are still accepted and cost CPU before any check.

**Decision:** A, with starting values that are generous enough not to distort the measurement for ordinary scanners and are reviewed after one week of data.

**Consequences:** a source above the limits is cut off, so the statistics undercount the most aggressive sources. The limits and their values are stated in the statistics notes on the website (Launchpad change).

### 5. Strix public route: Cloudflare Tunnel Ingress

**Decision:** an Ingress with `ingressClassName: cloudflare-tunnel`, host `api-lanius.onelitefeather.net`, and four paths to the Strix Service on port 8080: `/v1/stats` (`Exact`), `/v1/bots` (`Exact`), `/v1/bots/` (`Prefix`, for `/v1/bots/{ip}`) and `/v1/activity` (`Exact`). No other path is routed. The tunnel controller creates the DNS record and the tunnel route, as for `menura`.

**Consequences:** the connector pods (fr01) reach Strix through the pod network, so the NetworkPolicy admits them by namespace and pod label. Whether the controller treats `Exact` as an anchored match is verified with a request to `/v1/stats/x`, which must return 404 (task 10.1). The `Prefix` is verified with `/v1/bots/notanip`, which must reach Strix and return its 400 (task 10.1).

### 6. Loki log labels: verify first, hint only if needed

**Context and problem:** Strix's LogQL selects Lanius logs by a stream label. The contract assumes `job="lanius"`, but Alloy adds no label from attributes by default, and the line shape is not confirmed by the documentation that was available.

**Considered options:**

- **A. No change; query by line content.** A selector with no useful label reads every OTLP stream and is expensive.
- **B. An OpenTelemetry transform in `alloy-receiver` that sets `loki.resource.labels = service.name` and `loki.attribute.labels = lanius.event` for records whose `service.name` is `lanius` only.** Stream label `service_name="lanius"` and `lanius_event`, both low-cardinality.
- **C. A separate Alloy instance for Lanius.** More pods and a second pipeline for one service.

**Decision:** decided by the synthetic check (task 1.3). If the synthetic record gets no usable label, B is proposed as a separate change `add-lanius-log-labels` (its own proposal, scope `observability`), merged before pull request 2. The transform is scoped by `service.name`, so other streams keep their labels.

**Consequences:** if B is needed, the Loki selector is `service_name`, not `job`. Strix's design records this as an open question; its LogQL constants are changed before its release.

### 7. Namespace `lanius`, restricted Pod Security, and resource shape

- Namespace `lanius` with `pod-security.kubernetes.io/enforce: restricted`, `warn` and `audit` the same. Both images run non-root with a read-only root filesystem, no capabilities, and a RuntimeDefault seccomp profile, so no exception is needed (unlike `grus-dev`).
- Lanius: `feather-high` priority (above `cloudnet-workload` and `feather-standard`, below `feather-platform`), requests 250m CPU and 512Mi memory, limits 1 CPU and 1Gi memory, `automountServiceAccountToken: false`, an `emptyDir` for `/tmp`, TCP readiness and liveness probes on 25565.
- Strix: two replicas, `feather-standard`, requests 50m CPU and 64Mi memory, limits 200m CPU and 128Mi memory, HTTP probes on `/readyz` and `/healthz`. `STRIX_DATABASE_URL` comes from Secret `strix-db` (decision 11). Ingestion is serialised by the database advisory lock, so the second replica only serves the API.
- Both have a PodDisruptionBudget with `maxUnavailable: 1`.

**Consequences:** the memory request reserves about 1 GiB of the 5.2 GiB allocatable on each edge node for Lanius, which the CloudNet guard rails of the Helsinki change must account for. The numbers are a starting point; they are measured under the first scan (task 5.6).

### 8. Network policy: default deny, explicit allows

- `default-deny-all` for both ingress and egress in the namespace.
- Lanius ingress: TCP 25565 from `0.0.0.0/0`. With `externalTrafficPolicy: Local` the source is the real client, so the policy sees it.
- Lanius egress: DNS to `kube-dns` in `kube-system` (`k8s-app=kube-dns`, TCP and UDP 53); TCP 4318 to `alloy-receiver` pods in `grafana` (`app.kubernetes.io/instance=alloy-receiver`).
- Strix ingress: TCP 8080 from the connector pods (`app=controlled-cloudflared-connector`) in `cloudflare-tunnel-ingress-controller`.
- Strix egress: DNS as above; TCP 8080 to the `mimir-gateway` and `loki-gateway` pods in `grafana` (`app.kubernetes.io/component=gateway`, `app.kubernetes.io/instance` `mimir` or `loki`). The gateway pods listen on 8080; the Service port 80 is not what the policy matches. TCP 5432 to the session pooler pods of `feather-core-cluster-pg-pooler-rw` in `cnpg-system` (label `cnpg.io/poolerName: feather-core-cluster-pg-pooler-rw`), and to no other database pod.
- Kubelet probes come from the host and are not restricted by the policy (Cilium admits host probes).

**Consequences:** a compromised Lanius process cannot reach the API server, other namespaces, the Helsinki MGMT network or the internet. A Strix change that needs another endpoint has to amend the policy in Git. The repository has no NetworkPolicy on the Postgres side: `cnpg-system` accepts in-cluster traffic. This change adds none, so the Strix egress rule is the only restriction on the database path; a policy on the pooler is a separate change.

### 9. Images and pull secret

- Images: `harbor.onelitefeather.dev/onelitefeather/lanius` and `harbor.onelitefeather.dev/onelitefeather/strix`, pinned to release tags in Git (`0.1.0` first). Renovate proposes the updates. Digests are not pinned; the release workflow signs the images.
- Pull secret: a copy of the existing SOPS-encrypted `harbor.onelitefeather.dev` docker config used by the other products (for example `products/otis`), with the same recipients, as `harbor-pull`. It is needed only if the Harbor project is private; task 2.4 checks it.

### 10. Exposure order

1. Deploy Lanius and its policies (pull request 1), with no port forward.
2. Verify the telemetry from inside the cluster (group 5).
3. Expose the honeypot through the port forward and the pf limits (group 6, manual).
4. Merge the database pull request (role, database and password Secret), then deploy Strix and publish its hostname (pull request 2), once the honeypot has produced data.

**Consequences:** the honeypot can be unexposed by deleting the port forward, without any Git change. The statistics route follows the honeypot, so the website never shows a public API without data behind it.

### 11. Strix database: shared CloudNativePG cluster, own role and database

**Context and problem:** Loki keeps seven days, but the per-bot views need each bot's events for 365 days. Strix therefore needs a durable PostgreSQL database, and the question is which cluster holds it.

**Decision drivers**

- Repository precedent: the product databases of `feather-core` live on the shared cluster `feather-core-cluster-pg`. The one dedicated cluster, `ingot-loadtest-pg`, is for load tests and disables backups.
- The stored data must be backed up as the other data is: the WAL archive and the daily `ScheduledBackup` to `s3-store` cover the shared cluster.
- The shared cluster sits near its connection limit (`max_connections: 200`, see the comment in `cluster.yaml`).
- Bot addresses are personal data and should stay separated by role and database.
- Operating effort: a second cluster brings its own storage, pods, backup store and alerts.

**Considered options**

- **A. Shared cluster `feather-core-cluster-pg`, database `strix`, role `strix`, session pooler.** Chosen.
- **B. Dedicated small cluster `strix-pg`**, shaped like `ingot-loadtest-pg`, with its own object store and backup schedule. It isolates the personal data and the connection budget. It costs its own backup configuration, storage and pods on fr01, and one more cluster to monitor. Rejected for now; revisit if the connection or storage budget of A becomes the constraint.
- **C. Events in SQLite or a file on a volume.** Rejected: two replicas need one shared store and an advisory lock, and a volume sits outside the cluster's backup path.

**Decision**

- Role `strix` in `cluster.yaml`: `login: true`, `connectionLimit: 15`, password from Secret `role-strix` (basic-auth, keys `username` and `password`, the layout of `role-ingot-staging`).
- Database `strix` (`spec.name: strix`, owner `strix`, `databaseReclaimPolicy: retain`) as a `Database` object in `database/strix.yaml`, the way `ingot-staging` is declared.
- The application connects through the session pooler `feather-core-cluster-pg-pooler-rw` only. Its advisory locks need session state, so the transaction pooler is not used.
- Secret `strix-db` in namespace `lanius` carries `STRIX_DATABASE_URL` with the same password. This copies the pattern of `foundation/data/.../database-secrets`. The password is alphanumeric, so the URL needs no escaping.
- Connection budget: each replica uses at most 5 connections (a pool of 4 and one session that holds the ingest lock), so two replicas use at most 10 of the role's 15. The Strix change must keep its pool within this budget.

**Consequences**

- The role reserves up to 15 of the 200 connection slots. The existing Grafana alert on the cluster's backend count shows the effect.
- Bot addresses enter the cluster backups. Those backups have no expiry, because `s3-store` sets no `retentionPolicy`, so the 365-day limit does not reach them (open question 7).
- The database size is not estimated here. Task 10.3 measures it after a week. Option B is revisited if the shared 75 Gi volume or the connection budget becomes tight.
- The role owns only database `strix`. Task 7.6 checks that it reads no table of another database.

## Risks / Trade-offs

- **Helsinki outage.** Edge node or link failure makes the honeypot offline; the statistics show a gap, which is recorded as an observation and not interpolated.
- **Shared edge capacity.** Lanius and CloudNet share three nodes. Priority and requests keep the platform first; CloudNet is evicted before Lanius because of its lower priority.
- **Telemetry budget.** A scan flood raises the Loki ingestion rate of the whole tenant (8 MB/s, burst 16 MB), and the tenant allows 5,000 streams (`max_global_streams_per_user`). Stream labels must stay low-cardinality: the optional hint uses only the event name. Mitigation: small events, the pf limits, and a check of the ingestion metrics during the first scan.
- **Series budget.** Mimir allows 600,000 active series per user (`max_global_series_per_user`). The honeypot's series are bounded by the normalisation (task 1.2 records the current count).
- **Firewall mistake.** A wrong filter could leak the VIP route to mkgfire or Ludwigsburg. Mitigation: the `no-advertise` label keeps fr01 out; the manual verification in task 6.1 checks the advertised routes.
- **Legal and abuse.** Bot addresses are published per bot and kept for 365 days in the Strix database, and in the cluster backups for as long as those are kept (no retention policy is set). The public address also receives abuse reports. Mitigation: a legitimate-interest notice on the website with a contact for removal requests; the Outline runbook (task 10.4) describes the removal procedure, which deletes the IP's rows, while backups expire under the retention decision of open question 7; the maintainer reviews the wording.

## Migration Plan

1. Merge the proposal (`docs(openspec): propose add-minecraft-honeypot`).
2. Run the preflight and the synthetic check (group 1). Its result decides whether the separate change `add-lanius-log-labels` is needed before pull request 2.
3. Release Lanius and Strix 0.1.0 (group 2); their code pull requests are already merged.
4. Merge pull request 1, `feat(products): add the minecraft honeypot`. Flux deploys Lanius on the edge nodes with no public route and no port forward. Verify (group 5).
5. Expose the honeypot: the fw01 BGP check, the spare address and the pf rules (group 6).
6. Merge the database pull request, `feat(databases): add the strix database on postgresql` (group 7). It changes no running workload and must merge before step 7.
7. Merge pull request 2, `feat(products): publish the honeypot statistics`, which deploys Strix and its public route. Verify and observe (group 10).

**Rollback:** delete the fw01 port forward first, so that nothing reaches the honeypot; then revert the pull request that caused the problem (or remove the layer line). Reverting pull request 2 removes the public route only.

## Open Questions

1. The spare Hetzner IPv4 address, and whether it is already routed to fw01's WAN interface (operator).
2. The pf starting values (`max-src-conn`, `max-src-conn-rate`) and the overload table name.
3. Whether the fw01 HEL01-IN filter is already the community-plus-range form (task 5.2 of the Helsinki change).
4. Whether the Harbor project for the images is private (decides the pull secret; task 2.4 checks it).
5. Whether Loki needs the label hint (decided by task 1.3).
6. Whether the Helsinki change's task 5.2 has been completed on fw01 (operator).
7. Backup retention: `s3-store` sets no `retentionPolicy`, so backups keep bot addresses beyond the 365 days of the database. The maintainer decides the backup retention before the per-bot views go live; decision 11 depends on it.
