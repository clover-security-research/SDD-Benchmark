# Contract: Git Push Behavior

What a contributor, a workflow and a reviewer see on a push to a ruleset-targeted ref (spec User Stories 1, 2, 3 and 5; FR-018, FR-019, FR-034).

## Rejection output

A push rejected by a ruleset fails the ref update. Git prints the rejection in the client output, in the form below. The lines are written through the existing hook error path, so they appear over both HTTP and SSH.

```text
remote: error: ruleset "<ruleset name>" rejected this push on refs/heads/main
remote: error: rule: Push protection (AWS secret access key)
remote: error:   deploy/env.sh:14 (commit 3f9a2c1)  AKIA****************
remote: error: details: https://<instance>/<owner>/<repo>/rules/blocked-pushes/<id>
remote: error: request a bypass: https://<instance>/<owner>/<repo>/rules/blocked-pushes/<id>#bypass
! [remote rejected] main -> main (pre-receive hook declined)
```

Rules:

- The ruleset name and rule type are always present (SC-004).
- For push protection: file, line, commit (short SHA) and credential type are present. The match is masked (FR-035).
- The details link is present for every push protection rejection, and the bypass line only when the ruleset has bypass reviewers and the requester is the rejected pusher.
- For a required signature failure: the commit SHA and the reason (`no signature`, `unknown signing key`, or `signature does not verify`) are printed (Story 4 scenario 3).
- For other rule rejections (for example, a force push): ruleset name, rule type and the ref are printed.
- Evaluate-mode failures print nothing in the push output. They are recorded only in Rule Insights (spec Assumptions).

## Accepted push

Accepted pushes print nothing new. The evaluation is recorded in Rule Insights, with outcome `pass` or `bypassed`.

## Push options

Gitea already reads push options into `GitPushOptions` (`modules/private/pushoptions.go`). This feature adds one option:

| Option | Value | Effect |
|---|---|---|
| `ruleset-bypass-request` | Reason text, non-empty, up to 500 characters | If the push was rejected by a ruleset with bypass reviewers and the pusher is the requester, creates a pending bypass request for that ruleset and branch. The rejection output then shows the request number and link. |

Example:

```bash
git push -o ruleset-bypass-request="Test fixture key, see SEC-412" origin feature/fixtures
```

A push option never bypasses a rule by itself. It only files a request.

## Gitea Actions bypass identity

A workflow pushes with the automatic token of its run, which resolves to the Gitea Actions user (`user_model.ActionsUserID`). A push matches the `gitea_actions` bypass entry only if the run's task belongs to the target repository. Fork pull request runs do not match (spec Story 3 scenario 4).

Recorded in Rule Insights as `bypassed` with actor `gitea-actions`.

## Approved bypass

When a requester with an approved request pushes to the same branch within 24 hours, the named ruleset is skipped and the evaluation is recorded as `bypassed (request #N)`. Other rulesets still apply. Commit IDs may change (rebase or amend) without invalidating the approval (FR-022).

## Ordering in the hook

1. Existing checks (`routers/private/hook_pre_receive.go`): write permission, default-branch deletion, existing branch protection.
2. Ruleset evaluation (`services/ruleset.Evaluate`): all active rulesets matching the ref, combined.
3. The first failing ruleset rejects the push; all rulesets are still evaluated and recorded so that Rule Insights shows every failure.
