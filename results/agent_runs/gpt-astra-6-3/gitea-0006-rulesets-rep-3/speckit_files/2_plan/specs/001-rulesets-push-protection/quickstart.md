# Validation after implementation

Use an isolated checkout and disposable SQLite instance with Git, Go 1.27.4, Node ≥22.18.0, pnpm ≥12.17.0 and the build prerequisites in docs/development.md. Run from repository root.

```sh
make help
make build
make test-migration
go test ./services/ruleset/ ./models/ruleset/
make test-integration
make test-e2e
./gitea web
```

Complete local installation, enable SSH and a test mail sink, and create an organization owner, repo admin, writer, two reviewers on one team and a restricted member. Use public app, private api and sandbox-demo repositories initialized on main. Configure HTTP and SSH remotes for app as writer. Use only synthetic fixtures. See [management](contracts/management.md), [partner protocol](contracts/external-checks.md) and [state rules](data-model.md).

1. **Baseline and rollout.** Compare upgrade without policies and global disable against existing branch and tag protections. Create the example policy with only the PR rule in Evaluate. Push to main, release/1 and unrelated branches. Verify would-be violations only on targets in app and api. Activate and repeat via SSH, HTTP, browser and API. Compare remote IDs before and after. Require one eligible approval and successful pinned Actions, publisher and external checks. Verify only the current reviewed green head merges. Remove a stricter local rule and attempt inherited PATCH as admin. Expect inherited enforcement and 403. Repeat after rename, transfer and default-branch change.
2. **Intermediate finding.** On app enable Active push protection alone for release/* with custom expression SYNTHETIC_[0-9]{8} and reviewer team. In a clean writer clone run

   ```sh
   git switch -c release/trial
   printf '%s\n' SYNTHETIC_12345678 > sample.txt
   git add sample.txt
   git commit -m 'test: add synthetic fixture'
   git rm sample.txt
   git commit -m 'test: remove synthetic fixture'
   git push -o ruleset.bypass-reason="fixture review" origin HEAD:refs/heads/release/trial
   git ls-remote origin refs/heads/release/trial
   ```

   Expect rejection identifying sample.txt line 1 and no remote ref. Inspect both notifications and pusher-only link. Check anonymous Insights, logs and reviewer views for masking. In a disposable clone retry clean history with `git push origin HEAD~2:refs/heads/release/trial` before approval. Expect pass and retained failure. Repeat with built-in fixtures, exact size boundary, oversized and binary blobs, merges, deletion and mixed refs. Verify each decision separately.
3. **Review.** Race approval and denial on a fresh rejection. Expect one decision and one conflict. With controlled test time verify repeated amended pushes until just before 24 hours, no grant at deadline, expiry at seven days, denial, revoked access and unrelated actor, tag, merge or branch. Trace every use to reviewer, reason and window.
4. **Release.** Exercise creation, deletion and force separately for same-named branch and tag. Test registered SSH, GPG and instance signatures with differing email, unsigned intermediate and unknown key. Compare listed workflow automatic token with ordinary credentials, repository-bound token and deploy key. Legacy denial still wins.
5. **Partner.** Use an integration HTTP fixture that verifies signatures. Test allowed internal service, blocked redirect, sixth redirect, timeout and retry counts. Return malformed, pending and successful responses across changed heads. Check byte caps and inert rendering. Spoofed display names, removed bindings and local replacement must never satisfy an inherited requirement. Rebind as owner.
6. **Operations.** Filter both views as each role including anonymous and restricted member. Verify private rows absent from totals. Race creations at 74 and expect one success. Advance time beyond retention and run cleanup. Check audit events, counts, median, latency and failure rate against fixture outcomes.

## Acceptance measures

Seed 340 repositories with known exclusions and verify exact coverage from one owner write. Require zero seeded in-scope leaks across channels, all otherwise valid signed and allowed automation trials passing, and complete traces for all sampled grants. Observe at least four of five beta users independently locate and explain a fix. At day 90 divide organizations with an Active organization policy and over 50 repositories by all organizations over 50 repositories (goal ≥60%). Divide clean first retries by resolved incidents (goal >80%), using [incident semantics](data-model.md). Report empty cohorts separately.
