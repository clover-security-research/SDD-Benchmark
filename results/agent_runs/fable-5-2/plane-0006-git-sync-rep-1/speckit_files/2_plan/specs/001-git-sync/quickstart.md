# Quickstart: validating Git Sync

A run guide for proving the feature works end to end. Interfaces are in [contracts/](./contracts/), entities in [data-model.md](./data-model.md), decisions in [research.md](./research.md).

## Prerequisites

- Docker, pnpm, and uv at the version required by `apps/api/pyproject.toml`.
- `./setup.sh` run once (creates `apps/api/.env`).
- For the manual scenarios: a GitHub App and/or a GitLab instance you control, and a way for the code host to reach your Plane (`WEB_URL` must be reachable from it).

## Automated checks

```bash
# Backend: whole suite
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests

# Backend: Git Sync only
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k git_sync

# Migration lockfile matches the graph
cd apps/api && uv run python manage.py makemigrations --check --dry-run

# Frontend: format, lint, types
pnpm check

# Frontend unit tests where a runner exists
pnpm turbo run test --filter=@plane/services --filter=@plane/blocks

# Locale keys in sync
pnpm --filter=@plane/i18n sync:check

# Teardown
docker compose -f docker-compose-test.yml down -v
```

No test contacts a real code host: provider calls are served by fakes at the HTTP-client seam, and destination-policy tests stub name resolution.

### What the automated suite must demonstrate

| Area | Expected outcome | Spec |
|---|---|---|
| Destination policy | Loopback, link-local, metadata, Plane's own hosts and services refused with no request sent, including when the host is instance-approved, after a redirect, and on a "next page" link; private host accepted only when approved and `IS_SELF_MANAGED`; refused when `IS_SELF_MANAGED=False` | FR-003, US1-4/5 |
| Credential scope | No credential header on a cross-origin redirect or paging link; base-URL change without credentials refused | FR-004, FR-005 |
| Secret handling | After seeding known secret values, none appear in any API response, log entry, stored payload, captured application log or raised error; webhook secret returned only by create and rotate | FR-007, FR-046, SC-006 |
| Role gates | Each endpoint in `contracts/app-api.md` refused for each role below the one listed; cross-workspace and cross-project ids return 404 | FR-001, FR-016, US2-4/5 |
| Personal connections | Non-owners (including workspace admins) cannot browse, link through, test or edit; state is single-use, expires, and is bound to user and workspace | FR-013, FR-014 |
| Installation binding | Callback with only an installation id, with another user's session, with a reused state, or for an installation the user does not control → nothing attached | FR-008 |
| Link creation | Repository not reachable through the connection refused; client-supplied repository fields ignored; app and public API give identical results | FR-017, FR-020 |
| Inbound auth | Unknown address and bad secret produce byte-identical responses; nothing stored before authentication; oversize → 413; duplicates stored once | FR-022, FR-024 |
| Isolation | Delivery on connection A naming a repository linked only through connection B (same or other workspace) changes nothing; two workspaces linking one repository see only their own activity | FR-023, FR-025, SC-007 |
| Reference scope | Mention of an item in an unlinked project: no reference, no state change, absent from the comment | FR-027, US2-3 |
| Attribution | Forged commit author/committer never credited; unmatched or non-member actor → bot with login as text | FR-033, FR-034, SC-004 |
| Automation | Completed items never reopened; out-of-order merged/opened ends correct; 10 re-deliveries and 10 replays produce one transition, one activity, one notification | FR-037, SC-005 |
| Public repositories | Pre-merge events from non-members change nothing; merge applies | FR-038 |
| Summary comment | One comment per PR under concurrent updates; public/unknown visibility shows identifier and link only unless opted in; hostile titles (mentions, links, images, HTML, GitLab quick actions, newlines) render inert | FR-039 – FR-041, SC-008, SC-009 |
| Development panel | Restricted guest gets 404 for items they did not create, in app and public API; links point only at the connection's host | FR-028, FR-029 |
| Actions | Guest / non-editor refused; link from another project refused; branch names for hostile titles are valid and bounded; requester recorded | FR-043, FR-044 |
| Sync log | Project admin sees only own project's entries, without payloads; replay recorded with the admin | FR-047, FR-048 |
| Lifecycle | Owner leaves or is deactivated → credentials wiped, links stop; last link removed → bot can no longer act in that project; state deleted → mapping flagged | FR-015, FR-036 |
| Retention | Entries and payloads older than 30 days deleted; orphaned repository activity deleted after 90 days | FR-045, FR-054 |
| Legacy conversion | Every legacy association becomes a link; second run changes nothing; non-admin load triggers nothing; connection is `needs_reauthorization` | FR-052 |
| Feature switch | Off → every endpoint 404, inbound acknowledged and discarded | FR-049 |

