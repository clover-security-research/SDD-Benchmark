# Host management, moderation and reporting contract

All routes below are proposed core interfaces unless identified as existing. Desk actions use the normal first-party forum session and CSRF protection. Every request checks the site flag, live host and current group membership. Host configuration and reports are available to an assigned team even while its comment box is off. Embed credentials have no management rights.

## Host configuration

| Interface | Input and response |
| --- | --- |
| Existing admin Embedding page and admin host CRUD | Extend the existing host form with a nullable single team ID. Allow only an ordinary, non-automatic group. Admins alone create/delete hosts, change assignments, site settings and the host/path authority used to match articles. Group owners continue to manage memberships on their group page. |
| GET /embed-hosts | Return the current user's managed hosts with ID and display host. Show **Embedding** in the user menu when the user has hosts. An admin can reach each host from the Embedding area. |
| GET /embed-hosts/:id | Render the host page. Its JSON contains editable settings, eligible destination category choices, key-present/rotation metadata, latest feed check and report data. Render translated FormKit controls, labelled errors and accessible status text. All personalized responses use private, no-store cache control. |
| PATCH /embed-hosts/:id | Accept only commenting enabled, destination category ID, host sign-in URL, feed URL and intranet toggle. Return 200 with the saved public configuration. Validate booleans, URLs and destination eligibility on the server. Reject attempts to assign teams, trust identities, approve network destinations or change site settings. |
| POST /embed-hosts/:id/sign-in-key | Generate or rotate under a host row lock. Return the new signing key once in the response with no-store caching. Subsequent reads expose metadata only. Keep only the immediately previous key usable for sign-ins for up to one hour. Preserve already-issued sessions until expiry unless otherwise invalidated. |
| Existing admin site setting controls | Expose the four settings with defaults/bounds from FR-018 in the admin Embedding area. A GA-targeted notice for admins of sites with hosts links to team assignment. |

The category selector evaluates the team's effective create-topic permission, including general access (such as everyone) and applicable category security, independently of the acting admin or a member's unrelated privileges. Recheck on save. Retain a legacy unassigned destination for the read-only setup. Enabling commenting requires an assignment. Clearing an assignment disables commenting so a later team must opt in. Changing category updates the target for future imports. Keep the ownership and category of earlier topics. Enabling intranet retrieval requires a matching operator-provisioned destination policy. Bind feed diagnostics and the scope of that policy to the host.

Use 404 for missing or out-of-scope hosts and 422 for invalid configuration (field-keyed, translated errors). Use normal session login handling for signed-out visitors. Audit successful changes with actor, time, immutable host ID and changed field names. Log assignment IDs and lifecycle operations where needed for staff reconstruction. Never send key material, assertions, private URLs containing credentials or raw saved-change hashes to the logger.

## Delegated moderation

Use the existing topic/post controls and review queue. Extend Guardian with action-specific checks scoped through the target post/topic's active TopicEmbed and its persisted host ID. Verify current assignment plus topic readership for content access. The host role grants hide/delete on regular comments, closing, pinning within the topic's category and unlisting on article topics, and resolution of flags against those comments. Do not expose user penalties, global pins, private messages, unrelated reports or broad category moderator privileges. Existing independent grants continue through their existing paths.

Apply the same relation to Reviewable.viewable_by, queue counts, filters, direct lookups, action listings and execution (including bulk targets). Accept only flagged replies on that host; render a limited team-facing review projection excluding private profile details, IPs, email, private notes and staff-only context. Re-evaluate scope inside each mutation and reject stale or mismatched targets. Use the normal post moderation, TopicStatusUpdater and reviewable execution paths so history and visibility update consistently. Record the actual actor, host and target in staff history and the review timeline for flag handling, and associate related moderation actions with that timeline. For standalone actions keep a moderation history entry even without an existing flag. Render reader-facing notices as “the moderators”.

## Participation reports

| Resource | Scope and format |
| --- | --- |
| GET /embed-hosts/:id/report | Return period bounds and rolling 30-day totals, distinct commenters, distinct signed-in readers, distinct readers continuing to the forum, continuation percentage, and comment counts and distinct commenters per article. Paginate article rows with stable ordering. |
| GET /embed-hosts/:id/commenters.csv | Required or defaulted UTC period (default last 30 days). Normalize dates to a half-open interval (start inclusive, end exclusive) and reject reversed, invalid or empty intervals. Return a CSV attachment and private, no-store headers. Log a successful download with actor, host, time and interval. |

Start each comment query from active topics owned by this host; count regular, visible replies authored within the period, excluding opening posts, hidden/deleted posts, whispers and small actions. Open the full report only to authorized managers and apply topic visibility to article-level and derived comment data. Use ordered, streamed/grouped database results with one row per forum user, ordered by user ID. Canonical CSV header:

```csv
username,display_name,avatar,comments_count,last_commented_at
```

Use the public avatar URL, integer counts and UTC ISO 8601 timestamps. Escape CSV quoting, newlines and spreadsheet formula prefixes in user-controlled strings. Do not serialize User objects or private contact/network fields. If Ana wrote twice on host A in the selected period, once earlier there and once on host B, A's export has one Ana row with count 2 and the later in-period A timestamp.

For readership use successful identified views of eligible comment-enabled articles and successful explicit top-level continuations. Count each forum user once per host and period. The percentage denominator is distinct signed-in viewers and its numerator is those viewers who continued from that host during the interval. Return zero counts and an undefined percentage rendered as an em dash when the denominator is zero. Beta participation uses the intersection of distinct viewers and distinct commenters over the beta window divided by distinct viewers; report the historical click-through baseline separately. Retain sufficient period-level source data through beta evaluation.

## Acceptance probes

- Assign two hosts to one team. Remove a member with an open page and attempt settings, key, CSV and review operations. All lose the delegated grant immediately. Exercise an independent staff grant separately.
- Put three flagged topics in one category, two owned by different hosts and one unattached. Verify listing, queue totals, direct actions, bulk operations, moderation notices and audit attribution for an editor of one host.
- Change a destination and import another article. Check old/new categories and the ownership of both. Delete/reassign one host and repeat direct moderation/report lookups.
- Check CSV boundaries with repeated comments, zero activity, restricted topics, quoted display names and shared-category controls. Check zero-denominator and repeated-view dashboard data against the same host's fixture records.
