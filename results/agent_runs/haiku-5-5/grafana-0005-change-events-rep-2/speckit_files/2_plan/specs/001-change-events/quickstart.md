# Quickstart: Validate Change Events

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [ingest](./contracts/ingest.md), [sources API](./contracts/sources-api.md), [provisioning](./contracts/provisioning.md)

This guide runs the feature end to end on a local Grafana. It proves the user stories without repeating the contracts. Use the linked contracts for exact status codes and field names.

## Prerequisites

- Repository checkout at the feature branch or working tree, with dependencies installed (`pnpm install --frozen-lockfile`).
- Go toolchain matching `go.mod`, and GCC for SQLite.
- Node matching `.nvmrc` (run `pnpm` through a login shell, as AGENTS.md describes).
- Feature toggle on for local runs: `[feature_toggles] enable = changeEvents` in `conf/custom.ini`.
- For the enrichment scenario only: a GitHub token with read access to a public repository, and an allowlist entry if you use a self-managed host.

## 1. Start Grafana with the feature on

```bash
make run                       # backend with hot reload, localhost:3000 (admin/admin)
pnpm start                     # frontend dev server, in another terminal
```

Check that the toggle is on. With it off, `GET /api/change-sources` must return `404` (spec Assumptions).

## 2. Connect a GitHub source with no scripts (US1)

1. Sign in as an Org Admin. Open Connections, then Change sources, then New source.
2. Choose type **GitHub**, name it `payments-ci`, save.
3. Confirm the ingest URL and signing secret are shown with copy buttons and GitHub instructions.
4. Choose **Send test event**. Confirm the result shows `202` and the event appears on the Changes drawer.

Expected: the source is listed as active. The test event is visible in the drawer. See [ingest.md](./contracts/ingest.md) for the signature header.

## 3. Deliver a signed event (US1, scenarios 3 and 4)

Send a GitHub-format delivery with a valid `X-Hub-Signature-256`, and a second one with a bad signature. Compute the signature over the exact body you send.

Expected:
- Valid delivery returns `202`. The event appears on a dashboard with the Changes annotation within 5 seconds.
- Bad signature returns `401`. Nothing is stored.

## 4. See changes on a dashboard (US2)

1. Create a dashboard with a `service` variable set to `payments-api`, and add the built-in **Changes** annotation.
2. Send a `deploy.started` event labelled `service=payments-api` and another labelled `service=checkout`.
3. Set the time range to cover both.

Expected: only the `payments-api` marker is shown. A viewer-only user sees the same marker and can open the drawer (FR-043).

## 5. Read event detail and troubleshoot (US3, US4)

1. Open the event from step 4 and confirm the message, labels, source name, received time, and **View raw delivery** (pretty-printed exact body).
2. Choose **Copy as curl**. Confirm the command contains the ingest URL and a `<SIGNING_SECRET>` placeholder, never the secret.
3. Sign in as a Viewer and open the same event. Confirm raw delivery is visible and no secret, token or credential is shown.

## 6. Argo CD credential (US4 scenario 2, FR-015)

1. Create an **Argo CD** source.
2. As a source reader, copy the credential URL from the setup screen or the secrets reveal.
3. As a Viewer, confirm the credential is not visible anywhere, including in event detail and in "Copy as curl" (which must be hidden for Argo CD sources).
4. Send an Argo CD-format body to the credential URL. Confirm `202`. Send the same body to the source UID URL. Confirm `401`.

## 7. Quiet during deploys (US5)

1. Enable **Quiet during deploys** on a source with the window at 15 minutes, and labels `service=payments-api`, `env=prod`.
2. Send `deploy.started` with `deployment_id=d-42`.
3. Open the Silences page. Confirm a silence matches the labels, has the comment `Created by change source payments-ci for deployment d-42`, and links to the event.
4. Send `deploy.finished` with `deployment_id=d-42`. Confirm the silence now ends at that moment.

Repeat step 2 with a second `deploy.started` ten minutes later and confirm the window ends 15 minutes after the second event, not the first (US5, scenario 2). Automated checks use synthetic time, see step 10.

## 8. Fan-out to other orgs (US6)

1. Create a source with "Also post to" listing two other orgs where you are Org Admin.
2. Send one event. Confirm it is stored in all three orgs with identical labels.
3. In an org you do not administer, try to save the same source with that org in "Also post to". Confirm the save is refused.

## 9. Disable, delete and restore (US7, US8)

1. Disable the source. Send a delivery. Confirm `410 Gone` and no event stored.
2. Delete the source. Send a delivery. Confirm `202` and that the event is processed.
3. Restore the source. Confirm the event from step 2 is in the timeline.
4. Rotate the signing secret. Confirm a delivery signed with the previous secret is accepted within 24 hours and rejected after.

## 10. Automated checks

Backend (time-dependent behavior uses `testing/synctest`; see plan.md Technical Context):

```bash
go test -run TestChangeEvents ./pkg/services/changeevents/...
go test -run TestChangeEvents ./pkg/api/ -count=1
make test-go-unit
```

Integration and migrations (SQL matrix):

```bash
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres
make test-go-integration
```

Frontend:

```bash
pnpm exec jest --no-watch public/app/features/changeEvents
pnpm e2e:playwright e2e/changeEvents/source-setup.spec.ts
pnpm e2e:playwright e2e/changeEvents/dashboard-changes.spec.ts
pnpm typecheck
pnpm lint
```

Generated artifacts, after the matching changes:

```bash
make gen-feature-toggles       # after editing the toggle registry
make gen-go                    # after changing service wiring
make gen-cue                   # only if dashboard annotation schema types change
make swagger-gen               # after adding HTTP routes
```

## 11. Expected outcomes checklist

- [ ] Source creation shows ingest URL and secret once, with GitHub instructions (US1)
- [ ] Valid delivery returns `202` and is visible within 5 s; invalid returns `401` and stores nothing (SC-002)
- [ ] Changes marker filters by `service` and shows unlabelled events on every service (US2, FR-009)
- [ ] Viewer sees markers and the drawer, no secrets (SC-007)
- [ ] Raw delivery and Copy as curl never show the signing secret (US4)
- [ ] Argo CD credential is hidden from annotation readers (FR-015)
- [ ] Quiet during deploys creates, extends and expires the silence as specified (US5)
- [ ] Fan-out writes identical events to all target orgs (SC-009)
- [ ] Disabled source returns `410`; deleted source still accepts deliveries; restore brings the timeline back (SC-005, SC-006)
- [ ] Enrichment result or error is shown in the event detail, and no token reaches a non-allowlisted host (FR-031, FR-032)
- [ ] Toggle off: ingest returns `404`, management routes are hidden, no silences are created
