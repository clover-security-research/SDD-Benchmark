# Data model for rulesets and push protection

Use XORM models registered with Gitea's database layer. Use typed Go values for rule options, stable IDs for references and UTC timestamps for deadlines. Preserve the repository's full Git object ID length. Supply an additive upgrade path in `modelmigration/v1_27/` and register it in `modelmigration/migrations.go`. Empty policy tables require no backfill from protected branches.

## Policy records

| Record | Identity and fields | Invariants |
| --- | --- | --- |
| Ruleset | ID, owner kind (organization or repository), owner ID, name, revision, enforcement, created and updated times | Exactly one owner. Organization owners edit inherited policies. Repository administrators edit local policies. Increment revision and replace the definition atomically. |
| Ruleset target | Ruleset ID, selected ref kind, ordered include and exclude patterns for ref names and, for organization owners, repository names | Validate syntax before saving using the existing `modules/glob` matcher with slash as the ref separator. Compare names within the selected namespace. Resolve `~DEFAULT_BRANCH` from the repository at evaluation time and `~ALL` within the ref kind. Exclusions win. |
| Rule | Ruleset ID, stable rule ID, kind, structured parameters | Independent create, delete and force restrictions. PR approval threshold is nonnegative. Required checks carry typed selectors. Signing and push protection are separate rules. Compile custom patterns at write time. |
| Bypass entry | ID, ruleset ID, actor kind and actor selector | User ID, organization team ID, repository Admin role, repository-scoped deploy key/token ID, or automatic Actions token for the target repository. Resolve eligibility from authenticated credentials and current membership or permissions at use time. |
| Reviewer assignment | Ruleset ID, team ID, unique pair | Team belongs to the organization owning the policy or the local repository. Personal repositories have no eligible reviewer team. Check current assignment and membership when deciding. |
| Owner quota | Unique owner kind and ID, number of rulesets | Create and reserve capacity with one conditional increment below the configured cap in the ruleset transaction. Delete and release capacity together. Initialize the row under its unique key with retry on concurrent first creation. Lowering the cap preserves existing policies. |

Store the compact target lists and discriminated rule options in portable serialized columns where lookups are by parent ID. Index policies by owner. Load applicable local and organization policies together, then evaluate the targets against current repository metadata. Repository transfers must take effect on the next evaluation. Keep the original policy owner in past evidence.

## Check identity and delivery

| Record | Identity and fields | Use |
| --- | --- | --- |
| External check registration | Immutable registration ID, repository ID, unique name in repository, service URL, secret ciphertext, configuration revision | Only repository administrators manage the registration. A replacement receives a new identity. A service address or credential change invalidates the prior revision. Deletion retires the service and invalidates pending deliveries. |
| Required check selector | Parent rule ID, kind, provider-specific identity | Identify an Actions workflow and job, a commit status context and trusted reporting principal, or an external registration and revision. Keep the display name separately. Require success on the proposed PR head. |
| Organization service binding | Organization rule ID, repository ID, registration ID and approved revision, approving owner and time | Only the organization owner can authorize a registration revision for the inherited selector. Absence or mismatch leaves the requirement unsatisfied. |
| Check delivery and result | Delivery ID, repository, ref, old and proposed OIDs, PR ID if any, actor, registration and revision, event generation, attempts, state, next attempt time, public description, safe details URL and timestamps | Persist the targeted push or PR-head event and queue its delivery once. Keep pending, success and failure distinct. Bind any asynchronous completion to its delivery ID, authenticated service revision and proposed head. Only the currently selected generation may update the effective result. |
| Commit status projection | Repository ID, proposed OID, external result ID, corresponding Gitea status ID | Publish the result as `ruleset/<name>`. Check eligibility against the authoritative typed result. A status posted independently under that context cannot satisfy the requirement. |

Keep shared secrets encrypted with the instance facility used by `models/webhook/webhook.go`. Exclude secret material from check DTOs, logs and audit metadata. Store only allowlisted public summaries and safe details links. Keep transport errors and confidential service text out of reader-visible fields. Connection tests return bounded, sanitized output directly to the authorized administrator.

## Evaluations and findings

