# Contract: git push interface

This contract covers what developers see from `git push`: the rejection output and the push options. Output is produced through `ctx.PrivateUserErrorf` in `routers/private/hook_pre_receive.go`. The client shows it as `remote: error: …` lines, using the existing `cmd/serv.go fail()` framing.

## Rejection output

One block per failing Active ruleset, in ruleset ID order. Organization rulesets come before repository rulesets.

```text
remote: error:
remote: error: Push rejected by ruleset "production-branches" (organization acme) for refs/heads/main
remote: error:   - Push protection: AWS secret access key in deploy/env.sh:12 (commit 3f1b738f)
remote: error:   - Require a pull request: changes must be made through a pull request
remote: error: Details and bypass request: https://gitea.example.com/acme/payments-api/rules/insights/4711
remote: error:
```

Rules:
- Each line names the ruleset, the rule, and for findings the file and line (FR-018). Secret values never appear (FR-019).
- Each failing ruleset gets one link to its evaluation page (the blocked push page).
- When a ruleset has no bypass reviewers, this line is added: `No bypass can be requested for this ruleset; it can be bypassed by: <actor list>` (edge case).
- More than 10 findings collapse to the first 10 plus `… and N more (see details page)`.
- Too many new commits: `- Too many commits to evaluate (limit 10000); push in smaller batches`.
- Evaluate-mode failures print nothing and do not block.
- A matching bypass actor or an approved request prints nothing, and the push proceeds.

Web editor, contents API and PR merge rejections surface the same text through `git.ErrPushRejected.GenerateMessage()` in the UI and API error.

## Push option `ruleset.bypass-reason`

```bash
git push -o ruleset.bypass-reason="test fixture, not a real key" origin main
```

- It is only acted on when the push is rejected. For each failing ruleset that has reviewers, the hook creates a bypass request (or returns the pending one) for the pusher, ruleset and ref, then adds:

  ```text
  remote: error: Bypass request #42 submitted for ruleset "production-branches": https://gitea.example.com/acme/payments-api/rules/bypass-requests/42
  ```

- An empty value is ignored. Values longer than 1000 characters are truncated.
- It is ignored on accepted pushes.

## Accepted bypassed pushes

No output. The evaluation is recorded as `bypassed`.

## Paths outside git push

| Operation | Error surface |
|---|---|
| Branch delete (web/API) | Flash error or API 403 with the same "rejected by ruleset" message and a link |
| Branch rename | Same as delete, for the old ref (deletion) and the new ref (creation) |
| Tag create via release or API | API 403 or UI flash |
| Tag delete via release delete | API 403 or UI flash |
| PR merge | The merge box lists unmet ruleset rules. The API merge endpoint returns 405 with the message, as branch protection does today |
