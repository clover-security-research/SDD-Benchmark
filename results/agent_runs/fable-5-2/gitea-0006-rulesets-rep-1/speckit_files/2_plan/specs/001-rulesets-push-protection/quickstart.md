# Quickstart: validating Rulesets & Push Protection

How to prove the feature works end to end. Shapes of requests and answers are in [contracts/](contracts/), entities in [data-model.md](data-model.md).

## Prerequisites

- Build tools from `docs/build-setup.md`, Git with Git LFS.
- `make build` succeeds on the feature branch.
- For manual runs: a local instance (`make watch` or `./gitea web`) with an admin `admin`, an organization `acme` owned by `owner1`, repositories `acme/api`, `acme/web`, `acme/sandbox-demo`, a contributor `dev1` with write access through a team, a team `release-managers`, a team `sec-reviewers` with member `rev1`. `$TOKEN_*` are access tokens of these users, `$URL` the instance URL.

## Automated checks

```bash
make fmt
make lint-go lint-js lint-templates
make generate-swagger && make swagger-validate
make test-migration

# unit
go test ./modules/secretscan/ ./models/ruleset/ ./services/ruleset/...
go test -run '^TestVerifyCommitSignerForRuleset$' ./services/asymkey/

# integration
make test-integration#TestRuleset
make test-integration#TestAPIRuleset

# e2e
GITEA_TEST_E2E_FLAGS='tests/e2e/ruleset.test.ts' make test-e2e
```

Expected: everything passes; `go test ./modules/secretscan/` includes one sample per built-in pattern (SC-003).

## Manual scenarios

### 1. Organization policy (User Story 1)

```bash
curl -X POST "$URL/api/v1/orgs/acme/rulesets" -H "Authorization: token $TOKEN_OWNER1" -H 'Content-Type: application/json' -d '{
  "name": "production-branches", "enforcement": "active", "target": "branch",
  "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH", "release/*"]},
                 "repository_name": {"include": ["~ALL"], "exclude": ["sandbox-*"]}},
  "rules": [{"type": "pull_request", "parameters": {"required_approving_review_count": 1}},
            {"type": "non_fast_forward"}, {"type": "deletion"}]}'
```

Expected:

- As `dev1`, `git push origin main` to `acme/api` is rejected with the output in [contracts/git-push.md](contracts/git-push.md); the same push to `acme/sandbox-demo` is accepted.
- `git push -f` and `git push origin :release/1.0` are rejected; so are deleting `release/1.0` from the branches page and `DELETE /api/v1/repos/acme/api/branches/release%2F1.0`.
- Merging a pull request with one approval into `main` succeeds.
- `acme/api` → Settings → Rulesets shows the ruleset as inherited with no edit, disable or delete control, also for a repository admin.
- Switching the ruleset to `evaluate` lets the direct push through and Rule Insights shows it as `evaluate-fail`.

### 2. Push protection (User Story 2)

Add `{"type": "push_protection"}` to the ruleset, then as `dev1` commit a line with a sample cloud access key to `deploy/env.sh` in a pull request branch and merge it, or push it to a branch the ruleset targets.

Expected:

- Rejected; output names ruleset, rule, secret type, `deploy/env.sh`, the line and a blocked push link, and does not contain the key.
- The link shows type, file, line, commit and a masked preview to `dev1`; another contributor gets 404.
- A commit that removes that line from a branch that already had it is accepted.
- Searching the instance log, the database and the sent mail for the sample key finds nothing (SC-005).

### 3. Bypass list and Actions (User Story 3)

Add `release-managers`, a deploy key of `acme/api` and Gitea Actions to the bypass list.

Expected:

- A member of `release-managers` pushes directly to `main`; Insights shows `bypassed` with the team entry.
- A release workflow that is on `main` pushes to `main` with its automatic token: accepted, `bypassed` with Gitea Actions and the run.
- The same workflow added by `dev1` on a new branch and pushing to `main`: rejected like `dev1`'s own push.
- A bypass-list user without write access is still refused.

### 4. Bypass request (User Story 4)

Add `sec-reviewers` as bypass reviewers. As `dev1` repeat the blocked push with a fixture file and `-o ruleset.bypass-reason="test fixture"`.

Expected:

- Output announces request `#N`; `rev1` gets a notification and a mail without any part of the value.
- `rev1` approves at `/-/bypass-requests/N`; `dev1` is notified.
- `dev1` amends the commit and pushes again: accepted, Insights shows `bypassed (request #N)`.
- A push by `dev1` that also adds a second, different secret is rejected for that secret.
- The same content pushed by another user, to another branch, or after 24 hours is rejected.
- `dev1`, when a member of `sec-reviewers`, cannot decide the request.

### 5. Rule Insights (User Story 5)

Expected:

- `/acme/api/rulesets/insights` lists the evaluations above with time, actor, ref, commits, ruleset and outcome, filterable by ruleset, actor, outcome and branch.
- A reader who is not involved sees that push protection failed but no file, line or preview.
- An organization member without access to a private repository sees none of its entries at `/org/acme/rulesets/insights`, and the total does not count them.

### 6. Verified signatures (User Story 6)

Add `{"type": "required_signatures"}` to a ruleset on `release/*`.

Expected: unsigned commit rejected; commit signed with `dev1`'s registered key and `dev1`'s noreply address as committer accepted; commit signed with `dev1`'s key and another user's address rejected with a message naming `dev1`; web edit accepted when instance signing is configured.

### 7. External checks (User Story 7)

Run a small HTTP service that answers `{"state":"success"}`, register it as `policy-gate` on `acme/api` (see [contracts/rest-api.md](contracts/rest-api.md)), allow its host in `[webhook] ALLOWED_HOST_LIST` if it is local, and require it in a repository ruleset.

Expected:

- Updating a pull request head sends a signed request as in [contracts/external-check-protocol.md](contracts/external-check-protocol.md); status `ruleset/policy-gate` turns successful and the merge is allowed.
- When the service answers `failure`, `500` or nothing, the merge is rejected.
- A check URL of `http://169.254.169.254/` or a redirect to it is refused with "destination not allowed"; the service at that address sees no request.
- `POST /api/v1/repos/acme/api/statuses/<sha>` with context `ruleset/policy-gate` answers 422.
- The secret is not shown on any page or API answer after saving.

### 8. Operator switches

Set `[rulesets] ENABLED = false` and restart.

Expected: the pushes of scenario 1 are accepted, ruleset pages and endpoints answer 404, and after switching back the rulesets and Insights history are still there.
