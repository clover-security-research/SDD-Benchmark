# Git Sync Validation Quickstart

Run from the repository root after implementation. The feature requires a configured Plane development instance and reachable test GitHub and GitLab repositories. Use disposable provider credentials and workspaces. Include a self-managed GitLab test host with a custom port and trusted CA, and a GHES instance with a registered App for full provider coverage.

```sh
./setup.sh
docker compose -f docker-compose-local.yml up -d
pnpm dev
```

Before starting the app, configure the shared GitHub App and personal OAuth settings for the test instance. Enable Git Sync on the Cloud test workspace or use a self-managed 1.16 configuration. Set provider callback and webhook destinations to the endpoints shown by Plane. Prepare two projects with different state mappings, a guest who can view one private issue, and a second workspace with an overlapping issue identifier.

## Acceptance scenarios

1. **Setup and discovery.** Connect GitHub.com, GHES, GitLab.com and self-managed GitLab. For self-managed GitLab, supply the private CA in settings and check both diagnostics. Exercise automatic and manual registration. Link a repository from a personal connection to two projects. Check ownership display, pagination/refinement, revocation and repair. Time each provider setup and expect under 10 minutes with working credentials and network access.
2. **Processing and visibility.** Send branch, draft, ready, CI, merge and default-branch push events containing mixed-case identifiers, including a fork contribution with a closing keyword. Confirm workspace isolation, guest visibility, commit cap, matched actor or bot attribution, and source-linked activity. Confirm cycle reporting and configured close behavior. Send a late open and replay a merge concurrently. Expect terminal state and one transition, activity and notification. Unlink one project and confirm retained history and future delivery to the other.
3. **Review summary.** Open a review referencing shareable and restricted items. Edit references, change a state, remove the last shareable reference and check the same provider comment each time. Send overlapping updates inside five seconds. Expect coalescing and no restricted disclosure, including for ambiguous publishing contexts and disabled summaries.
4. **Editor actions and API.** Select a repo from an editable item, create its branch, push a change and open a draft. Confirm the provider base branch and identifier, then retry both actions. Confirm a collision leaves existing refs intact. With admin and guest tokens, exercise the public endpoints and verify parity with app scope and API token permissions.
5. **Migration, logs and rollout.** Seed legacy workspace integration, repository sync and issue/comment associations. Open Git Sync settings twice and verify equal counts and history. Repeat against the rollout inventory of 214 workspaces with before/after association counts. Check legacy read-only behavior, Cloud eligibility and self-managed default. Cause a provider permission failure, inspect the sanitized diagnostics as a scoped admin, restore provider access and replay. Verify outcome and retention behavior.
6. **Timing and reporting.** Measure ingress acknowledgment and provider-event-to-panel latency under representative beta traffic. Check one-second acknowledgment, p50 below five seconds and p95 below thirty. Exercise the per-connection rate ceiling and verify aggregate reporting against known event and link counts.

Use the [interface contract](contracts/interfaces.md) for route and permission checks and the [data model](data-model.md) for replay, retention and migration invariants.

## Automated checks

```sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/contract
pnpm check
pnpm --filter=@plane/i18n sync:check
```

Expect unit coverage of parsing, provider boundaries, ordering, attribution, state guards, redaction, and retry reconciliation. Expect API contracts to cover tenant isolation, visibility, roles, webhook admission and replay scope. Use Django migration generation and the repository migration lockfile check when validating the implemented schema.
