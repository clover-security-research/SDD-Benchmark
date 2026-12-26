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

## Rollout and rollback

Deploy the additive schema on all nodes before enabling writes. Keep [rulesets] ENABLED=false during a mixed-version rollout. Enable it after the upgrade, create an organization policy in Evaluate, inspect Rule Insights for affected branches and repositories, and switch to Active manually after resolving unexpected failures. Set ENABLED=false and restart all nodes to stop enforcement and deliveries while retaining history. Privacy cleanup continues.

Include these options in the companion configuration cheat sheet under [rulesets].

| Option | Default | Purpose |
|---|---|---|
| ENABLED | true | Enable rulesets and management views |
| BUILTIN_PATTERNS | true | Operator control for the beta catalog, subject to the release gate below |
| CHECK_TIMEOUT | 10s | Limit each outbound attempt |
| INSIGHTS_RETENTION_DAYS | 180 | Keep evaluation history for this many days |
| MAX_PER_OWNER | 75 | Limit new policies separately per organization or repository |
| AUDIT_ENABLED | false | Record management actions without submitted content |

Use Go regular expressions for custom detectors. Only added text in blobs up to 1,048,576 bytes is in scope. Binary files and larger blobs are skipped. Remove leaked values from every affected commit and rotate exposed credentials. A valid signature proves possession of a signing key. It does not establish the author’s identity or change the trust badge.

## Release trial record

Release remains blocked. The authoritative 120-pattern beta catalog and its fixtures were absent from this checkout. Built-in configurations are rejected until parity can be established. Do not substitute an unrelated public list.

- SC-03 remains open for the 340-repository trial. Local tests exercise selectors and inherited policy evaluation.
- SC-04 remains open for all-channel, signature and catalog parity. A synthetic Git history test covers an intermediate leak removed at the tip, creation exclusions, binary data and oversized blobs.
- SC-05 requires an independently sampled grant history and the automation matrix.
- SC-06 requires five beta participants. No participant results are available.
- At GA + 90 days, report SC-01 and SC-02 using the cohorts above. Show numerator and denominator separately and report an empty cohort as unavailable.

The local baseline was 33.61 ms median across eleven branch creations against a disposable bare Git remote without hooks. This measures transport and Git overhead only. It does not establish server-side overhead.

## Local verification

On SQLite the synthetic rollout matched 306 of 340 repository metadata fixtures and excluded all 34 sandbox fixtures. The HTTP mixed-ref test verified that a removed intermediate fixture still blocks both refs, the original pusher alone can inspect it, the API masks it, and a published clean retry resolves the incident. The grant trial recorded two uses and resumed enforcement at the exact deadline. An HTTP fixture verified the signature over the received bytes, the delivery ID, a same-origin redirect, secret masking and removal. The Evaluate editor and branch filter passed in Chromium, Firefox and WebKit.

A 20-iteration SQLite benchmark measured 0.189 ms per evaluation with empty scopes and 32.29 ms with two overlapping preview policies on this shared host. Both figures exclude Git transport. They are local observations, not release latency guarantees.
