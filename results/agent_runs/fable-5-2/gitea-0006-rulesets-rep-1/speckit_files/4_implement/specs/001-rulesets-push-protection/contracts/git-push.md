# Contract: Git push

## Rejection output

A push rejected by a ruleset fails in `pre-receive`; no ref of the push changes. The message on the client:

```text
remote: Gitea: Push to refs/heads/main rejected by ruleset "production-branches" (organization acme).
remote:   Rule: Push protection
remote:   - AWS access key ID in deploy/env.sh:4 (commit 1a2b3c4d)
remote:   Remove the secret from the commits and push again, or see:
remote:   https://gitea.example.com/acme/api/rulesets/blocked-pushes/981
```

Other rules use the same first two lines and one line saying what failed and what to do:

| Rule | Detail line |
|------|-------------|
| Restrict creations / deletions | `Creating` / `Deleting this ref is not allowed.` |
| Block force pushes | `Force pushes are not allowed.` |
| Require a pull request | `Changes must be made through a pull request with N approval(s).` |
| Require status checks | `Required check "<context>" is not successful on <sha>.` |
| Require verified signatures | `Commit <sha> is unsigned.` / `is signed with a key that is not registered.` / `is signed by <account>, but <email> is not a verified address of that account.` |
| Evaluation not completed | `The rules could not be evaluated. Try again or contact an administrator.` |

The output never contains a secret value or its masked preview. When several rulesets reject, each is listed. When the ruleset has bypass reviewers the output adds how to request an exception.

## Push option

```bash
git push -o ruleset.bypass-reason="test fixture, not a live key" origin main
```

If the push is rejected by a ruleset that has bypass reviewers and the pusher is a signed-in user, a bypass request with this reason is created (or the pending one updated) and the output adds:

```text
remote:   Bypass request #17 submitted. You will be notified when it is decided.
```

The option has no effect on a push that is accepted, on rulesets without reviewers, or for deploy keys, deploy tokens and workflow tokens.

## Accepted with bypass

A push accepted through a bypass entry or an approved request prints one line:

```text
remote: Gitea: Ruleset "production-branches" bypassed (request #17).
```
