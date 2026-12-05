# Tasks: add-minecraft-honeypot

**Ships as:** `feat(products)`, in two code pull requests in this order (as in the proposal):

1. `feat(products): add the minecraft honeypot`: Lanius, its address, its network policy and the edge-node admission (groups 3 and 4).
2. `feat(products): publish the honeypot statistics`: Strix and its public route (groups 7 and 8).

Proposal pull request: `docs(openspec): propose add-minecraft-honeypot`.

**Cross-change dependencies and order**

1. `add-honeypot-server` (Lanius) and `add-stats-api` (Strix): their code pull requests are merged before group 2 starts. Group 1 (preflight, task 1.3) must finish before the Strix code pull request is opened, because the Loki line shape decides Strix's LogQL.
2. Group 2 (images and release 0.1.0 of both) precedes pull request 1 and pull request 2, because the manifests pin those tags.
3. If task 1.3 shows that Loki needs a label hint, that hint is a separate change `add-lanius-log-labels` with its own proposal (scope `observability`). It is merged before pull request 2. It is not part of this change.
4. The groups after each opened pull request (5 and 6 after pull request 1; 9 after pull request 2) are listed after the opening task because they can only happen after that merge. The firewall exposure (group 6) happens after group 5 passes, and before pull request 2, so the honeypot starts receiving traffic before its statistics route is published.
5. Launchpad (`add-threat-landscape-page`) needs pull request 2 merged and verified, plus one to two weeks of public data.
6. Code pull requests contain no file under `openspec/`. Checkboxes are ticked in a follow-up pull request.
7. Gradle is not used here. Before any heavy job in the sibling repositories, check `MemAvailable` in `/proc/meminfo` (at least 4 GB).

## 0. Proposal and dependencies

- [ ] 0.1 (manual) Open the proposal pull request `docs(openspec): propose add-minecraft-honeypot` from branch `docs/openspec-propose-add-minecraft-honeypot`. It contains only `openspec/changes/add-minecraft-honeypot/`. Merge it. Verification: `openspec validate add-minecraft-honeypot --strict` passes on `main`.

## 1. Preflight and naming checks (before the Strix code pull request)

- [ ] 1.1 Confirm the VIP `10.200.90.9` is free immediately before pull request 1 is opened. Verification: `kubectl get svc -A -o json` lists no LoadBalancer with `10.200.90.9` (the repository grep alone missed `10.200.90.10` earlier), and `git grep -n "10.200.90.9" origin/main` returns nothing. Both outputs are recorded in pull request 1.
- [ ] 1.2 Record the baseline of Mimir active series and Loki ingestion (`cortex_ingester_memory_series` and the Loki ingestion metrics) from a debug pod in `grafana`. Verification: values recorded; the expected honeypot series (under 25,000) fit inside `max_global_series_per_user: 600000`.
- [ ] 1.3 Synthetic naming check (creates no honeypot data). From a debug pod with a temporary name in namespace `lanius`, send one OTLP/HTTP JSON request to `http://alloy-receiver.grafana.svc.cluster.local:4318/v1/metrics` with resource `service.name=lanius-verify` and one monotonic cumulative counter `lanius.handshakes` (value 1, attributes `intent=status`, `protocol_version=774`, `country=XX`), and one request to `/v1/logs` with the same resource and one log record (body `handshake`, attribute `lanius.event=handshake`, `client.address=192.0.2.1`). Delete the debug pod. Then query Mimir for `lanius_handshakes_total{job="lanius-verify"}` and Loki for the record. Verification: the result of the check records (a) the exact Mimir series name and labels, (b) the exact Loki line and its stream labels, and (c) whether a `service_name` or a `job` label exists. The check uses `lanius-verify`, so it never appears in the `lanius` series that Strix reads. It leaves one series in Mimir with `job="lanius-verify"`, which is accepted.
- [ ] 1.4 Loki series limit experiment for the `uniqueSources` query. Send one OTLP/HTTP JSON request to `/v1/logs` with service `lanius-verify` containing 600 records, each with a different `client.address`. Run the Strix form `count(sum by (client_address) (count_over_time({service_name="lanius-verify"} | json | lanius_event="handshake" [1h])))`, adjusting the selector to the label found in 1.3. Verification: the result, or the series-limit error text, is recorded in the Strix pull request; it decides open question 3 of `add-stats-api`.
- [ ] 1.5 (manual) Read-only check on fw01 by the operator (root): `vtysh -c 'show bgp summary'` lists `10.200.2.21` to `.23` in state Established with AS 64606, and `show route-map HEL01-IN` shows whether the filter uses the prefix list or the community plus pool range. Verification: the output is recorded in pull request 1; it decides the fw01 step of group 6.

