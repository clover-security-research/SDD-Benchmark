# Live validation: Add from link and folder feeds

**Purpose**: Record of what was validated on a running instance during implementation (task T142), what still
needs a manual walk-through by the contributor, and the steps to do it.
**Feature**: [spec.md](../spec.md) · [quickstart.md](../quickstart.md)

## Environment used by the agent

- `php -S` built-in server on PHP 8.3, sqlite instance (plus a temporary PostgreSQL 16 instance for the
  database-specific tests), testing app enabled, brute-force and rate-limit protection disabled as in CI
  (`build/integration/run.sh`).
- No browser and no reachable public download source were available. `cron` was not running.

## Results

| # | Quickstart row | How it was checked | Result |
|---|---|---|---|
| 1–3 | US1 add, duplicate name, size limit | Unit tests (`FeedRunnerLinkTest`, `RemoteFetcherTest`, `DownloadSinkTest`); size, gzip-bomb, redirect-body, error-body and stalled-transfer aborts checked against a real local HTTP server with Guzzle's cURL handler | Pass, but not walked through in the browser |
| 4 | Refused addresses | Behat `feeds.feature` (loopback, link-local, private, `ftp://`, user info) on the live server | Pass |
| 5 | Viewer / public share | Behat (`POST /links` as viewer → 404) | Pass; public share page not checked in a browser |
| 6 | Internal hosts | Behat + `occ config:app:set files feeds_internal_hosts` with invalid values (command exits 1, old value kept) | Pass |
| 7 | Redirect to refused address | Unit tests (`RemoteFetcherTest` redirect cases) | Pass, no live source |
| 8–9 | Schedules, versions in place | Unit tests (`FeedScheduleCalculatorTest`, `FeedRunnerTest`) | Not walked through live (no cron, no source) |
| 10 | Pause after 5 failures | Unit tests | Not walked through live |
| 11 | Team folder / external mount | Unit tests (`FeedAccessServiceTest`) | Not walked through live (apps not installed) |
| 12 | Edit without re-entering sign-in | Behat (`credentialsDiscarded`) | Pass |
| 13 | Trigger endpoint | Behat: no body, same-site / other-site `url`, signed / unsigned / wrong signature, unknown token, regenerated token | Pass. The 429 limit is covered by unit tests because CI disables rate limiting |
| 14 | Access loss / takeover | Live: deleting users removed their feeds; unit tests for listeners and recheck job | Partially live |
| 15 | Switches, budget, audit | Behat (switches → trigger 404), `occ` typed values; unit tests for the budget (sqlite and pgsql) and audit redaction | UI and audit log file not checked live |

## Steps for the contributor

Do this on a development instance with `cron` configured, the *admin_audit* app enabled
(`occ config:app:set admin_audit logfile --value=/tmp/audit.log`), and a second machine or container that serves test files
(for example `python3 -m http.server` on a LAN address).

1. Build the frontend with Node 24: `npm ci && npm run build`.
2. Run every row of the quickstart "Scenario checks" table in the browser as described there, with the users
   `jakob` (editor), `priya` (editor) and `viewer` (view only) on a shared folder *Drawings*.
3. Add the LAN host of the file server to *Admin settings → Files → Internal hosts* before rows 1–3 and 8–10.
4. For row 3 (unknown size), serve a chunked response, e.g. a PHP script that prints 1 MiB blocks in a loop.
5. For row 13, use the `curl` examples in [contracts/trigger-endpoint.md](../contracts/trigger-endpoint.md).
6. Afterwards check `grep 'Feed "' /tmp/audit.log`; no password, token or query value may appear.
7. Security spot check: `occ config:system:set allow_local_remote_servers --value=true --type=boolean` and
   repeat row 4. Loopback and link-local addresses must still be refused.
