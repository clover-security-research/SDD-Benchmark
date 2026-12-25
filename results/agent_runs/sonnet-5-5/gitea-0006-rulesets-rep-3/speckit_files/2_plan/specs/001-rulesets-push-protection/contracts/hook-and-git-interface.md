# Git push interface

- Rejection message (stderr via pre-receive): `ruleset "<name>" (<owner or repo>): rule <rule>: <reason>`; for push protection add `file:line` and `<ROOT_URL>/<repo>/rulesets/blocked/<token>`; for bypass-capable rulesets add a hint about `-o ruleset.bypass-reason="..."`.
- Push option `ruleset.bypass-reason=<text>`: creates a bypass request for the blocking ruleset and branch and prints the request URL.
- Evaluator failure: `could not evaluate rulesets, push rejected` (HTTP 500 internal from hook, user-visible message).
- Web pages: `GET /{owner}/{repo}/rulesets/blocked/{token}` (pusher/admin/reviewer sees full value; others 404), `POST .../bypass-request`, `GET /{owner}/{repo}/rulesets/insights`, org `GET /org/{org}/settings/rulesets[/insights]`.
