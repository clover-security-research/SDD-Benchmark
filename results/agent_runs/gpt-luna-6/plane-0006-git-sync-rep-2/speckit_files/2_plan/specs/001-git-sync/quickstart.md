# Git Sync Quickstart Validation

This guide validates the end-to-end behaviors after implementation. It does not define implementation details; see [data-model.md](data-model.md) and [contracts](contracts/) for those.

## Prerequisites

- A local Plane checkout with dependencies installed and the API environment initialized with `./setup.sh`.
- A running local Plane stack (`pnpm dev` plus the API stack from `docker-compose-local.yml`) or a test stack using `docker-compose-test.yml`.
- Test GitHub and GitLab organizations or provider fixtures. For self-managed connection coverage, use a disposable HTTPS test instance with a test CA bundle.
- A workspace with an admin, a project admin, a regular member, and a restricted guest; two projects in that workspace; at least one editable work item in each project.
- Provider webhook credentials configured for the disposable/test provider app. Never use production credentials in local validation.

## Automated validation

From the repository root, run the backend unit and contract tests for the Git Sync models, permissions, adapters, webhooks and endpoints (the implementation adds these under `apps/api/plane/tests/unit/` and `apps/api/plane/tests/contract/`):

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/unit plane/tests/contract
```

Run frontend and shared type checks for changed packages:

```bash
pnpm turbo run check:types --filter=web --filter=@plane/types
pnpm turbo run check:lint --filter=web --filter=@plane/types
```

Run the repository migration check or generate migrations using the commands in the root `AGENTS.md`; confirm `apps/api/migrations_lockfile.txt` is updated with model migrations.

## Scenario 1: Connect and link one repository to two projects

1. As a workspace admin, add a GitHub.com workspace connection and test it. Repeat with a self-managed provider and a CA bundle.
2. Confirm success/failure checks expose outcome, elapsed time, status and a response excerpt no longer than 2 KB. Confirm diagnostics do not contain the supplied token or webhook secret.
3. As project admin for Project A, select a repository through that connection and link it. Repeat for Project B using the same repository.
4. Confirm the repository appears on both projects, while the credential is never returned by connection list/detail APIs.
5. Unlink Project A and verify existing Development history remains while future events affect Project B only.

**Expected**: A repository has one canonical provider identity and separate active links per project. Link creation fails clearly if the selected connection cannot access that repository.

## Scenario 2: Process events, references and panel visibility

1. Create a branch containing a work-item identifier, open a PR/MR with that identifier in its title or body, then push a commit with a second identifier to the default branch.
2. Include mixed-case and repeated identifiers plus an identifier for a work item in the other project.
3. Deliver the provider webhooks and wait for processing. Repeat a delivery with the same provider delivery ID.
4. Open both work items' Development panels; follow each provider link and verify PR/MR author, state, CI status, branch and recent commit data. Verify drafts are hidden by default and appear with `include_drafts=true`.
5. Sign in as a restricted guest who cannot see one work item and request its development endpoint directly.

**Expected**: Valid identifiers resolve case-insensitively across the workspace; duplicates do not duplicate references or records; cross-project activity reaches all linked projects; the delivery is reflected within 30 seconds; the restricted item API denies access even when called directly.

## Scenario 3: Verify state automation and attribution

1. Configure different event-to-state mappings for the two projects linked to the repository.
2. Trigger branch-created, PR/MR-opened, ready, merged, and closed-unmerged events. Leave one event unmapped.
3. Merge a PR/MR containing a closing keyword and push a closing-keyword commit to the repository's default branch. Push another closing-keyword commit to a non-default branch.
4. Repeat and reorder deliveries, then manually complete one item before replaying an older event.
5. Repeat once with an author matched to a personal Git connection, once with a member email match, and once with no matching member.

**Expected**: Only configured events transition state. Closing keywords apply at merge/default-branch push as specified. Completed items never move backwards. Activity and notifications credit the personal identity match first, then email match, then the workspace Git Sync bot. Replays create no duplicate transition.

## Scenario 4: Maintain the PR/MR summary comment

1. Keep the new-workspace default `summary_comments_enabled` setting enabled. Open a PR/MR referencing one item and verify a comment includes identifier, title, state, priority, assignee(s), and Plane link.
2. Add another work-item reference and update an item's state. Verify the existing provider comment changes in place.
3. Add more than ten references and verify the comment collapses the detail list. Disable the workspace setting and change another item.

**Expected**: One comment per PR/MR is updated in place, includes the required fields and becomes collapsible above ten items. Disabled comments are neither created nor updated.

## Scenario 5: Start work from Plane and inspect diagnostics

1. As a member who can edit an item, create a branch from a linked repository and open a draft PR/MR from that branch.
2. Repeat as a user without edit permission. Revoke provider permission and retry the allowed action.
3. As an authorized workspace admin, inspect successful and failed deliveries/outbound operations, then replay a failed delivery. As project admin, verify only linked-project entries are visible.
4. Verify replay is processed through the normal idempotent pipeline and secrets are redacted.

**Expected**: Branch uses the default branch and identifier/title slug; draft request title includes the identifier; unauthorized actions fail; provider permission errors are useful; replay is auditable and duplicate-safe.

## Scenario 6: Migrate a legacy workspace

1. Seed or use a workspace with legacy `GithubRepository` and `GithubRepositorySync` rows.
2. Open its Git Sync settings as an authorized workspace admin twice, then reload project repository settings.
3. Open work-item Development history and legacy integration settings.

**Expected**: Repository and project associations are available in Git Sync without duplicate links or lost history. Migration completion is recorded once, legacy settings are read-only during transition, and links without recoverable credentials are marked as needing attention.
