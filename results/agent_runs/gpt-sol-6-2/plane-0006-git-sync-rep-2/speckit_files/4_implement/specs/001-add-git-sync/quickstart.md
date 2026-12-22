# Git Sync validation quickstart

Run after implementation in a disposable Plane environment. Provider fixtures need seeded workspaces, normal and restricted projects, an editable work item, two projects sharing a repository, role-specific accounts, and a legacy GitHub workspace. For live verification, use authorized test repositories and a reachable private GitLab with a test CA, plus GitHub.com, GHES and GitLab.com credentials. The configured Plane webhook URL must be reachable by those providers.

```bash
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
pnpm check
```

Use the local services in `docker-compose-local.yml` and `pnpm dev` for interactive tests. Enable the test workspace using the Cloud gate or use self-managed defaults. See the [interface contracts](contracts/git-sync.md) for endpoint shapes and the [data model](data-model.md) for durable outcomes.

| Scenario | Actions and expected result |
|---|---|
| Setup and browsing | Test each provider path and record time to a working connection (under ten minutes each). Verify independent test results, private CA support, one-time secrets, manual hook fallback and owner/status metadata. Link one repository to WEB and API. Exercise a multi-page search and the 5,000-result cap. Verify that pagination and redirects cannot leave the approved destination policy. |
| Development and automation | Deliver branch, fork PR/MR, draft readiness, CI, default-branch push and closing events, including references across both linked projects and one unlinked project. Verify correct artifacts, 20-commit order, actor and at most one mapped state transition per item/event. Check a Completed item stays Completed. Repeat with an authorized guest and a restricted item. |
| Reliability and operations | Reject a delivery with invalid authentication. Deliver a duplicate and a delayed event, interrupt a worker after acceptance, and replay a failed delivery from the workspace log within retention. Verify durable recovery, no duplicate activity/notifications, no rollback of newer state and project-scoped logs. Under test load measure acknowledgements within 1 second and panel latency median below 5 seconds and p95 below 30 seconds. Simulate throttling and verify provider timing plus the connection request limit. |
| Summaries | Approve an item for the repository audience, then open a PR/MR referencing it and a restricted item. Check six approved fields and absence of restricted details, including on a fork. Edit references and item state within five seconds and verify a single comment update. Remove the final reference, then disable summaries and check that further updates stop. |
| Branch and draft | Create `web-123-fix-login-redirect` from the default branch, push a change and open a draft targeting the default branch. Verify the identifier in the title and test ambiguity, duplicate branch name and revoked writes. Record first-attempt completion for design-partner testing against the 90% target. |
| Migration and public API | Open migrated settings twice and compare legacy source totals, links and history with journal outcomes. Simulate failure and retry. Verify the legacy banner and history lookup. Exercise public Development GET and links GET/POST with eligible and ineligible credentials. Reconcile all 214 affected workspaces before retirement. |

## Working-tree validation

- Configure `GIT_SYNC_ACTIVE_KEY` and a JSON mapping of key versions to Fernet keys in `GIT_SYNC_KEYS`. Keep previous keys during credential rotation and delivery retention.
- For a GitHub.com workspace connection, authorize your profile account first or provide a GitHub access token that can verify ownership of the installation. Organization ownership verification requires access to organization membership. Plane uses the verification token only during setup.
- The Web and Admin production builds and `pnpm check` passed.

- Docker passed 42 Git Sync tests and 18 existing deploy-board contract tests. Provider calls used fixtures and mocks.
- The broader parallel run passed 1,729 tests. Two authentication throttle tests returned early rate-limit responses under parallel execution. Both passed when run serially. The deploy-board contract file ran serially because it generates a random parameter ID at collection time.
- All Git Sync migrations applied to the isolated PostgreSQL database. Django reported no model drift.
- Locale synchronization passed for all 22 locales after translating the Git Sync interface.
- Live provider setup time, acknowledgement and panel latency, throttling, first-attempt completion, and replay against live deliveries require authorized provider fixtures and a publicly reachable callback endpoint.
- Migration reconciliation against the 214 affected workspaces requires their legacy records. The local Docker database contains only test fixtures. Use `python manage.py reconcile_git_sync` against the authorized deployment to report source counts, adopted rows and failures by workspace.
