# Quickstart: validating Rulesets & Push Protection

How to prove the feature works end to end once it is implemented. Interfaces are described in [contracts/](contracts/), entities in [data-model.md](data-model.md).

## Prerequisites

- Go and Node/pnpm as described in `docs/build-setup.md`; Git with LFS for integration tests.
- `make help` lists all targets.

## Build and checks

```bash
make build
make fmt
make lint-go lint-js lint-css lint-templates
make generate-swagger && make swagger-validate
make test-migration
```

Expected: no diff after `make fmt` and `make generate-swagger`, linters clean, the new migration applies on every supported database.

## Automated tests

Test names below are the ones the implementation is expected to add; run each alone while developing.

```bash
# unit
go test -run '^TestScan' ./modules/secretscan/
go test -run '^TestRuleset' ./models/ruleset/
go test -run '^TestEvaluate' ./services/ruleset/

# integration (SQLite by default)
make test-integration#TestRuleset

# e2e
GITEA_TEST_E2E_FLAGS='tests/e2e/ruleset.test.ts' make test-e2e
```

| Area | What the tests must show |
|---|---|
| `modules/secretscan` | each built-in category matches a sample and not a near miss; preview reveals at most 4 characters and none for private keys; the same value gives the same fingerprint at another path; binary and >1 MB files are skipped; a custom pattern that is pathological for backtracking engines finishes in linear time |
| `models/ruleset` | target matching incl. `~DEFAULT_BRANCH`, `~ALL`, exclude over include, repository patterns; validation limits; request decision is first-wins under two concurrent decisions |
| `services/ruleset` | every rule's pass and fail; signature matrix (unsigned, unknown key, own verified address, noreply, other account's address, instance key); Actions bypass on and off a targeted ref and for fork pull requests; exception scope (same fingerprint passes, extra fingerprint or other rule fails, other user, other branch, after 24 h); evaluation error rejects for Active and not for Evaluate |
| integration | push over HTTP and SSH, web editor, file API, merge, branch and tag create/delete through UI and API are all evaluated; ruleset and branch protection both apply; organization ruleset cannot be edited through repository endpoints; visibility of findings, bypass lists and organization Insights per viewer; `ruleset/` status context refused; external check against a local test server incl. a redirect to a disallowed host |
| e2e | create an organization ruleset from the form; blocked push page with **Request bypass**; approve as reviewer; Insights filters |

## Manual walkthrough

Start a development instance (`make watch` or the built binary) with a fresh SQLite database and create: users `owner`, `dev`, `lead`; organization `acme` owned by `owner`; repositories `acme/shop-api` and `acme/sandbox-demo`; team `reviewers` with `lead` and read access to `shop-api`; give `dev` write access.

1. **One policy, many repositories (US1)** — As `owner`, create ruleset `production-branches` under organization settings: repositories `*` except `sandbox-*`, refs `~DEFAULT_BRANCH`, rules *Block force pushes* and *Push protection*, reviewers `reviewers`, leave enforcement untouched.
   - Expected: saved as *Evaluate*; listed as *inherited* and read-only in `shop-api` settings for a repository admin who is not an owner; absent from `sandbox-demo`.
2. **Evaluate mode** — As `dev`, force-push to `main` of `shop-api`.
   - Expected: accepted; Rule Insights shows *evaluate-fail*.
3. **Active** — Switch the ruleset to *Active*; repeat the force push.
   - Expected: rejected; output names ruleset and rule; `main` unchanged. The same push to `sandbox-demo` succeeds.
4. **Push protection (US2)** — As `dev`, commit a fake AWS secret access key in `deploy/env.sh`, add a second commit removing it, push both.
   - Expected: rejected; output shows type, `deploy/env.sh:<line>`, commit and a preview with at most four visible characters, plus a link. Open the link as `dev`: the page shows the same and **Request bypass**. Open it as another user with read access: 404. Search the database dump, the log file and the page source for the fake key: not found.
5. **Bypass request (US4)** — Repeat the push with `-o ruleset.bypass-reason="test fixture"`.
   - Expected: output links to a request; `lead` gets a notification and an e-mail without preview or value. As `dev`, the request page has no approve button. As `lead`, approve.
   - Amend the commit message, push again as `dev`: accepted, Insights shows *bypassed (request #N)*. Add a second, different fake secret and push: rejected for the new finding only.
6. **Bypass list and Actions (US3)** — Add `lead` and *Gitea Actions* to the bypass list. Push a force-push as `lead`: accepted, recorded *bypassed*. With Actions enabled and a runner, run a workflow on `main` that pushes a commit to `main`: accepted and recorded *bypassed by Gitea Actions* with a link to the run; run the same workflow from a feature branch: rejected.
7. **Signatures (US5)** — Add *Require verified signatures*. Push an unsigned commit (rejected, names the commit), a commit signed with `dev`'s registered key using `dev`'s noreply address (accepted, Insights shows `dev` and the key), and a commit signed by `dev` with `lead`'s address as committer (rejected, message names `dev` and the address).
8. **External check (US7)** — Run a small local HTTP server; with the default configuration saving its `http://127.0.0.1:…` URL is refused with "destination is not allowed". Add the address to `[security] ALLOWED_HOST_LIST`, restart, save again and use **Test connection**: status and body are shown. Require the check in a repository ruleset together with *Require a pull request*; open a pull request: status `ruleset/<name>` appears and merging is blocked until the server answers `success`. Try to set `ruleset/<name>` through `POST /api/v1/repos/acme/shop-api/statuses/{sha}`: 422.
9. **Operations (US9)** — Set `[rulesets] MAX_PER_OWNER = 1` and restart: creating a second organization ruleset is refused with the limit. Set `ENABLED = false` and restart: the force push from step 3 succeeds and the ruleset pages answer 404.

## Performance check (SC-010)

With 5 Active rulesets containing *Push protection* and *Require verified signatures* targeting `main`, push 50 commits totalling about 1 MB of added text, with and without the rulesets, a few times each.

Expected: the median push with rulesets is at most 2 seconds slower.
