# Contract: Git push behavior

Applies to pushes over HTTP and SSH. Web editor, contents API and merge rejections surface the same message in the UI or API error.

## Rejection output

The pre-receive hook rejects the whole push (git's atomic behavior for that ref) and prints via `ctx.PrivateUserErrorf` → `cmd/hook.go` `fail()`:

```text
remote: error: Push rejected by ruleset "production-branches" (organization acme)
remote: error:   - Push protection: AWS Secret Access Key in deploy/env.sh:3 (commit 1a2b3c4)
remote: error:   - Require a pull request: changes must be made through a pull request
remote: error: Details: https://gitea.example.com/acme/api/rules/insights/501
remote: error: Request a bypass on that page, or push again with:
remote: error:   git push -o ruleset.bypass-reason="<reason>"
```

- One block per failing Active ruleset, rules in the order listed in data-model.md, at most 10 findings listed (then `… and N more`).
- The bypass hint appears only if the ruleset has reviewers.
- Signature failures name the first failing commit: `Require verified signatures: commit 1a2b3c4 is not signed by a verified key`.
- The full secret is never printed.

## Push option `ruleset.bypass-reason`

`git push -o ruleset.bypass-reason="test fixture"`:

- The push is still rejected.
- For each failing ruleset with reviewers, a pending request is created (or the existing pending one for the same ruleset, ref and requester is reused), and the output adds `remote: error: Bypass request #42 submitted: https://…/rules/bypass-requests/42`.
- Empty reason → `remote: error: ruleset.bypass-reason must not be empty`.

## Accepted pushes with Evaluate or bypass

There is no extra git output for Evaluate failures or bypasses; both are recorded in Rule Insights. The pre-receive private API only returns messages on rejection, and adding success output is not worth the extra plumbing.

## External checks

They never block pushes. After an accepted push to a targeted ref, the commit status `ruleset/<name>` appears as `pending` and then `success` or `failure`.
