# Message Review data model

These are proposed Django models and relations. PostgreSQL owns lifecycle and authorization-relevant state. The existing `Message`, `UserMessage`, subscription and search relations represent published conversations.

## Configuration

| Owner | Fields and rules |
| --- | --- |
| Stream | Review policy (off by default, guests, new members, everyone), reviewer permission group (default resolves to channel administrators), nullable skip-review group, classifier mode (inherit by default, override, disabled), optional classifier service FK. Validate referenced groups and services against the stream's realm. An active policy requires a reviewer group other than Nobody. Override requires a service. |
| Realm | Nullable default classifier service. Each service has an ID, realm, name and destination. Server configuration controls allowed internal destinations. Reuse the realm's waiting period and current group membership. |
| UserProfile | Reviewer push and digest preferences. Use ordinary recipient notification preferences for personal/group mentions and alert words. |
| Server setting | Maximum pending items per sender, default 20. Evaluate only when admitting a hold. |

Policy settings affect new submissions. Authorize settings writes as channel or realm administrator and record old/new values with actor in the realm audit log. Derive reviewer eligibility dynamically from group membership. Evaluate exemptions using the bot owner for a bot send while preserving the bot as the message sender.

## Held item, revisions and activity

| Relation | Stored fields and invariants |
| --- | --- |
| Held item | Independent primary key, realm, stream, sender, sending client, server submission time, current revision number, lifecycle state, nullable claimer, claim start and last activity, latest classifier summary and revision, decision time, actor kind and optional user, decision source, optional private rejection reason, approved message reference. Realm, stream and sender must agree. A unique nullable reference connects one approval to one ordinary message; later normal deletion must preserve the approval record. |
| Held revision | Unique (item, monotonically increasing revision); author, created time, topic, Markdown, rendered content and rendering version. Submission creates revision 1. Every successful edit creates one complete replacement revision and invalidates older decision inputs. Editing preserves claim and submission time. |
| Revision attachment | Unique (revision, attachment); references the ordinary upload object after validating sender access. A file may also belong to other revisions, scheduled messages or published messages. Retain held-only references during unclaimed upload cleanup. Enforce access on originals, thumbnails and inline media through current item rights. |
| History | Item, ordered sequence, timestamp, action, actor kind/user, decision source, relevant revision, previous/new owner, optional transfer note, verdict/error or reason. Append once in the mutation transaction. Render separate reviewer and sender projections, omitting reviewer-only notes and internal diagnostics from sender history. |
| Realm audit | Settings changes, decisions keyed by held ID and attribution, and trust membership changes using existing audit machinery. Store metadata and identifiers so content purges can leave the operational audit intact. |

A delegated claim confers access to one item while its owner remains an eligible reviewer somewhere in the realm. Claims, attachments and projections confer no channel subscription. Recheck item and realm permissions on every read, download and mutation, including mail actions. Limit retained rejected content to authorized audit surfaces.

## Transitions and consistency

| Starting state | Operation and guard | Result |
| --- | --- | --- |
| New | Existing send and topic checks pass; policy applies and capacity is available | Pending, unclaimed. Serialize count-and-insert on the sender row so concurrent sends respect capacity. |
| Pending | Channel reviewer claims available item | Pending, claimed; record owner and activity time. A claimer's activity renews the inactivity deadline. |
| Pending, claimed | Owner releases, realm admin releases, owner loses eligibility, or 30 minutes of inactivity elapse | Pending, available. Clear owner and revoke delegated access. |
| Pending, claimed | Owner transfers to another current realm reviewer with optional note | Change owner, reset claim times, record both parties and revoke prior delegated rights. |
| Pending | Sender edits or withdraws | New revision or final withdrawn state. Withdrawal releases capacity and claim. |
| Pending | Reviewer decides current revision (implicitly claims if available); classifier returns a current permitted decision | Approve or reject once. Human decisions on claimed items require ownership. Stale edits or resolved items return the current state. |
| Pending | Submission reaches 14 days, including claimed items | Final expired state with rejection reason “Expired”. Enforce deadline under the item lock even if the job runs late. |

Lock the item and recheck state, revision, rights, claim and deadlines before mutating. Use database time consistently for deadline comparisons. On approval revalidate posting as the original sender, then create the ordinary message with the original client/time, claim its current attachments and finalize the item in one transaction. Failed delivery leaves the item pending. Approve & trust includes membership creation in this transaction. Lock the stream when first creating its named trusted-senders group and assign channel administrators as its managers. Disallow role-group mutation. Process each bulk selection in its own transaction. Emit changes after commit to current recipients; send removal or force resynchronization for users who lost access.

Index pending rows by (stream, submission time, ID), (claimer, submission time, ID) and sender, with deadline indexes for claim lapse, expiry and purge. Derive counts from the same pending selection as queue listing. Include delegated items once and keep a separate unclaimed selection for digest eligibility. Order timestamp ties by held ID.

## Asynchronous records and retention

- Schedule work durably with an idempotency key and due time. Classifier work records service, item, revision and attempt. Recheck version and state before sending or applying a result. A connection or server failure gets one retry after 30 seconds; time out at 10 seconds. Keep verdict, reason or safe error in history.
- Persist a content-free alert ledger by item, recipient, trigger and delivery channel. Deduplicate deliveries and consult the ledger when generating ordinary publication notifications so a newly eligible trigger is still delivered. Store neither held excerpts nor filenames in push/email tasks.
- Record the once-only sender reminder and per-reviewer, per-notification-type last dispatch time. Workers recheck offline duration, pending state, current rights and unclaimed status as applicable, then atomically reserve delivery before enqueueing. Digest content is a projection at mailing time.
- Store only a digest of each random email capability, scoped to recipient, realm, item, content revision and permitted actions. Recheck current rights and ownership; a finalized link resolves to a minimal outcome/time receipt. The bearer value stays out of history, audit and logs.
- A due job purges rejected or expired payloads 30 days after decision, including revision bodies, attachment links, rendered copies, private payloads embedded in history or queued jobs. Delete underlying files only after checking all surviving references, including other held items. Withdrawn payloads can be cleared after withdrawal; compose restoration uses the initiating client's last copy. On publication remove redundant held content while retaining metadata/history needed for status and reporting.
- Derive daily realm metrics from submission and decision timestamps, state and decision source. Track approvals' published identifiers and subsequent moderator deletion events for the GA evaluation. Preserve content-free outcome records after purge and separate partner working-hours cohorts from all-day operational aggregates.
