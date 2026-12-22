<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->
# Validation quickstart

Run these scenarios after implementation on a disposable Nextcloud 36 instance. Use PHP 8.3 or later, the Node/npm versions in root `package.json`, a web server, a local mail capture service and SQLite or PostgreSQL. Use two reachable instances for federated shares and a controlled HTTPS endpoint for HR callbacks.

From the repository root, initialize dependencies, build the client and prepare a fresh local install. Run server commands as the web-server owner when file permissions require it.

```sh
git submodule update --init 3rdparty
npm ci
npm run build
php occ maintenance:install --database sqlite --admin-user admin --admin-pass 'local-test-only'
php occ app:list
php occ background:cron
```

Confirm Offboarding is enabled on the fresh install. Configure the local mail sink in Administration and run `php -f cron.php` once a minute. Create fixture users in Accounts for a leaver, successor, alternate successor, scoped manager, unrelated user, incoming owner and external recipient. Give the manager existing scoped disable authority and set them as the leaver's manager. Assign distinct primary emails. Configure an offboarding admin, ordinary and delegated groups, and a group-admin assignment. Give the successor existing files that collide with the planned mount names.

| Scenario | Steps and expected outcome |
|---|---|
| Schedule and amend | As scoped manager, schedule tomorrow's cutoff. Check Accounts, My offboarding, notifications and captured email. Change the successor, then cancel. Prior successor URLs and mounts stop working, cancellation leaves login working, and unrelated and out-of-scope managers cannot view or mutate the plan. Repeat with the team-lead-only path disabled. |
| Privacy and preview | Create work and personal trees with nested marks, historical versions, deleted descendants, notes and preview-derived shares. Browse as successor via Files, desktop, mobile and DAV. Read eligible entries, attempt writes, and share a current eligible item. Mark, rename and move a private tree. Reuse an old path with a new folder. Check preview listings, direct URLs, prior derived shares, public/embedded entry points and Files sidebar. The original marked contents stay private, independent grants follow existing rules and only the leaver can download the private ZIP with correct paths. |
| Cutoff and recovery | Create ordinary and protected group privileges, retained incoming access, outgoing user/group/mail/public and federated shares, device registration and multiple login types. Schedule today and run cron. Inject a failure after an item effect in the test fixture and retry using `php occ offboarding:plan:retry PLAN_ID`. Check step order, original public URL and remote recipients, no duplicate transfer, absence starting at cutoff, revoked login credentials, wipe acknowledgement, owner-consent action, protected-grant skips, private data gone from live/trash/versions, and a downloadable PDF with totals and retry history. Repeat with successor disabled before freeze and during a controlled cutoff. |
| Connector | In delegated settings create a connector, approve a controlled receiver and validate sample mappings. Use the signed commands below to submit and poll. Replay, amend, cancel, rotate and pause. Try ambiguous/absent primary email, a second connector and a receiver returning 503 then 200. Check original receipt, no duplicate effects, latest-500 view, redaction and retry timing. |
| Acceptance measurements | Time eligible team leads scheduling without coaching (SC-001). Compare persisted due and actual start instants on an available instance, including immediate plans (SC-002). Compare fixture inventories and original grants, recovery counts and delivery receipts (SC-003–005). |

Use the issued test secret and connector ID. For both calls set the origin and application prefix to match your installation.

```sh
origin=https://nextcloud.example.test
base=/index.php/apps/offboarding/api/v1/connectors/CONNECTOR_ID
read -rs hr_secret
body='{"eventId":"test-1","action":"create","employeeEmail":"leaver@example.test","successorEmail":"successor@example.test","lastWorkingDay":"2099-01-01"}'
hr_request() {
    local method="$1" path="$2" payload="$3" stamp digest sig
    stamp=$(date +%s)
    digest=$(printf '%s' "$payload" | openssl dgst -sha256 -r | cut -d' ' -f1)
    sig=$(printf '%s\n%s\n%s\n%s' "$method" "$path" "$stamp" "$digest" |
        openssl dgst -sha256 -hmac "$hr_secret" -r | cut -d' ' -f1)
    curl -sS -X "$method" -H "X-Offboarding-Timestamp: $stamp" \
        -H "X-Offboarding-Signature: $sig" -H 'Content-Type: application/json' \
        --data-binary "$payload" "$origin$path"
}
hr_request POST "$base/events" "$body"
hr_request POST "$base/events" "$body"
hr_request GET "$base/events/test-1" ''
unset hr_secret
```

See the [HR contract](contracts/hr-v1.md) for expected outcomes and status fields.

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/offboarding/tests
npm run test
npm run playwright
bash build/autoloaderchecker.sh
```

Extend PHPUnit coverage in the affected owning apps. Include simultaneous create/update/cancel/cutoff, lease interruption after an external effect, historical path reuse, stale grants, partial backend failures, signed request skew, connector impersonation, callback destination revalidation and telemetry opt-in. Run browser tests against the configured Playwright development instance and verify client-facing changes on a live server.

## Implementation checks

A disposable Nextcloud 36 instance with SQLite passed authenticated scheduling, reassignment, stale revision rejection and cancellation. The former successor lost access after reassignment. A live private folder export preserved its relative paths, and the successor received an aggregate count while the ZIP route returned 404 for that account.

On the same instance, signed HR submissions passed identical replay, conflicting replay rejection, polling, pause, rotation and cancellation. An explicitly approved private HTTPS receiver returned 503 and then 204. The retry carried the original destination, payload and sequence. The PHP test suite also ran against a fresh PostgreSQL install.

SC-001–005 still require the complete acceptance fixtures. In particular, the Files and DAV preview, historical privacy and share continuity, cutoff execution and recovery, reports and telemetry require further implementation before those scenarios can be measured.