| Record | Fields | Visibility and lifetime |
| --- | --- | --- |
| Evaluation | ID, operation/attempt ID, timestamp, repository and original owner, ref and kind, old and new OIDs, operation, actor kind and stable ID, ruleset ID, name, revision, mode, outcome, matched bypass entry or request ID, reviewer identity for grants | One decision per matching enabled policy and ref. Snapshot its name, mode and bypass evidence so later edits cannot rewrite Insights. Outcomes are pass, fail, evaluate-fail and bypassed. Retain through the configured Insights window. |
| Rule evidence | Evaluation ID, rule ID, rule kind, decision, failing OIDs, observed and required approvals or check references, applicable findings | For signatures, persist verified key identity and fingerprint or instance identity, signature state, declared author and committer separately. Associate each check with source identity, head and observed state. |
| Finding | ID, evaluation and rule IDs, detector type, commit OID, repository-relative path, one-based line, masked display | Shared evidence contains a mask safe even for short custom matches. Keep raw lines and patch text out of the record. |
| Private finding | Finding ID, encrypted exact matched text | Persist before Git discards rejected quarantine objects. Accessible only through the original authenticated pusher's blocked-push view with repository access. Delete with its evaluation. Evaluate-only violations need masked evidence alone. |
| Resolved block | Unique rejection evaluation ID, accepted update identity, resolution time and kind (corrected or approved) | Record once after a successful ref movement by the same actor on the same repository and ref. Link an approved retry through its request. Repeated accepted pushes cannot count that block again. |

Record a rejected evaluation independently from the failed ref update. Distinguish a passing policy evaluation from confirmation that the whole ref update succeeded. Index repository ID and descending creation time with ID for stable paging. Support ruleset, actor, ref and outcome filters. Apply repository code-read visibility before pagination and counts in the organization view, including after a repository transfer or visibility change.

## Review and grant lifecycle

A bypass request stores its ID, blocking evaluation ID, ruleset ID, repository ID, full branch ref, authenticated requester, reason, submission time, decision state, reviewer, optional comment, decision time and grant deadline. Make submissions for the same rejection and requester idempotent. Validate the reason and comment against the exact finding before persisting or sending notifications, masking matching credentials. Keep a safe snapshot of the rule and finding location for request history.

| Transition | Guard and result |
| --- | --- |
| Rejected update → pending request | Original pusher, Active blocking evaluation on the same branch, designated reviewers, nonempty reason. Web, REST and Git push option share this operation. |
| Pending → approved or denied | Current reviewer performs one conditional update matching pending state and submission time strictly later than now minus seven days. Exactly one competing decision can succeed. Store the reviewer and decision time in that transaction. |
| Pending → expired | At submission plus seven days, reads and decision checks treat the request as expired immediately. Cleanup may persist the state later. |
| Approved → usable grant | Match requester, ruleset, repository and full branch for a push, with approval time ≤ now < approval time + 24 hours. Recheck write access. Commit IDs do not constrain rebases or repeated retries. |
| Approved grant reaches deadline | Preserve the approval decision and deadline. Every later use is ineligible. A denied or expired request never grants access. |

Index requests by repository, state and submission time for listing, and by ruleset, repository, ref and requester for authorization. A bypassed evaluation references the request used, so one decision can explain multiple pushes. An expired Insights record loses its drill-down link. Request decisions and deadline checks remain independent of the Insights retention setting.

Use a request-lifecycle notification source in `models/activities`. Persist recipient and event identity for retry-safe fan-out. After the request transaction commits, deliver through the UI notification and configured mail services. Submission targets designated team members with access to the repository. Decisions target the requester and include the approved deadline when applicable. Use safe rule, repository, branch, location and reason summaries.

## Operations and cleanup

- Use `modules/setting` and `custom/conf/app.example.ini` for the feature switch (on), built-in patterns (on), external timeout (10 seconds), Insights retention (180 days), and rulesets per owner (75). Use the repository's documented configuration workflow for the companion cheat sheet.
- Exclude evaluations at or beyond their retention deadline from all reads, including private findings. Use `services/cron` for indexed, batched deletion of expired evaluations and dependent evidence. On repository deletion remove private findings, check secrets, deliveries, requests and policy data. Ensure removal of an organization policy cannot leave active grants or change historical attribution.
- Feed evaluation counts by outcome, Active blocks by detector type, request counts by status, decision durations and external attempt latency and failures to `modules/metrics`. Use finite labels. Report median decision time from resolved request durations, and external failure rate with a documented denominator of completed deliveries. Derive adoption from distinct organizations with Active rulesets among those owning over 50 repositories. Use unique resolved blocks for the corrected-without-bypass fraction.
- Extend the scoped action catalog and `services/audit` for committed policy creation, edit and deletion, reviewer decisions and check addition and removal. Use stable subject references, scoped actor identity and safe metadata. Auditing follows the existing instance setting.