## 2. Images and releases (after the Lanius and Strix code pull requests are merged)

- [ ] 2.1 (manual) Merge the Lanius code pull request `feat(honeypot): add the lanius honeypot server` and the Strix code pull request `feat(api): serve honeypot statistics for the website`. Verification: both repositories' `main` contain the merge commits.
- [ ] 2.2 (manual) Merge the release-please pull requests of Lanius and Strix for version 0.1.0. The release pull request is what deploys, per the release workflow. Verification: tags `0.1.0` exist in both repositories and their release workflows have finished.
- [ ] 2.3 Confirm the images. Verification: `skopeo inspect docker://harbor.onelitefeather.dev/onelitefeather/lanius:0.1.0` and the same for `strix` succeed; `cosign verify` with the identity of the reusable docker-publish workflow succeeds for both.
- [ ] 2.4 Confirm the Harbor project visibility, which decides whether the `harbor-pull` secret is needed. Verification: an anonymous `skopeo inspect` of the two images succeeds (no pull secret needed) or fails with an authentication error (the secret is needed). Record the result.

## 3. Lanius manifests (pull request 1)

- [ ] 3.1 Create `products/lanius/clusters/feather-core/lanius/` with `kustomization.yaml` (namespace `lanius`, resources for the namespace, the network policies, the Lanius workload and, if task 2.4 requires it, the pull secret). Verification: `kubectl kustomize products/lanius/clusters/feather-core/lanius` renders without error.
- [ ] 3.2 `namespace.yaml`: namespace `lanius` with `pod-security.kubernetes.io/enforce`, `warn` and `audit` all set to `restricted`. Verification: the labels are present in the rendered output.
- [ ] 3.3 `networkpolicy.yaml`: `default-deny-all` for ingress and egress; Lanius ingress TCP 25565 from `0.0.0.0/0`; Lanius egress DNS (`kube-system`, `k8s-app=kube-dns`, TCP and UDP 53) and TCP 4318 to `grafana` pods with `app.kubernetes.io/instance=alloy-receiver`. Verification: `./.github/scripts/validate.sh` exits 0, and the rendered policies match design decision 8.
- [ ] 3.4 `lanius.yaml`: Deployment with two replicas, priority `feather-high`, node selector `topology.kubernetes.io/zone: hel01`, toleration `node-role.feather/edge` (`NoSchedule`), topology spread over hostnames, the image `harbor.onelitefeather.dev/onelitefeather/lanius:0.1.0`, `automountServiceAccountToken: false`, restricted security context (non-root UID 10001, read-only root filesystem, no capabilities, RuntimeDefault seccomp), an `emptyDir` for `/tmp`, TCP probes on 25565, environment `OTEL_SERVICE_NAME=lanius`, `OTEL_EXPORTER_OTLP_ENDPOINT=http://alloy-receiver.grafana.svc.cluster.local:4318`, `OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf`, and the `LANIUS_*` settings from the Lanius README. Requests 250m CPU and 512Mi memory, limits 1 CPU and 1Gi memory. Verification: `validate.sh` exits 0.
- [ ] 3.5 In the same file: a PodDisruptionBudget with `maxUnavailable: 1`, and the Service `lanius` of type `LoadBalancer` with annotation `lbipam.cilium.io/ips: "10.200.90.9"`, labels `bgp.onelite.feather/site: hel01`, `bgp.onelite.feather/no-advertise: "true"` and `onelite.feather/bgp: "announce"`, `externalTrafficPolicy: Local`, and port 25565/TCP to the container port. Verification: `validate.sh` exits 0.
- [ ] 3.6 Add `../../../lanius/clusters/feather-core/lanius` to `products/layers/feather-core/prod/kustomization.yaml`. Verification: `kubectl kustomize products/layers/feather-core/prod` renders the new objects, and the diff of the layer file is that single line.
- [ ] 3.7 If task 2.4 shows a private project: copy `harbor.onelitefeather.dev.dockerconfigjson.sops.json` from `products/otis/clusters/feather-core/otis/` into the new directory and add the `harbor-pull` secret generator. Verification: the file is still SOPS-encrypted and contains no plain token.

## 4. Open pull request 1 (implementation of pull request 1 ends here)

