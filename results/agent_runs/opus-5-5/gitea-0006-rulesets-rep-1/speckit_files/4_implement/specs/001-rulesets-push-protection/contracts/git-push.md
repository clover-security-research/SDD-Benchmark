# Contract: Git push behaviour and output

Applies to SSH and HTTP pushes. Server-side writes (web editor, file API, merge, branch API) surface the
same text through `git.ErrPushRejected` in their UI/API error.

## Push options

| Option | Effect |
|---|---|
| `-o ruleset.bypass-reason=<text>` | If the push is rejected by rulesets, a bypass request with `<text>` (≤ 1000 chars) is created for every rejecting **Active** ruleset that has bypass reviewer teams, for the pusher (real users only). The push is still rejected. Ignored when the push passes. |

## Rejection message

Printed by `cmd/hook.go` via `fail` → shown by git as `remote: error: …` lines. One block per failing
Active ruleset, then the link and request hints. Secrets are redacted.

```text
remote: error: Push rejected by repository rules.
remote: error:
remote: error: Ruleset "main-guard" (organization acme):
remote: error:   - Require a pull request: changes to refs/heads/main must be made through a pull request
remote: error:   - Push protection: secret detected
remote: error:       AWS secret access key  deploy/env.sh:12  commit 3f1b738f09  value …AbCd
remote: error:   - Require verified signatures: commit 9bc19f2823: signature does not belong to the committer
remote: error:
remote: error: Ruleset "release-tags" (repository):
remote: error:   - Block force pushes: refs/heads/release/9.0 cannot be force-pushed
remote: error:
remote: error: Details: https://gitea.example/acme/payments-api/rules/blocked/6f0c2d0e-…
remote: error: To request a bypass, open the link above or push again with
remote: error:   git push -o ruleset.bypass-reason="<why>"
```

- Hint lines about bypass requests appear only if at least one failing ruleset has reviewer teams.
- With `ruleset.bypass-reason`, the last lines become `Bypass request #17 created for ruleset "main-guard";
  reviewers were notified.`
- Approved request in effect: no output; push accepted (Insights records *bypassed (request #N)*).
- Time budget exceeded: `Ruleset "x": push too large to evaluate within 30s, split it into smaller pushes`.
- Evaluate-mode failures never print anything and never block.

## Per-rule semantics (ref update = old → new)

| Rule | Fails when |
|---|---|
| `deletion` | new = zero ID |
| `creation` | old = zero ID |
| `non_fast_forward` | old, new non-zero and old not ancestor of new |
| `pull_request` (branches) | `GITEA_PR_ID` unset, or PR base ≠ ref, or approvals < N (non-dismissed, non-stale approvals by users with code write on the base repo, excluding the PR poster) |
| `required_status_checks` (branches) | merge: any required context not `success` on PR head; direct push: same on the new head commit |
| `required_signatures` | any new commit fails R5 rules (research.md) |
| `push_protection` | any added line in a new commit matches a pattern; deletions never scanned |

New commits = `git rev-list <new> --not --all` in the quarantine environment.
