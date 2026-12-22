## 1. Firewalls (by hand)

- [x] 1.1 Back up `/conf/config.xml` on fw01 and fw02
- [x] 1.2 fw01: remove HA sync item `certs`; create API user `cert-push` (privilege "System: Trust: Certificates"); cron job "Restart web GUI service" daily 04:30; HA sync to fw02
- [x] 1.3 Verify: key works for `api/trust/cert/search` on both, `api/core/service/search` answers 403

## 2. Cluster

- [x] 2.1 Namespace, Certificates `fw01-gui`/`fw02-gui`, NetworkPolicies, CronJob, SOPS secret with the API key
- [x] 2.2 Alert `opnsense-cert-push-stale`
- [x] 2.3 Both Certificates Ready (30 days)

## 3. Rollout

- [x] 3.1 Bootstrap fw02 by hand (connect under the fw01 name), restart GUI on fw02, verify `fw02.onelite.feather:8444`
- [x] 3.2 Run the job once by hand: fw01 pushed, fw02 up to date; restart GUI on fw01; verify `fw01` and `fw` names
- [x] 3.3 Switch Strix to `fw.onelite.feather` without `hostAliases` (`fix(lanius)`)
- [x] 3.4 Remove the config backups on both firewalls
- [x] 3.5 Open the pull request `feat(certificates): push step-ca certificates to the OPNsense GUIs`

## 4. Found during rollout

- [x] 4.1 The trust store held only the root; the old certificate carried the intermediate in its own field. Added "OneLiteFeather CA Intermediate CA" as a CA on both firewalls (no longer synced), so an imported leaf links to it and the GUI serves the full chain
- [x] 4.2 First run failed with HTTP 400: OPNsense rejects a GET with a JSON content type (fixed in #869)
