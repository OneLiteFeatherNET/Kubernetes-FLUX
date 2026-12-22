## Why

The Helsinki OPNsense pair serves one hand-issued web GUI certificate: `CN=fw01.onelite.feather`, valid until 2030, copied to fw02 by the HA sync. fw02 therefore answers with a certificate that does not name it, nothing renews the certificate, and it ignores the 30-day lifetime policy (`shorten-cert-lifetimes`). The firewalls' own ACME plugin is not an option: for every HTTP-01 validation it runs `pfctl -f` with a one-line ruleset, which drops all filter and NAT rules on the firewall until its cleanup reloads them.

## What Changes

- Two cert-manager Certificates from step-ca (`StepClusterIssuer step-ca-issuer`, 30 days, ECDSA P-256) in a new namespace `opnsense-certs`:
  - `fw01-gui`: `fw01.onelite.feather`, `fw01.hel.int.onelitefeather.net`, plus the CARP VIP names `fw.onelite.feather`, `fw.hel.int.onelitefeather.net`;
  - `fw02-gui`: the same with `fw02`.
- CronJob `opnsense-cert-push` (every 6 h, `python:3.13-slim`, stdlib only): per firewall it compares the GUI certificate entry (refid `68e1121d00029`) with the cert-manager leaf and replaces certificate and key through the Trust API (`action: import`) when they differ. TLS to the firewalls is verified against the root (trust-manager ConfigMap).
- On the firewalls (done by hand, recorded here):
  - API user `cert-push` with only the privilege "System: Trust: Certificates", created on fw01 and synced to fw02;
  - HA sync item `certs` removed, so each firewall keeps its own certificate;
  - cron job "Restart web GUI service" daily at 04:30, because the API user has no right to restart services.
- NetworkPolicies: default deny; DNS and TCP 8444 to the firewalls' own DMZ and transit addresses only.
- Alert `opnsense-cert-push-stale` when the CronJob has not succeeded for 13 h. The firewall certificates are not cert-manager Secrets on the firewall side, so the existing expiry alerts cannot see them.

**Commit types and scopes:** this proposal ships as `docs(openspec)`; the implementation as `feat(certificates)`. Switching Strix to `fw.onelite.feather` follows as `fix(lanius)` once both firewalls serve the new certificates.

## Out of scope and non-goals

- No ACME on the firewalls (see Why).
- No IP address in the certificates; the old one carried the public WAN address, nothing verifies against it.
- MikroTik: separate change, needs access from the home network and a router firewall rule.

## Impact

- New capability `firewall-gui-certificates`.
- New: `foundation/certificates/clusters/feather-core/opnsense-certs/`; changed: the certificates layer entry and `services/observability/clusters/feather-core/grafana/alerting/rules.yaml`.
