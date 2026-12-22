## Context

fw01 (MASTER) and fw02 (BACKUP) sync users, rules, NAT, cron and (until now) certificates over XMLRPC. Both web GUIs use the certificate entry with refid `68e1121d00029`. Strix (namespace `lanius`) calls the fw01 API through the CARP VIP 10.200.2.1 using the name `fw01.onelite.feather` via `hostAliases`.

## Decision drivers

- No change to the firewall rule set, ever, for a certificate renewal.
- Automatic renewal under the 30-day policy, with alerting.
- Least privilege on the firewall for whatever automates it.
- Clients of the VIP keep working after a CARP failover.

## Considered options

1. **cert-manager in the cluster plus a push job over the OPNsense API** — chosen.
2. os-acme-client on the firewalls (HTTP-01) — rejected: flushes the pf rule set for every validation (`HttpOpnsense.php`, `pfctl -f acme_anchor_setup`); on the MASTER that is a NAT outage and an open firewall every 60 days.
3. `step` CLI with mTLS renewal and a cron script on each firewall — rejected: hand-installed software on OPNsense that nobody maintains through upgrades.

## Decision

Option 1.

- **Replace in place.** The job updates the existing entry (same refid), so the GUI setting never changes and both firewalls keep pointing at their local copy.
- **Leaf only.** The Trust API accepts exactly one certificate; OPNsense adds the intermediate from its CA store ("onelite.feather CA").
- **No service rights.** "Status: Services" would allow stopping any service; instead a nightly cron job restarts the GUI (about 1–2 s). A new certificate is live within 24 h of the push, while 10 days of validity remain at renewal.
- **VIP names in both certificates**, so Strix can address `fw.onelite.feather` and verify against whichever firewall is MASTER.
- **One API key for both firewalls.** Users are an HA sync item; per-firewall keys would need the user sync to be split. The key can only change certificates.
- **Bootstrap.** fw02 initially serves the fw01 certificate, so its first push is done by hand (connecting to fw02 under the fw01 name); from then on the job verifies the real names.

## Consequences

- Good: fw02 gets a matching certificate; renewal and alerting are automatic; nothing on the firewalls but one API user and one cron job.
- Neutral: the GUI restarts nightly.
- Bad: certificates added later on fw01 no longer reach fw02 by sync; they have to be created on both.
