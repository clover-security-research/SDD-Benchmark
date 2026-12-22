# Quickstart: Validating Rulesets & Push Protection

Validation guide for `001-rulesets-push-protection`. Contracts: [rest-api](contracts/rest-api.md),
[git-push](contracts/git-push.md), [external-check](contracts/external-check.md),
[web-ui](contracts/web-ui.md). Entities: [data-model.md](data-model.md).

## Prerequisites

- Go toolchain from `go.mod`, Node/pnpm, Git ≥ 2.34 (SSH signing), Git LFS (integration tests).
- `make build` succeeds; SQLite default is enough.
- `custom/conf/app.ini` for a manual run:

```ini
[rulesets]
ENABLED = true
BUILTIN_SECRET_PATTERNS = true

[webhook]
; let external checks reach a local test service
ALLOWED_HOST_LIST = loopback
```

## Automated checks

```bash
make fmt && make lint-go && make lint-js && make lint-templates
make generate-swagger && make swagger-check
go test ./modules/secretscan/ ./models/ruleset/ ./services/ruleset/
go test -run '^TestAddRulesetTables$' ./modelmigration/v29/
make test-integration#TestRuleset           # all ruleset integration tests (prefix)
GITEA_TEST_E2E_FLAGS='tests/e2e/ruleset.test.ts' make test-e2e
make test-migration
```

Expected: all pass; secretscan corpus test proves every built-in pattern matches its positive sample and
not its negative sample (SC-002).

## Manual end-to-end scenarios

Run `./gitea web`, create org `acme` with repos `payments-api` and `sandbox-demo`, users `owner`
(org owner), `bob` (write via team `devs`), `carol` (team `appsec`), `rel` (team `release-managers`).
API calls use `owner`'s token unless stated (`TOKEN`, `BASE=http://localhost:3000/api/v1`).

### 1. Organization ruleset (US1)

1. `POST $BASE/orgs/acme/rulesets` with repository include `~ALL`, exclude `sandbox-*`, ref include
   `~DEFAULT_BRANCH`, rules `non_fast_forward`, `pull_request` (1 approval), no `enforcement`.
   → 201, `enforcement: "evaluate"` (FR-004).
2. As `bob`: `git push origin HEAD:main` to `payments-api` → accepted; `GET
   $BASE/repos/acme/payments-api/rulesets/evaluations?result=evaluate_fail` lists it.
3. `PATCH` the ruleset to `enforcement: "active"`. Push again → rejected; output names the ruleset and
   "Require a pull request" ([git-push](contracts/git-push.md)). Same push to `sandbox-demo` → accepted.
4. As repo admin of `payments-api`: `/acme/payments-api/settings/rules` shows the ruleset as inherited,
   with no edit/delete/enforcement controls; `PATCH $BASE/repos/acme/payments-api/rulesets/{id}` → 403.
5. Open a PR into `main`, approve as `carol` (write), merge → accepted. Add branch protection requiring
   2 approvals → merge blocked by branch protection.

### 2. Push protection (US2)

1. Add rule `push_protection` with custom pattern `ACME-[0-9A-F]{32}` to the ruleset.
2. As `bob`, commit `AWS_SECRET_ACCESS_KEY=<40-char test key>` at line 12 of `deploy/env.sh` on a branch
   targeted by the ruleset and push → rejected; output lists `AWS secret access key`,
   `deploy/env.sh:12`, commit, redacted value, and `/rules/blocked/<uuid>` link. `git ls-remote` shows
   the ref unchanged.
3. Open the link as `bob` → finding shown with redacted value only; as an anonymous user → 404.
4. Three-commit push adding then removing the secret → still rejected. Push adding `ACME-<32 hex>` →
   rejected with type "ACME key". Binary file or > 1 MB file with the secret → accepted.
5. Search the database, API responses, emails (`[mailer] PROTOCOL = dummy` log) and git output for the
   full test secret → never present (SC-008).

### 3. Bypass request (US3)

1. Add team `appsec` as bypass reviewer. Push the secret as `bob` with
   `git push -o ruleset.bypass-reason="test fixture"` → still rejected, output says request #N created;
   `carol` gets an in-app notification and email.
2. `bob` tries `POST …/bypass-requests/N/decision` → 403. `carol` approves with a comment → 200;
   a second decision → 409.
3. `bob` rebases (`git commit --amend`) and pushes within 24 h → accepted; Insights shows
   `bypass` with `bypass_request_id: N`. Adding a different secret → rejected.
4. Another user pushing the same content, or `bob` pushing to another branch → rejected.

### 4. Bypass actors (US4)

1. Add `release-managers` (Team) and `GiteaActions` to bypass actors.
2. As `rel`: force push to `main` → accepted, Insights `bypass` with actor type `Team`.
3. A workflow on `main` triggered by a tag push that runs `git push` of a version bump to `main` with
   the automatic token → accepted (`bypass`, Gitea Actions). Same workflow on a feature branch or from a
   PR → rejected.
4. Repo ruleset with a deploy key of `payments-api` as bypass actor → pushes with that key accepted.

### 5. Verified signatures (US5)

1. Add `required_signatures`. User registers an SSH signing key; commits with their no-reply address,
   signed → accepted.
2. Commit with committer = Alice signed by Mallory's key → rejected "signature does not belong to the
   committer". Unknown committer email → rejected with "add and verify" guidance. One unsigned commit
   among signed ones → rejected naming it. Merge via UI with instance signing configured → accepted.

### 6. External checks (US6)

1. Start a stub service on `127.0.0.1:9999` returning `{"state":"failure","description":"policy"}`.
2. Add org check `policy-gate` (URL of the stub). Test connection → status and body shown.
3. Require `ruleset/policy-gate` in the ruleset; open a PR → status `ruleset/policy-gate = failure`,
   merge blocked. Stub returns `success` → push to PR head → merge allowed.
4. Change URL to `http://10.0.0.1/` with `ALLOWED_HOST_LIST = loopback` → "host not allowed by instance
   configuration". `POST $BASE/repos/acme/payments-api/statuses/<sha>` with `context: ruleset/policy-gate`
   as `bob` → 422. `GET` the check → no `secret` field.

### 7. Rule Insights (US7)

1. `/acme/payments-api/activity/rules` lists pass, fail, bypass (actor) and bypass (request); filter
   outcome `bypassed` → 2 rows.
2. `/acme/-/rules` as an org member without access to a private repo → its rows absent.
3. Run cron `delete_old_ruleset_evaluations` from the admin dashboard with `OLDER_THAN = 1s` → rows gone.

### 8. Feature switch

`[rulesets] ENABLED = false` → pushes are not evaluated, settings/Insights/API routes return 404,
data remains after re-enabling.

## Performance check (SC-007)

Push 50 commits / 5 MB of text to a branch under push protection + signatures; the pre-receive hook
adds < 2 s compared to the same push without rulesets (measure `time git push` with and without).
