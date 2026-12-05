## Why

Automated scanners and bots reach every public Minecraft server within hours of its address appearing. The OneLiteFeather network does not know what this traffic looks like, and so cannot tell how much of it the real servers absorb, which clients it uses, or whether it tries exploit strings.

BLUF: this change deploys the honeypot Lanius (repository `Lanius`, change `add-honeypot-server`) and the statistics service Strix (repository `Strix`, change `add-stats-api`) to `feather-core`. Lanius runs on the Helsinki edge nodes and listens on TCP 25565 of its own public address, which is announced from Helsinki like the existing gateway address, so the scanners that reach it are the ones that reach Helsinki. Strix reads the honeypot's counters from Mimir and its events from Loki, and exposes one aggregated, privacy-safe API over HTTPS to the website. The firewall fw01 is not managed by Flux, so the change also documents the three steps the operator must take there.

**Commit type and scope:** `feat(products)`. The repository uses `feat(products)` for new products (for example `feat(products): add the grus prototype`), and the honeypot is a new product run by OneLiteFeather, not a platform feature. Two code pull requests ship it, in this order:

1. `feat(products): add the minecraft honeypot`: Lanius, its address, its network policy and the edge-node admission.
2. `feat(products): publish the honeypot statistics`: Strix and its public route.

## What Changes

- **Lanius deployment:** one pod on the Helsinki edge nodes (zone `hel01`), in its own namespace with the restricted pod security profile. The pod tolerates the edge taint and carries a priority below the platform workloads, so it never displaces Envoy or the system DaemonSets.
- **Public address:** a LoadBalancer Service for TCP 25565 from the Helsinki address pool. The Service's address is announced to fw01 through the existing Helsinki announcement, so it is reachable only through a Helsinki node that runs a ready honeypot pod. The client's real source address is preserved.
- **Network policy:** inbound TCP 25565 from anywhere on the public side. Outbound only to the telemetry collector and DNS. Everything else is denied.
- **Edge-node admission:** the honeypot namespace is added to the list of workloads allowed on the edge nodes, which is defined by the networking change `add-helsinki-anycast-ingress`.
- **Strix deployment:** one service in its own namespace with read-only access to Mimir and Loki. Outbound only to those two query endpoints and DNS.
- **Public route:** an HTTPS route under the OLF domain that exposes only the statistics endpoint, with the website's origins as the CORS allowlist.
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

- **Layers:** the `prod` products layer (`products/layers/feather-core/prod`). No new layer, no rename.
- **Runtime:** the honeypot adds one pod to each edge node it is scheduled on, and three BGP-announced routes from Helsinki for the new address. Nothing else on the edge nodes changes.
- **Edge nodes:** `add-helsinki-anycast-ingress` defines the only workloads allowed on the edge nodes. This change adds the honeypot to that list. The list is currently part of an open change and not yet in `openspec/specs/`; its owner must accept this addition before the code pull request merges.
- **Routing:** the honeypot address is a new LoadBalancer address. The Helsinki import filter on fw01 must accept it, or the route never reaches fw01.
- **Public exposure:** a public address and a public HTTPS hostname are new. Both are visible to the internet, which is the purpose of the honeypot.
- **Privacy:** source addresses are personal data. They are stored only in Loki (seven days) and never leave the cluster in public output (see `add-stats-api`). The Datenschutz notice on the website must describe this processing before the honeypot goes live.
- **Dependencies:**
  - Lanius image and Strix image must exist and be pinned before the code pull requests are merged.
  - Mimir and Loki must already receive the honeypot's telemetry, which depends on the Alloy receiver.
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
