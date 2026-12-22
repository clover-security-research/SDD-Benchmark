# Rulesets release validation

## Implementation decisions

Empty include lists select all names within the policy's scope. Exclusions take
precedence. Organization repository names and the repository default branch are
resolved when a policy is evaluated. Each push-protection rule records up to
100 findings per evaluation. A match still fails the rule when there are more
findings than the record can hold.

Managed branch creation, content writes, and pull request merges push through
receive-pack. The pre-receive hook evaluates quarantined objects. Branch
rename and deletion and release tag creation and deletion also have direct
pre-write checks. Wiki refs, mirror synchronization, migration imports, and
Gitea's internal pull and workflow refs are outside the branch and tag policy
surfaces. Release-created annotated tags use the resolved commit as their
pre-write candidate.

External check delivery uses the outbound policy for every connection. A
configured proxy that resolves the destination cannot be used for this
delivery because Gitea cannot enforce the destination address rule at the
target. Cross-origin redirects require an explicit operator grant keyed by
check ID.

## Verification

| Check | Result |
| --- | --- |
| Git, SQLite, SMTP capture, and local HTTP fixture readiness | Verified with disposable fixtures |
| Ruleset selector, scan, signing-envelope, and redirect unit tests | Passed |
| Full SQLite migration suite | Passed |
| Additive ruleset migrations | Passed on SQLite, PostgreSQL, MySQL, and SQL Server |
| Backend executable build | Passed |
| Swagger 2.0 validation and OpenAPI 3.0 generation | Passed |
| Automated blocked-push lookup and compliant retry | Passed in 2.0 seconds |
| Focused ruleset integration and real Git tests | Passed |
| Go lint on changed packages and frontend lint | Passed |
| Rule Insights on Chromium, Firefox, and WebKit | Passed |
| Admin cron API and Git LFS regressions | Passed on focused reruns after updating the task count and supplying Git LFS |
| Full backend regression | Git proxy `TestRun` stalled. The isolated test timed out on both the feature and base revisions. |
| Full integration regression | Initial run stopped after the cron listing and Git LFS failures. Both passed on focused reruns. |

## Release criteria

- **SC-005** awaits design-partner participants. The automated fixture passed in 2.0 seconds. Record whether each
  participant finds and removes the inert credential or submits a bypass
  reason in five minutes without administrator help. Run the exercise before
  release and count both successful and unsuccessful attempts when reporting
  the proportion.
- **SC-006** is a post-GA aggregate check. At day 90, measure the percentage of
  organizations with more than 50 repositories that have an Active ruleset,
  and the percentage of resolved blocks followed by a compliant retry
  without bypass. The thresholds are 60% and more than 80%, respectively.
  Report aggregates without credential values or identifying repository data.