- [ ] 4.1 Open pull request 1 from a branch of `main` with the title `feat(products): add the minecraft honeypot`. The description follows the repository's pull request template, in English, and includes the results of tasks 1.1, 1.3, 1.4 and 2.4. It contains only `products/` changes and no file under `openspec/`, and no session attribution line. Verification: `./.github/scripts/validate.sh` is green and `git diff --name-only origin/main` shows no path starting with `openspec/`.

## 5. After merge of pull request 1: verify the Lanius path (manual and read-only, not part of the pull request)

- [ ] 5.1 Flux reconciled. Verification: the prod layer is Ready; `kubectl -n lanius get pods -o wide` shows two Running Lanius pods on two different `hel01-wrk-ed-0x` nodes.
- [ ] 5.2 The VIP is announced from the edge nodes only. Verification: `kubectl -n lanius get svc lanius -o wide` shows `10.200.90.9`; `cilium bgp routes advertised ipv4 unicast` on a hel01 node lists `10.200.90.9/32`; the same command on an fr01 node does not.
- [ ] 5.3 Mimir receives the series from the real honeypot. Verification: from a debug pod with the Lanius labels, `curl -G http://mimir-gateway.grafana.svc.cluster.local/prometheus/api/v1/query --data-urlencode 'query=sum(increase(lanius_handshakes_total{job="lanius"}[1h]))'` returns a result once a test ping has arrived (run from an internal host; see 6.4).
- [ ] 5.4 Loki receives the records. Verification: the LogQL constant that Strix uses returns records with `lanius.event` values, and the line and labels match the Strix golden fixtures. If they differ, stop and open a Strix fix before pull request 2.
- [ ] 5.5 Egress is restricted. Verification: from a debug pod with the Lanius labels, a TCP connection to `1.1.1.1:443` and to `10.200.2.35:80` (mc01) fails, while DNS and `alloy-receiver:4318` succeed.
- [ ] 5.6 Resources under an internal load test (for example a few hundred pings from a test client). Verification: `kubectl top pods -n lanius` is recorded; if memory use exceeds 80% of the request, the requests are changed in a follow-up pull request.

## 6. Firewall exposure and live test (manual, after group 5 passes; root on fw01 by the operator)

- [ ] 6.1 (manual) Before any traffic: the fw01 BGP filter accepts the VIP. If the filter is the prefix list of the Helsinki change, add `10.200.90.9/32` to the alias `HEL_INGRESS_VIPS` and apply without a session reset. If it is the community plus pool range (task 5.2 of `add-helsinki-anycast-ingress`), no change is needed. Verification: `show bgp ipv4 unicast 10.200.90.9/32` lists the hel01 next hops with local-preference 200 and community `64606:901`; `show bgp ipv4 neighbors <peer> advertised-routes` shows no `10.200.90.9` on mkgfire, Ludwigsburg or the site sessions.
- [ ] 6.2 (manual) The spare Hetzner address is routed to the fw01 WAN interface and answers ICMP from an external host. Verification: `ping -c 3 <HETZNER_SPARE_IP>` from an external host succeeds. The address is recorded in the firewall documentation, not in this repository.
- [ ] 6.3 (manual) Apply the pf rules in this order, with the starting rate values from the design (reviewed after one week):

  ```
  table <lanius_abuse> persist
  block quick from <lanius_abuse>
  rdr on $wan_if inet proto tcp from any to <HETZNER_SPARE_IP> port 25565 -> 10.200.90.9 port 25565
  pass in quick on $wan_if inet proto tcp from any to <HETZNER_SPARE_IP> port 25565 flags S/SA keep state (max-src-conn 30, max-src-conn-rate 15/60, overload <lanius_abuse> flush global)
  ```

  Verification: `pfctl -sr | grep 25565` and `pfctl -sn | grep 25565` show the rules; `pfctl -t lanius_abuse -T show` is empty.
- [ ] 6.4 (manual) Live test from an external host: `mcstatus <HETZNER_SPARE_IP>:25565 status` returns the configured MOTD, and a test client with an offline username connects. Verification: `pfctl -ss | grep 10.200.90.9` shows the state; `ip route get <client>` on the serving edge node returns the default gateway `10.200.2.1`, so the reply goes back through fw01; Mimir and Loki contain the records within five minutes.
- [ ] 6.5 (manual) Overload test: a source opening more connections than `max-src-conn` is cut off and listed in `<lanius_abuse>`; `pfctl -t lanius_abuse -T flush` removes the test address afterwards. Verification: as listed.

