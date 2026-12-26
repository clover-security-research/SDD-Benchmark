# Phase 1 data model

## Policy and run identity

Global configuration stores enabled, implicitShare (default true), maxDays (1–180, default 30), enabledSections (all five initially), installation decision and policy revision. A job or any folder ancestor can deny sharing. Effective sections are the intersection of the original grant and current switches, with Summary invariant. Section switches suppress individual operations. A disabled source suspends the entire grant.

A persisted InvisibleAction assigns each participating Run a random UUID before publication. A location index maps UUID to current job full name and number. Verify the UUID on lookup. Missing or mismatched targets fail closed. RunListener deletion removes original grants and target edges, ItemListener handles whole subtrees even without per-run callbacks. Reconcile orphans before serving after restart.

## Grant

Store one XML record under JENKINS_HOME/shared-build-links per opaque audit reference using XmlFile atomic replacement. Generate 32 SecureRandom bytes encoded as unpadded base64url, check uniqueness and index by SHA-256 digest. Return the bearer once to the caller. Retain an encrypted Secret copy only while needed for pending delivery. Never use the bearer as a filename or management key.

Fields include reference, digest, original UUID, trimmed nonempty label, creator ID and display snapshot, creation instant, sections, deadline or retained flag, revokedAt/by, expiredAt, allowance (absent or 1/3/5/10), views, firstOpenedAt, completed count, transfers, related grants and deliveries. Persist changes before acknowledgement. Acquire policy read lock then per-link lock for mutations, exclusive policy lock for changes. Never hold locks over network I/O. Revalidate before starting a send, stream or queue operation. Deny access on persistence uncertainty.

- Default lifetime is min(7, maxDays). Compute preset deadlines in controller calendar days. Custom dates expire at the next local midnight after the selected day, within the policy's last allowed local date. Store instants. Extend only a live dated grant to a later permitted deadline.
- At each transition materialize elapsed expiry first, including while suspended. Explicit keep removes the deadline for unexpired, unrevoked grants. Release sets now plus current maximum. Reductions clamp outstanding dated deadlines, increases leave them alone. Journal policy and keep transitions with effective time for idempotent replay before reads after interruption.
- Revocation and expiry are terminal. Suspension overlays validity. Re-enable recomputes validity. Share again creates a fresh record without inherited recipients, counters, grants or pending work.
- Count each original HTML or original JSON open once. Polling uses separate endpoints. Weekly creation cohorts store totals, section and delivery counts and distinct first opens, with no identifiers in reports.

## Connections

An edge records upstream and downstream UUIDs. A link stores admitted target UUIDs. For each current node list recursive upstream and immediate downstream only. Traverse those same steps repeatedly to validate direct addresses. Exclude self, duplicates, deleted or suspended targets and paths through excluded nodes. On first admission check creator read and share rights on the target. Preserve admission after account loss while requiring live reachability and policy. Never display unresolved cause metadata. Related projections intersect original and target policy with Summary, Console and Tests.

## Transfer

A random transfer handle belongs to one grant, original archived path and immutable file version (size and backend version or content digest). Persist merged inclusive long byte intervals, in-flight lease and completion status. A fresh download gets a new handle. Resume reuses the same URL. Reject changed files, overlapping concurrent writers on one handle and invalid ranges. Use bounded streaming and checkpoint flushed chunks. Repeated bytes cannot increase coverage.

Reserve one remaining slot atomically before streaming. Require completed plus active reservations at most allowance. On disconnect release the reservation, retain coverage and reacquire on resume. At full coverage including successful empty responses commit completion and increment once under lock. Closed handles cannot replay a file. Recover stale reservations on restart. A crash between flush and durable commit can require retransmission of the last uncommitted interval. Unlimited links still count. Purge state with the grant.

## Delivery and retry

Each destination has ID, type, encrypted endpoint or address, timing, attempt count, due instant, state and sanitized failure category. Waiting becomes due on any terminal result or immediately if already complete. Claim due work once, recheck validity, then send. Success is terminal. After failures wait 1, 5 and 15 minutes respectively, then mark failed on attempt four. Cancel invalid pending work. Recover abandoned claims on restart. A private UserProperty holds five distinct encrypted webhook URLs in most-recent-first order.

A retry confirmation maps to link reference, original UUID, expiry, consumed flag and queue ID. Track queued, cancelled, running and finished via queue and run listeners. An opaque progress handle is valid only under that grant. The new run has its own identity and receives no automatic evidence grant.
