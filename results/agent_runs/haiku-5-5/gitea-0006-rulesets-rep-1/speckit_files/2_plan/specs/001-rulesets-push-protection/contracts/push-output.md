# Contract: Git push output and blocked push page

What a contributor sees when a push is rejected (FR-034, FR-035, SC-005).

## Git output

Printed on stderr by the pre-receive hook, one block per rejected ref. Each block names the failing ref and commit, the ruleset and rule, and the finding.

```text
remote: error: push rejected by ruleset "<ruleset name>", rule "<rule name>"
remote:   ref:    refs/heads/<branch>
remote:   commit: <full sha>
remote:   file:   <path>:<line>
remote:   type:   <secret type, or custom pattern name>
remote:   details: https://<host>/<owner>/<repo>/rulesets/blocked/<evaluation id>
```

- Rule-specific lines replace the `file` and `type` lines when the rule is not push protection. For example, `commit` and the reason for a `require_signed_commits` failure.
- The failure reason comes from the rule. The text is plain and has no ANSI codes.
- A push with several refs prints one block per rejected ref. Refs that pass are not mentioned (edge case: multiple refs).
- The matched secret text is never printed (FR-033).

## Blocked push page

Route: `/{owner}/{repo}/rulesets/blocked/{id}`, where `{id}` is the `ruleset_evaluation` ID.

Shows:

- Ruleset name, rule, ref, pusher, time.
- For each finding: masked value, type, file, line, commit (FR-035).
- The decrypted value, only for users with read access to the repository (FR-033, R5).
- A "Request bypass" action when the ruleset lists bypass reviewers. The action opens a form with a required reason (FR-017).

Anonymous visitors of public repositories can view the page. They do not see the decrypted value (FR-039 applies to viewing; FR-033 limits the decrypted value to readers, which excludes users with no account if the repository is only readable anonymously). Decision recorded here: anonymous visitors see only the masked value.

## Push options

A bypass request can also be made with a push option carrying the reason (FR-017), for example `git push -o ruleset-bypass-reason="..."`. The hook records it as a bypass request for the rejected ref and prints the request URL. Pushes without the option behave as before.
