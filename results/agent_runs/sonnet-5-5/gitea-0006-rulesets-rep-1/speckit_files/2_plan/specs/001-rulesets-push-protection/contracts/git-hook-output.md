# Contract: git push output and options

Rejection (stderr via pre-receive):
```
remote: Rejected by ruleset "<ruleset>" (rule: <rule>)
remote:   <rule-specific detail: commit sha | check name | file:line (secret type)>
remote:   Blocked push details: <ROOT_URL>/<owner>/<repo>/rulesets/blocked/<id>
remote:   Request a bypass: <ROOT_URL>/<owner>/<repo>/rulesets/bypass/new?blocked=<id>   (only if reviewers configured)
```
Push option `-o ruleset.bypass-reason="<text>"` creates a request on rejection and prints its URL; ignored when no reviewers or no rejection. Bypassed pushes print `Bypassed ruleset "<name>" (request #N | Gitea Actions | bypass actor)`.
