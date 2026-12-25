# Contract: git push behavior

## Rejection output

When any ref of a push violates an Active ruleset, the push is rejected as a whole and the remote output lists every violation. Lines are plain text, one block per violation:

```text
remote: Gitea: push rejected by ruleset
remote:
remote: refs/heads/main: ruleset "production-branches" (organization acme), rule "Push protection"
remote:   AWS secret access key in config/dev.env:4 (commit 1a2b3c4d)
remote:   Details: https://gitea.example.com/acme/shop/rules/blocked/501
remote:   To request a bypass, open the page above or push again with:
remote:     git push -o ruleset.bypass-request="<reason>"
remote:
remote: refs/heads/release/1.0: ruleset "production-branches" (organization acme), rule "Require verified signatures"
remote:   commit 5e6f7a8b is not signed with a key registered on this instance
```

- Every block names the ref, the ruleset, its scope and the rule (FR-017).
- Commit-level rules name the first failing commit. Push protection lists each finding with secret type, file, line and commit, and the blocked push page address.
- The bypass hint appears only when the ruleset has bypass reviewers and the pusher is a user with write access.
- The matched secret text is never printed.
- A scan that cannot finish in the time budget reports `push is too large to scan; split it into smaller pushes` and, where available, the bypass hint.

Rejections by access control or branch protection are unchanged and come first; in that case no ruleset evaluation is recorded.

## Push option

`ruleset.bypass-request=<reason>` — if the push is rejected by a ruleset with bypass reviewers, a bypass request with this reason is created (or the open one for the same rejection is reused) and the output ends with:

```text
remote: Bypass request #7 submitted: https://gitea.example.com/acme/shop/rules/bypass-requests/7
```

The option is ignored when the push is accepted, when no rejecting ruleset has reviewers, or when the pusher is not a user with write access.

## Accepted pushes

- Evaluate-mode failures and bypasses produce no output; they appear in Rule Insights.
- A push accepted through an approved request prints `remote: Accepted with bypass request #7`.

## Operations outside git

Web editor, API and UI operations that are rejected show the same ruleset, rule and location in their error message, without the push-option hint.
