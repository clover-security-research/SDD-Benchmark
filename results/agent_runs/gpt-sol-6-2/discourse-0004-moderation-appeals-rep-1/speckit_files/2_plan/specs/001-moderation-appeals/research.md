# Research — Moderation appeals

## Decision identity and rollout

**Decision** — Extend `DsaStatementOfRecord` at the action boundary in `Reviewable#perform`. Record the acting moderator, action lineage, decision facts and originating category before enqueueing messages that reference the statement. Add an explicit No action closure for a reported post with links to all applicable `Dsa::Notice` records. Keep chat and disabled-feature fallback through `lib/dsa/appeal_instructions.rb`.

**Rationale** — Classification can occur later and `classified_by_id` may identify a different moderator. Notice `post_id` points to the staff message. Current decision notification paths can run before the statement exists, so build or enqueue qualifying notices after commit. Allocate yearly references using a per-year database counter and unique key. For cutover, stage the schema, backfill by UTC decision timestamp and statement UUID, coordinate the final catch-up with statement writers, then enable new allocation and enforce completeness. Keep existing DSA recording available outside the brief coordinated cutover. Six digits allow 999,999 references per year. Detect approaching exhaustion operationally.

**Alternatives considered** — Deriving the actor from classification, using mutable review history as the case identifier, and assigning live references before the historical range is reserved.

## Restricted authentication and email grants

**Decision** — Issue a distinct browser appeal session only after normal authentication succeeds. Cover SessionController, OmniAuth and the supported password, second-factor, passkey, email and DiscourseConnect completion paths. Use an early server request boundary and minimal appeals boot payload, and recompute eligibility and current suspension each request. Use DSA notice verification patterns for six-digit codes, email normalization, generic responses and rate limits. Separate appeal challenges and browser grants from notice submission tokens. Private invitations bind a recipient grant to a case after verification of their own email.

**Rationale** — The regular current-user provider rejects suspended users and is used for ordinary requests and other credentials. Retain that guard, including for API and user API keys, and keep appeal sessions out of ordinary messaging and session exchange. Existing suspension invalidates regular sessions. Challenge issuance and redemption bind decision, authorized email or invitation, browser and purpose. Use a short challenge TTL, limit attempts and atomically consume the challenge. Store digests of high-entropy invitations and grants and enforce the 30-day absolute lifetime on each request.

**Alternatives considered** — Relaxing the ordinary current-user provider, treating the public reference as a credential, and sharing the DSA notice submission verification token.

## Conversation and evidence

**Decision** — Use appeal-owned submissions and reuse FormKit's composer control, Discourse cooking and safe external previews. Give uploads private tenant-scoped storage outside the local webroot or private object storage, and authorize each read through the case. Store forum snapshots after a shared visibility check. Recheck on reads and new party joins and suppress restricted snapshots and identifying metadata.

**Rationale** — Ordinary drafts, PMs, quote fetches and secure uploads rely on general account, topic or post access. The case needs accountless participation, case-only drafts and protection with secure uploads disabled. A dedicated case preview path can use existing Onebox URL validation while resolving forum links only through the snapshot flow. Generate party pages, HTML and notifications from one restricted projection and exclude author metadata where it would identify protected moderators.

**Alternatives considered** — A staff PM as the conversation, standard post-bound secure uploads, and live embeds of forum evidence.

## Routing and application

**Decision** — Reuse core category moderation group resolution and fall back to the appeals group when no independent category reviewer is eligible. Check current permissions at every staff operation. Capture exact action identity at issuance and compare it under the relevant target lock before applying a change, with ordinary moderation writers using the same locking and lineage discipline. Adapt existing unsuspend, unsilence, unhide and recover operations. Commit effects, application audit and durable notification intent together.

**Rationale** — Similar timestamps and current target state can correspond to different moderation actions. A superseded, expired or independently reversed action can resolve successfully as a recorded no-op. Transient failures retry through a durable attempt record for 24 hours. Queue re-entry for No action creates or reuses a current eligible review item and links the appeal while preserving the closed item. Recover-and-hide is atomic, with broadcasts deferred until commit and later independent topic visibility protected.

**Alternatives considered** — Replaying a saved state blindly, opening the old resolved review item in place, and issuing staff decisions through existing reviewable resolution actions.

## Reporting and configuration

**Decision** — Build one allowlisted reporting projection and use it for both the filtered register and admin CSV. Publish standardized community-rule labels from a finite translated mapping with a generic fallback. Use UTC decision years and whole elapsed days from filing to decision. Apply admin-only policy to settings, export and dashboard even when reusing admin report components.

**Rationale** — Existing DSA rule ground and explanation are free text. Existing admin reports include staff access. SQL aggregates provide filed counts, overturn percentage among decided appeals and median filing-to-decision by decision type. Keep recorded deadlines and eligibility immutable. When appeals are disabled, close new filing and invitation issuance and hide public reporting, while preserving authorized resolution and follow-up for open appeals on sites where DSA reporting remains enabled. Keep the register toggle shared by public register and matching export.

**Alternatives considered** — Exporting DSA payloads directly, maintaining two filter implementations, and hiding open cases during a settings change.