## 7. Statistics route manifests (pull request 2)

- [ ] 7.1 Add `products/lanius/clusters/feather-core/lanius/strix.yaml`: Deployment with two replicas, priority `feather-standard`, the image `harbor.onelitefeather.dev/onelitefeather/strix:0.1.0`, the same restricted security context, requests 50m CPU and 64Mi memory, limits 200m CPU and 128Mi memory, environment `STRIX_LISTEN=:8080`, `STRIX_MIMIR_URL=http://mimir-gateway.grafana.svc.cluster.local/prometheus`, `STRIX_LOKI_URL=http://loki-gateway.grafana.svc.cluster.local`, `STRIX_JOB=lanius`, `STRIX_ALLOWED_ORIGINS=https://onelitefeather.net`, HTTP probes on `/readyz` and `/healthz`; a PodDisruptionBudget with `maxUnavailable: 1`; and a ClusterIP Service `strix` on port 8080. Verification: `validate.sh` exits 0.
- [ ] 7.2 Add the Strix network policies to `networkpolicy.yaml`: ingress TCP 8080 from `cloudflare-tunnel-ingress-controller` pods with `app=controlled-cloudflared-connector`; egress DNS and TCP 8080 to `grafana` pods with `app.kubernetes.io/component=gateway` and `app.kubernetes.io/instance` `mimir` or `loki` (the gateways listen on container port 8080). Verification: `validate.sh` exits 0; the rendered policies match design decision 8.
- [ ] 7.3 Add `strix-cloudflare-tunnel.yaml`: an Ingress with `ingressClassName: cloudflare-tunnel`, host `api-lanius.onelitefeather.net`, one path of type `Exact` on `/v1/stats` to Service `strix` on port 8080, and the annotation `cloudflare-tunnel-ingress-controller.strrl.dev/backend-protocol: http`. Verification: `kubectl kustomize` renders the Ingress; `validate.sh` exits 0.
- [ ] 7.4 Add Strix to the Lanius kustomization resources. Verification: `kubectl kustomize products/layers/feather-core/prod` renders both workloads, and nothing outside `lanius` changed.

## 8. Open pull request 2 (implementation ends here)

- [ ] 8.1 Open pull request 2 from a branch of `main` with the title `feat(products): publish the honeypot statistics`. The description follows the repository's pull request template, in English, and includes the Loki check of 5.4, the internal Strix check (`/v1/stats?range=24h` answered from a debug pod, `range=1y` answered with `400`, `/healthz` answered with `200`), and the fw01 state from 6.1. It contains only `products/` changes and no file under `openspec/`, and no session attribution line. Verification: `validate.sh` is green and `git diff --name-only origin/main` shows no path starting with `openspec/`.

## 9. After merge of pull request 2: verify and observe (manual and read-only, not part of the pull request)

- [ ] 9.1 Public route and CORS. Verification: `curl -sS "https://api-lanius.onelitefeather.net/v1/stats?range=7d" | jq -r .range` prints `7d`; `curl -s -o /dev/null -w '%{http_code}' https://api-lanius.onelitefeather.net/v1/stats/x` prints `404`; `curl -s -o /dev/null -w '%{http_code}' https://api-lanius.onelitefeather.net/healthz` prints `404`; `curl -sSI -H "Origin: https://onelitefeather.net" "https://api-lanius.onelitefeather.net/v1/stats?range=24h"` shows `access-control-allow-origin: https://onelitefeather.net`, and the same request with `Origin: https://example.org` shows no such header.
- [ ] 9.2 Public figures move. Verification: `curl -sS "https://api-lanius.onelitefeather.net/v1/stats?range=24h"` shows `totals.logins` of at least 1 within ten minutes of the test in 6.4 (the cache lasts five minutes).
- [ ] 9.3 Review after seven days: the number of addresses in `<lanius_abuse>`, Loki ingestion against the 8 MB/s tenant limit, Mimir series, and the resource use. Record the decisions for the pf values and the replica count in a follow-up pull request. Verification: the review is recorded in the Outline runbook (9.4) and open question 2 is closed.
- [ ] 9.4 (manual) Outline runbook in the collection Infrastruktur: topology, BGP filter, pf rules, the emergency unexpose (delete the port forward first, then the layer line), rollback, and the link to the Lanius README. Verification: the document exists and is linked from the GitOps document.
