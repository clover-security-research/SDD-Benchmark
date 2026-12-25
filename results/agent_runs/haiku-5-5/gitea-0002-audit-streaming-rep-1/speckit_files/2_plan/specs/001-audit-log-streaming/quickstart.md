# Quickstart: Audit Log & Compliance Streaming

**Feature**: `001-audit-log-streaming` | **Date**: 2026-12-24

A validation guide for the feature, not an implementation guide. It shows how to run Gitea with compliance on, which scenarios prove each user story, and what to expect. Data shapes are in [contracts/event-record.md](contracts/event-record.md), [contracts/stream-delivery.md](contracts/stream-delivery.md) and [contracts/http-api.md](contracts/http-api.md). Design rationale is in [research.md](research.md) and [data-model.md](data-model.md).

## Prerequisites

- A development build from this branch. Run `make help` to list build and test targets.
- A test receiver you control, reachable over TLS. For HTTPS, any endpoint that accepts POST and returns 200 works. For syslog, a TLS listener that accepts RFC 6587 frames.
- An instance secret key, which is needed to encrypt stored credentials.

## Setup

1. Enable compliance recording in `app.ini`:
   ```ini
   [audit]
   RECORD_OUTPUT = database
   COMPLIANCE_ENABLED = true
   ```
2. Start Gitea. Migrations run on start. Check that the migration version increased past 369.
3. Create a site admin and an org admin, and one organization with a repository.

## Scenario 1: Every privileged action is recorded once (US1, SC-001)

1. As the site admin, create a secret, add a member, change a repository's visibility, and create a token.
2. Open Admin → Audit and filter by the actor and by a time range.

**Expected**: Each action appears exactly once, with actor, action, target, time, IP address and origin. Changing a setting shows old and new values in `metadata`.

**Also check**: Page through results. No event appears on two pages.

## Scenario 2: Export is a stream of records (US1 scenario 4, SC-009)

1. Export the filtered results from the admin page, or call `GET /api/v1/admin/audit/events/export`.

**Expected**: The response is `application/x-ndjson`, one JSON object per line. Each object has the same fields and values as the on-screen results, including `id`.

## Scenario 3: Secrets never appear (US5, SC-002)

1. Using known test values, create a token, deploy key and secret, change a password, and submit a request body with an `authorization` value.
2. Also use a mirror with a remote URL that includes `user:pass@`.
3. Search the query results, the export, the stream payloads and the database for those values.

**Expected**: No match in any of them. Redacted fields show `***`. The URL shows no user information.

## Scenario 4: Stream reaches the SIEM in order, even after an outage (US2, SC-003, SC-004)

1. Configure the site destination with an HTTPS address and a credential.
2. Perform three privileged actions. Check the receiver within 60 seconds.
3. Stop the receiver. Perform five more actions.
4. Check the admin status: undelivered count is 5 and the last error is set.
5. Restart the receiver.

**Expected**: The five events arrive with no gaps and no discarded events. Duplicates are acceptable only if each carries the same `id`. Within 5 minutes of the restart the status shows the last successful delivery.

**Also check**: Credentials are not shown again after saving. Replacing them is the only edit allowed.

## Scenario 5: Destination must be TLS and allowed (FR-023, FR-025)

1. Try to save `http://` and `syslog://` addresses, and an address on a host forbidden by the egress policy.

**Expected**: All three are rejected with a clear message, and no credential is stored.

## Scenario 6: Org admin sees only their organization (US3, SC-005)

1. Create two organizations with repository activity in each.
2. As an org admin of one, query events with the org filter, with other orgs' IDs, and with instance scope.

**Expected**: Only events where `organization_id` is the admin's org appear. Other orgs and instance scope return 403. A non-admin of the org gets 404 for the same routes.

**Also check**: The org's own destination receives only its events, and the site destination still receives all of them.

## Scenario 7: Retention and legal hold (US4, SC-007)

1. Set retention to 1 day. Create events older than that (use test time control in the integration test, not a clock change on a real instance).
2. Place a hold on one user, then run the daily cleanup.

**Expected**: Events older than the retention that are not covered by the hold are removed. Every event where that user is actor or target remains. A purge record shows the time, cutoff and removed count.

3. Lift the hold and run the cleanup again.

**Expected**: The held events that are now older than the retention are removed. The hold lift and the hold placement both appear in the record with the admin as actor.

## Scenario 8: Tamper detection (US6, SC-006)

1. Enable the hash chain (the default in compliance mode). Create events and run verification.

**Expected**: `intact` with the number of events checked.

2. Change one stored event's message in the database, then run verification.

**Expected**: The first inconsistency is reported at that event's sequence.

3. Repeat with a deleted row and with an inserted row.

**Expected**: Each is reported at the position of the first inconsistency.

4. Run retention so the oldest events are removed, then verify.

**Expected**: Verification passes for the retained events, starting at the purge boundary.

## Scenario 9: Compliance off hides every new surface (FR-038)

1. Set `COMPLIANCE_ENABLED = false` and restart.

**Expected**: The management, query, streaming, hold, verification and service-account routes return 404 in the web UI and the API. Recording behaves as before this feature.

## Scenario 10: Impersonation and failed sign-in (FR-005, FR-006)

1. As an admin, impersonate a user and perform a privileged action.
2. Enter a wrong password for an existing user.

**Expected**: The impersonated event records both the user and the admin. The failed sign-in records the name entered and no password.

## Automated checks

- Backend unit tests for redaction, hash input, RFC 5424 framing and the egress check: `go test -run '^TestName$' ./services/audit/`.
- Integration tests for retention with holds and for tamper detection against the test database (SQLite by default): `make test-backend`.
- Migration tests: `make test-migration`.
- End-to-end: `GITEA_TEST_E2E_FLAGS='<file>' make test-e2e` for the admin query and org denial paths.
- Lint and format: `make fmt`, `make lint-go`, `make lint-templates`.

## Done when

- Every scenario above passes.
- `make generate-swagger` has run after the API changes.
- The `app.example.ini` entry and the cheat-sheet change are prepared for the documentation repository.
