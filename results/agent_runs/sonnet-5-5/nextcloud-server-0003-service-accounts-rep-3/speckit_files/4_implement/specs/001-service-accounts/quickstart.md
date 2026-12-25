# Quickstart: validating Service Accounts

Prerequisites: a dev instance of this checkout with SQLite or PostgreSQL, `occ app:enable service_accounts`, users `admin`, `tomasz` (future manager), `anna`.

## Automated
- Unit/DB: `NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts/tests` (and `pgsql` for the atomic pairing tests).
- Core changes: `./autotest.sh sqlite tests/lib/User tests/lib/Authentication tests/lib/Accounts`.
- Behat: `build/integration` features `service_accounts*.feature`.
- New PHP files: run `build/autoloaderchecker.sh`.

## Manual scenarios (map to spec stories)
1. **Create & refuse login (US1)**: `occ service-account:create warehouse-scanners --manager=tomasz`; confirm Service badge in Accounts, notification for Tomasz, sharing search finds it by description, and web login, login-flow v1/v2 and password reset all fail.
2. **Tokens (US2)**: as Tomasz issue a token with a scope; `curl -u warehouse-scanners:<token> .../remote.php/dav/files/warehouse-scanners/`; see last-used; renew; revoke and retry (401); request an expiry above the maximum (400).
3. **Pairing (US3)**: create a code for 3 devices; run 4 parallel `curl` calls to `/pair`; expect 3 successes and 1 refusal; submit 5 wrong codes and confirm the code is used up and managers notified.
4. **Scan to me (US4)**: enable on account; `curl -u warehouse-scanners:<token> -F file=@a.pdf .../scan/anna`; file in `/Scans`, activity entry, list returns it, fetch by id; a person outside the receiver groups gets 403.
5. **Delivery (US5)**: run a local receiver, set the URL, `occ background-job:execute <RotateTokensJob id>` after backdating `last_rotation`; check payload, log entry, and retry behaviour with the receiver stopped.
6. **Convert & policy (US6)**: convert `scanner` that has an app password; confirm the app password still works and the account password is gone; lower the maximum lifetime and renew.
7. **Lifecycle (US7)**: delete a manager and the account; verify notifications, activity, audit log entries (no secrets).

Expected outcomes follow the acceptance scenarios in [spec.md](./spec.md); API shapes are in [contracts/](./contracts/), tables in [data-model.md](./data-model.md).