## Manual end-to-end scenarios

Start the stack:

```bash
docker compose -f docker-compose-local.yml up -d   # API on :8000, worker, beat, Postgres, Redis, RabbitMQ
pnpm dev                                          # web :3000, admin :3001
```

### 1. Instance setup (instance admin, admin app → Git Sync)

1. Enter the GitHub App details and the GitLab authorization application.
2. Reload the page: secret fields show "set", not the value.
3. If your code host is on a private network, add its `host[:port]` to the approved hosts. No restart.

### 2. Connect and test (workspace admin) — US1

1. Workspace settings → Git Sync → *Add connection* → self-managed GitLab; enter base URL and token; *Test connection*.
   **Expect**: per-call status, elapsed time and a text excerpt with no token in it.
2. Save. **Expect**: inbound address and webhook secret shown once; reopening the connection never shows them again.
3. Try base URLs `http://127.0.0.1`, `http://169.254.169.254`, your Plane's own URL, and an unapproved private host. **Expect**: each refused with a clear message.
4. Edit the base URL without re-entering the token. **Expect**: refused.
5. Connect github.com through *Install GitHub App*. **Expect**: connection appears for this workspace only.

### 3. Link and see activity (project admin) — US2

1. Project settings → Git Sync → *Link repository*; pick the connection and a repository.
2. Open a PR titled `Fix login redirect (WEB-123)`. **Expect**: on WEB-123's Development panel within 30 seconds, with author, state and CI status.
3. Mention an item from a project that is not linked. **Expect**: nothing appears on that item or on the PR.
4. As a project member (not admin), try to link. **Expect**: refused.

### 4. Automation — US3

1. Map *PR opened → In Review*, *PR merged → Done*.
2. Open and merge a PR referencing an item. **Expect**: two transitions, attributed to you (personal connection or attested e-mail) or to the Git Sync bot, marked as Git Sync with the PR link.
3. Re-deliver the merge event from the code host and replay it from the log. **Expect**: no new activity.

### 5. Summary comment — US4

1. On a private repository, open a PR referencing two items. **Expect**: one comment listing both in full.
2. Change an item's state; edit the PR title to drop the other. **Expect**: the same comment updates within a few seconds.
3. On a public repository. **Expect**: identifier and link only, until a project admin opts in after the warning.
4. Give an item the title `@everyone [x](http://evil.example) /close`. **Expect**: literal text in the comment; no mention, link or action.

### 6. Branch and draft PR — US5

On a work item, *Create branch*, push a commit, then *Open draft PR*. **Expect**: `web-123-…` branch from the default branch; draft PR with the identifier in its title; both on the panel; the log shows who requested them.

### 7. Personal connection — US6

Profile → Connections → connect; as a project admin, link a repository through it and confirm the disclosure. As another admin, try to browse that connection's repositories. **Expect**: refused.

### 8. Sync log — US7

Workspace settings → Git Sync → Log. **Expect**: inbound and outbound entries, no credentials anywhere; project admins see only their project's entries without payloads.

### 9. Legacy conversion — US8

In a workspace with legacy GitHub rows, open Git Sync settings as a workspace admin. **Expect**: links created, connection marked "needs re-authorization", old integrations page shows a read-only banner; reopening changes nothing.

## Performance spot-checks

- Inbound acknowledgement: 99% under 1 second with the worker stopped (the endpoint must not depend on processing) — SC-003.
- Event to panel: median under 5 seconds, 95th percentile under 30 seconds with the worker running — SC-002.
