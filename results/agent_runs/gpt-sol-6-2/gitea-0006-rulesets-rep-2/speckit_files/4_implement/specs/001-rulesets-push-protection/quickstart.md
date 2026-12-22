# Validation quickstart

Run these scenarios after implementation in a disposable Gitea instance. Use the versions declared in `go.mod` and `package.json`, Git and Git LFS, and provision SSH and a mail catcher for transport and notification checks. Use synthetic credentials and a local HTTP fixture explicitly allowed by the disposable instance's outbound policy.

```sh
make build
./gitea web --work-path "$(mktemp -d)"
```

Complete first-run setup with SQLite. Create an organization, an owner, repository admin, contributor, reviewer team and an unrelated user. Create two included repositories and an excluded sandbox. Give one repository public code read access. Clone via the advertised HTTP and SSH URLs.

1. Create an organization Evaluate ruleset targeting the default and release refs. Commit a synthetic finding, remove it in the next commit and push both at once. Check for an evaluate-fail record and successful update. Reset the fixture before repeating in Active and verify neither ref in a mixed multi-ref push moves using `git ls-remote`. Verify exclusions, nested patterns, current default branch and independent branch/tag handling.
2. Exercise Git HTTP and SSH, web edits, contents API writes, PR merge and direct branch/tag management. Verify existing protections still block independently, local policy cannot lower inherited policy, direct updates fail a PR rule, insufficient approvals fail and valid registered GPG/SSH signatures pass with signer identity distinct from commit metadata.
3. Follow the rejection link. Check anonymous and unrelated authenticated views for redaction and confirm pusher and eligible reviewer reveal permissions. Submit a reason using the web, API or push option, check mail and in-app delivery, then race approve/deny requests. Verify one wins. Amend and retry as the approved contributor. Repeat with a different branch or user to confirm scope. Exercise both expiry cutoffs using a test clock.
4. Push a release commit and tag using an automatic Actions token and check attribution. Repeat with a personal token from the same workflow and verify it receives ordinary policy evaluation.
5. Register and test an external check. Use the fixture to return pending, success, failure, malformed and oversized responses. Change the PR head and verify a stale success cannot authorize merge. Try publishing a normal status in the reserved namespace, removing/recreating the check, and directing the fixture to a disallowed origin. Verify retries, response limits, diagnostics visibility and eventual success only for the current PR run.
6. Filter repository and organization Insights by each supported field. Verify inaccessible repositories are excluded from records and totals. Advance the clock beyond retention and verify enabled audit events remain under audit policy. Repeat policy matching over a 340-repository fixture and record included and excluded outcomes.

Run the repository validation targets after implementing the feature.

```sh
make fmt
make generate-swagger
make swagger-validate
make lint-go lint-templates
make test-backend
make test-integration
make test-e2e
```

Include applicable frontend lint targets and migration tests for schema changes. Use deterministic ref, queue and notification conditions when waiting in automated tests. For rollout measurements, time blocked-push diagnosis with design partners, sample Active policy adoption 90 days after general availability and measure seven-day corrected versus bypassed resolutions as described in the [research decisions](research.md).

## Implementation validation

- The introduced-commit test confirmed that the scanner sees a synthetic match in an intermediate commit even when the final commit removes it. It also confirmed that binary and oversized destination blobs are skipped and that a repository's diff attributes cannot suppress scanning a text blob.
- SQLite acceptance test `TestRepositoryRulesetEvaluateAndEnforce` passed. It exercised API creation, switching from Evaluate to Active, vetoing branch creation, honoring an excluded branch, and filtering Insights.
- Focused tests passed for organization enforcement across 340 synthetic repositories, including exclusions and a local Evaluate policy layered under an inherited Active policy, annotated tag publication after evaluation, SQLite evaluation history after policy deletion, and signed external-check delivery through a same-origin redirect.
- Git HTTP rejected both refs in a multi-ref push containing a synthetic match in an intermediate commit. The blocked-push API redacted the match for anonymous readers and revealed it to the authenticated pusher. The rejected HTTP push took 416 ms and the accepted corrected retry took 1.32 s in this local fixture. The SSH deploy-key test confirmed that the active ruleset blocked branch creation before the ref moved and accepted a retry after the repository administrator added the deploy key as a bypass actor.
- The repository ruleset settings and Insights pages rendered in HTTP smoke tests. The repository-settings Playwright test passed in Chromium and Firefox, and in WebKit with the CI timeout multiplier.
- Focused bypass tests passed for duplicate submission, reviewer authorization, first decision, a rewritten retry, and approval expiry. A personal token received ordinary policy evaluation, and an automatic Actions token received the configured bypass. External checks authorized only the successful run for the current generation and registration.
- The ruleset acceptance test passed on SQLite, PostgreSQL, SQL Server and MySQL. PostgreSQL and SQL Server used local fixture storage, and MySQL used Bleve for the fixture issue indexer.
- The build and migration test suite passed. A separate SQLite upgrade smoke test advanced schema version 370 to 375, restored the notification fields, and confirmed the ruleset tables started empty.
- The Swagger 2.0 specification validated after regeneration. The OpenAPI 3.0 specification was regenerated from it.
- Production rollout measurements depend on a deployed instance and design-partner participation. Collect the diagnosis time during design-partner trials, Active ruleset adoption 90 days after general availability, and the first corrected or bypassed retries within seven days of blocked branch pushes.
