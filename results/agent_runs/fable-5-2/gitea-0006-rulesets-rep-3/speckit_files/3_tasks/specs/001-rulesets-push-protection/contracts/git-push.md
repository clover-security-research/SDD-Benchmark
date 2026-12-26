# Contract: Git push interface

What a git client sees. Applies to HTTP and SSH alike; the text is produced by the pre-receive hook.

## Push option

```text
git push -o ruleset.bypass-reason="test fixture" origin main
```

- Used only when the push is rejected by a ruleset that has bypass reviewers. A bypass request is created (or the pending one for the same ruleset and branch is extended) with this reason and the output links to it.
- Ignored when the push is accepted, when the blocking ruleset has no reviewers, or when the value is empty. Values over 1000 characters are cut.
- Never grants anything by itself.

## Rejection output

One block per blocking ruleset, at most 10 findings or commits listed per rule, then a count of the rest.

```text
remote: Gitea: push to refs/heads/main rejected by ruleset "production-branches" (organization acme)
remote:   rule: Push protection
remote:     AWS Secret Access Key   deploy/env.sh:14   commit 3f1b738f09   ****wXyZ
remote:   Remove the secret from every commit, rotate it, and push again.
remote:   Details: https://gitea.example.com/acme/shop-api/rulesets/blocked/981
remote:   Bypass requested: https://gitea.example.com/acme/shop-api/rulesets/bypass-requests/5
To https://gitea.example.com/acme/shop-api.git
 ! [remote rejected] main -> main (pre-receive hook declined)
```

Messages per rule:

| Rule | Line |
|---|---|
| Restrict deletions | `rule: Restrict deletions — <ref> cannot be deleted` |
| Block force pushes | `rule: Block force pushes — non-fast-forward update of <ref>` |
| Restrict creations | `rule: Restrict creations — <ref> cannot be created` |
| Require a pull request | `rule: Require a pull request — changes must be merged through a pull request with N approval(s)` |
| Require status checks (merge) | `rule: Require status checks — <name> is <missing\|pending\|failure>` |
| Require verified signatures | `commit <sha>: not signed` / `commit <sha>: signed with a key that is not registered` / `commit <sha>: signed by <account>, but committer address <address> is not a verified address of that account` |
| Push protection | `<secret type>   <path>:<line>   commit <sha>   <masked preview>` |
| Evaluation incomplete | `ruleset evaluation could not be completed; the push was not accepted` |

Guarantees:

- The output never contains the detected value or any part of the matched line other than the masked preview.
- The `Details:` link opens the blocked push page, readable only by the pusher, the ruleset's reviewers who can read the repository, and repository admins.
- A rejected push leaves every ref of the push unchanged.
- Rulesets in Evaluate mode print nothing.
- Branch protection and protected tag messages are unchanged and are reported first.

## Acceptance through a bypass

Accepted pushes print nothing extra unless verbose push output is enabled; the bypass is visible in Rule Insights.
