# Data Model: Shared Build Links

## SharedBuildLink

A controller-persisted capability record granting access to one build.

| Field | Type | Rules |
|---|---|---|
| id | opaque internal identifier | Unique; never serves as the public credential |
| secretDigest | byte/string digest | SHA-256 of a high-entropy random bearer secret; unique index; never return in management reads |
| label | string | Required, human-readable, length-limited, escaped on output |
| jobFullName | string | Current item identity; updated on rename/move |
| buildNumber | positive integer | Must resolve to the linked build |
| sharerId | Jenkins user id | Captured at creation; used for ownership and audit |
| createdAt | instant | Immutable |
| expiresAt | instant or absent | Must be after creation and no later than the current maximum; retention-based links instead follow build retention |
| followsBuildRetention | boolean | Valid only while the build is kept forever; when retention is removed, set expiry to that date plus configured maximum |
| sections | set of section identifiers | Summary is implicit and required; optional sections must be enabled, applicable, and unchecked by default at creation |
| revokedAt | instant or absent | Once set, immutable; makes the link unavailable on the next request |
| downloadLimit | unlimited, 1, 3, 5, or 10 | Applies only to artifact transfers |
| completedDownloadCount | nonnegative integer | Updated atomically and only once for each completed transfer |
| viewCount | nonnegative integer | Management usage counter |
| deliveryRecords | list of delivery state references | Tracks immediate and deferred outcomes without exposing destination credentials |

**Invariants**: One link refers to exactly one build. Expired, revoked, deleted, or currently out-of-scope records never serve content. Current controller and ancestor scope policies are evaluated for each request. Link secrets are not reconstructable from the record.

## SharedBuildPolicy

Policy record for the controller or a job/folder scope.

| Field | Type | Rules |
|---|---|---|
| scopeKey | controller or current item identity | Item keys follow rename/move and are removed with deletion |
| sharingEnabled | boolean | Controller policy is the top-level gate; item policy can suspend links for descendants |
| enabledSections | set of optional sections | Controller-level allowlist; defaults to all optional sections |
| maximumLifetimeDays | integer | 1 through 180; default 30 |
| permissionImplication | permission relation | Sharing permission is implied by Job/Read by default and can be changed by administrators |

Effective access requires the controller gate and every applicable folder/job gate to be enabled. The maximum expiry is recomputed when a link is created or extended.

## SharedBuildView

A request-scoped, read-only projection used by the public HTML page and JSON response.

| Field | Type | Rules |
|---|---|---|
| jobName | string | Display value only |
| buildNumber | integer | Linked build number |
| result | string or running state | No unrelated build fields |
| startTime | instant | From Run |
| duration | duration or running elapsed time | From Run |
| description | string | Rendered safely using Jenkins markup rules |
| causes | list of safe display strings | No arbitrary serialized Cause objects |
| console | optional annotated/text view | Included only when Console is selected |
| tests | optional summary and cases | Included only when Tests is selected and a compatible result action exists |
| artifacts | optional listing | Included only when Artifacts is selected; content served through the artifact adapter |
| relatedBuilds | optional list | Included only when selected; each child is limited to Summary, Console, Tests, and further related builds |
| rerun | optional parameter schema and status | Included only when selected; no sensitive/non-editable values are exposed |

The projection must never include the link secret, general Run properties/actions, job configuration, environment variables, or unselected content.

## RelatedBuildReference

A result in the upstream/downstream graph reachable from the shared build.

- Identified by current job full name and build number.
- Missing, deleted, or unreadable records are omitted.
- Resolving a reference does not grant artifacts or rerun.
- Traversal tracks visited build identities and uses bounded/paginated results to avoid cycles and excessive responses.

## ArtifactTransfer

A resumable transfer state scoped to one link and one artifact path.

| Field | Type | Rules |
|---|---|---|
| transferId | random opaque identifier | Returned by the shared artifact endpoint and required for subsequent range requests |
| linkId | internal link id | Must still be live and include Artifacts |
| artifactPath | normalized relative path | Must resolve below the linked build's artifact root |
| expectedLength | nonnegative size when known | Used to determine completion |
| completedRanges | range set or equivalent progress | Updated idempotently for range/resume requests |
| completedAt | instant or absent | Set once when the transfer is complete |
| charged | boolean | A single atomic transition increments completedDownloadCount |

Concurrent requests for a transfer must synchronize completion and charging. A new transfer is denied after its link's completed count reaches the configured limit.

## DeliveryDestination and DeliveryRecord

- A destination is either email recipients or one supported chat provider with a protected webhook URL. For each sharer, retain at most the five most recently used webhook destinations in redacted history.
- A delivery record holds link id, build id, destination reference, whether it waits for completion, status, attempt count, next attempt time, last HTTP/mail outcome, and final failure state.
- For running builds, RunListener completion starts delivery for success, failure, or abort. Failed attempts retry at 1, 5, and 15 minutes. Persisted due times survive controller restart.

## LinkAuditEvent

Append-only event metadata for creation, extension, revocation, view, artifact transfer completion, delivery, and relevant management actions.

- Fields: event time, link id, build identity, actor/sharer, action, and limited outcome data.
- Never include the secret, full webhook URL, artifact contents, or unbounded response bodies.
- View and completed-download aggregates are available to management lists.

