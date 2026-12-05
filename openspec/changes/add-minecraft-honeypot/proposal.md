## Why

Automated scanners and bots reach every public Minecraft server within hours of its address appearing. The OneLiteFeather network does not know what this traffic looks like, and so cannot tell how much of it the real servers absorb, which clients it uses, or whether it tries exploit strings.

BLUF: this change deploys the honeypot Lanius (repository `Lanius`, change `add-honeypot-server`) and the statistics service Strix (repository `Strix`, change `add-stats-api`) to `feather-core`. Lanius runs on the Helsinki edge nodes and listens on TCP 25565 of its own public address, which is announced from Helsinki like the existing gateway address, so the scanners that reach it are the ones that reach Helsinki. Strix reads the honeypot's counters from Mimir and its events from Loki. Loki keeps seven days, so Strix copies the events into its own PostgreSQL database `strix` on the shared CloudNativePG cluster and keeps them for 365 days. It serves a public HTTPS API to the website: totals and charts, a list of bots by source address with what each one did and when it was last online, and a live activity feed. The per-bot views are published on purpose, like a Shodan host page, so source addresses leave the cluster in public output. The firewall fw01 is not managed by Flux, so the change also documents the three steps the operator must take there.

**Commit type and scope:** `feat(products)`. The repository uses `feat(products)` for new products (for example `feat(products): add the grus prototype`), and the honeypot is a new product run by OneLiteFeather, not a platform feature. Three code pull requests ship it:

1. `feat(products): add the minecraft honeypot` (pull request 1): Lanius, its address, its network policy and the edge-node admission.
2. `feat(products): publish the honeypot statistics` (pull request 2): Strix, its database connection, its network policy and its public route.
3. `feat(databases): add the strix database on postgresql` (the database pull request): the role `strix`, the database `strix` and the role's password Secret, in the `foundation-databases` layer. It merges before pull request 2 and changes no running workload.

The database pull request ships under another type and scope than the rest. The house rule is that a change which mixes types is two changes. The maintainer decides before this proposal merges whether the database objects move into their own change `add-strix-database`, merged first, as `add-ingot-staging-postgres` did for Ingot. Until then they stay listed here as a separate code pull request.

## What Changes

- **Lanius deployment:** one pod on the Helsinki edge nodes (zone `hel01`), in its own namespace with the restricted pod security profile. The pod tolerates the edge taint and carries a priority below the platform workloads, so it never displaces Envoy or the system DaemonSets.
- **Public address:** a LoadBalancer Service for TCP 25565 from the Helsinki address pool. The Service's address is announced to fw01 through the existing Helsinki announcement, so it is reachable only through a Helsinki node that runs a ready honeypot pod. The client's real source address is preserved.
- **Network policy:** inbound TCP 25565 from anywhere on the public side. Outbound only to the telemetry collector and DNS. Everything else is denied.
- **Edge-node admission:** the honeypot namespace is added to the list of workloads allowed on the edge nodes, which is defined by the networking change `add-helsinki-anycast-ingress`.
- **Strix deployment:** one service in its own namespace with read-only access to Mimir and Loki, and write access only to its own database. Outbound only to the two query endpoints, the database pooler and DNS. Two replicas; the ingester holds a PostgreSQL advisory lock, so only one replica ingests at a time.
- **Strix database:** database `strix`, owned by the role `strix`, on the shared CloudNativePG cluster `feather-core-cluster-pg`, reached only through the session pooler. The role's password is a SOPS Secret in `cnpg-system`, and the connection string is a copy in namespace `lanius`. The cluster's existing backup covers the database. Shipped in the database pull request, which merges before pull request 2.
- **Public route:** an HTTPS route under the OLF domain that exposes only `/v1/stats`, `/v1/bots`, `/v1/bots/{ip}` and `/v1/activity`. Health endpoints and every other path stay private. The website's origins are the CORS allowlist.
- **fw01 runbook (operator work, not Flux):** the steps are documented in Outline, collection Infrastruktur:
  1. port-forward the spare Hetzner address on TCP 25565 to the honeypot Service address;
  2. rate-limit new connections per source on the forward;
  3. extend the Helsinki BGP import filter so it accepts the honeypot address.

## Capabilities

### New Capabilities

- `minecraft-honeypot-deployment`: where the honeypot runs, how it is reachable from the internet, what it may reach, and what it may use on the cluster; plus the fw01 runbook as a documented obligation.
- `honeypot-stats-service`: where the statistics service runs, what it may reach, and how the public route exposes it.

### Modified Capabilities

- None in `openspec/specs/`, which is empty. The edge-node workload list is defined in the open change `add-helsinki-anycast-ingress`; see Impact.

## Impact

- **Layers:** the `prod` products layer (`products/layers/feather-core/prod`) and, for the database pull request, the `foundation-databases` layer. No new layer, no rename. The database objects are additive: a new role and a new database, and no existing role or database changes.
- **Runtime:** the honeypot adds one pod to each edge node it is scheduled on, and three BGP-announced routes from Helsinki for the new address. Nothing else on the edge nodes changes. Strix adds two pods and one database whose size grows with the events it keeps.
- **Edge nodes:** `add-helsinki-anycast-ingress` defines the only workloads allowed on the edge nodes. This change adds the honeypot to that list. The list is currently part of an open change and not yet in `openspec/specs/`; its owner must accept this addition before the code pull request merges.
- **Routing:** the honeypot address is a new LoadBalancer address. The Helsinki import filter on fw01 must accept it, or the route never reaches fw01.
- **Public exposure:** a public address and a public HTTPS hostname are new. Both are visible to the internet, which is the purpose of the honeypot.
- **Privacy:** source addresses are personal data. Loki keeps them for seven days. From this change on, Strix keeps them in its database for 365 days and publishes them per bot on `/v1/bots`, `/v1/bots/{ip}` and `/v1/activity`. The processing rests on legitimate interest (Art. 6(1)(f) GDPR, IT security research). The Datenschutz notice on the website must describe it, with the 365-day retention and a contact for removal requests, before the per-bot views go live. The Outline runbook (task 10.4) records the same for operators. The aggregated `/v1/stats` contains no address.
- **Dependencies:**
  - Lanius image and Strix image must exist and be pinned before the code pull requests are merged.
  - Mimir and Loki must already receive the honeypot's telemetry, which depends on the Alloy receiver.
  - The Strix role and database exist (database pull request) before pull request 2 is merged.
  - The fw01 runbook must be completed before the first external connection can arrive.

## Out of scope

- fw01 itself: its configuration is operator work, not Flux. This change only documents it.
- The DNS record for the public hostname and the Cloudflare configuration, unless the design decides they belong in this repository.
- Anycast for the honeypot address. One Helsinki site is enough for observation.
- IPv6.
- Any change to the gateway, the database VIPs or the other Helsinki addresses.
- Dashboards in Grafana for the honeypot. Operators can use the existing Mimir and Loki data sources.

## Open questions

- The rate limit on fw01 trades observation for protection: a strict limit hides bursts that are the most interesting data. The threshold needs a decision from the operator.
- The public hostname for Strix is not chosen. Design decides it.
- Whether the honeypot must answer the Helsinki MGMT network differently, for example to avoid self-scans. Not decided.
- Backup retention: the object store `s3-store` sets no `retentionPolicy`, so backups, which contain the bot addresses, have no expiry today. The 365-day limit of the database does not reach them. The maintainer decides before the per-bot views go live (design open question 7).
- Whether the database pull request becomes its own change `add-strix-database` (see the commit type paragraph).
