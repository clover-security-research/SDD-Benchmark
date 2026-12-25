# Phase 0 research

## Decision provenance

**Decision** — In app/models/reviewable.rb capture target, actor, contact, content revision and category before perform dispatch, persist only with successful DsaStatementOfRecord.record!, then render decision notices after commit. Carry the reference explicitly into Dsa::AppealInstructions and deferred mail. Update rule projection on classify!.

**Rationale** — Actions can delete their targets before recording. Statements use UUIDs, many per reviewable. classified_by_id denotes classification, which may happen later.

**Alternatives considered** — Looking up the latest statement by account confuses parallel actions. For history, match exact action history and version records only. Mark missing data unavailable and require admin provenance reconciliation from audit records before assignment if independence cannot be established.

## Notice outcomes

**Decision** — Bind notices explicitly during staff review. Resolve content_url as a local post and confirm the target. Use a dedicated ReviewableDsaNotice for No action, with internal statement attributes kept separate from external reporting eligibility.

**Rationale** — app/models/dsa/notice.rb stores the intake PM in post_id. A separate review satisfies the required statement reviewable_id and can return to pending.

**Alternatives considered** — Automatically joining every notice with a matching URL can admit unrelated reporters. Treating the PM as evidence exposes contact details.

## Access

**Decision** — Use a restricted browser session after usual authentication. Coordinate SessionController#login_error_check, Auth::Result, Users::OmniauthCallbacksController and Auth::DefaultCurrentUserProvider. For visitors adapt Dsa::RequestNoticeVerification normalization, throttling and job pattern with separate case-bound challenges.

**Rationale** — Login checks and subsequent user resolution both exclude suspended users. A notice submission token proves neither case membership nor consent.

**Alternatives considered** — A general suspension exception exposes unrelated endpoints. A public reference plus arbitrary email would let register readers join.

## Conversation and disclosure

**Decision** — Use dedicated rows, private storage and separate projections for parties, reviewers and statistics. Reuse PrettyText with restricted cooking, disable mentions, dynamic embeds and automatic link expansion. Render one sanitized evidence snapshot per item.

**Rationale** — Guests lack forum identities. Topic membership and live oneboxes cannot guarantee frozen content or shared visibility.

**Alternatives considered** — Shadow users and PM topics introduce search, mail and notification paths outside case authorization. Use ordinary external preview rendering only after safe retrieval through FinalDestination::HTTP with URL validation at each hop, bounded time and size, no credentials and sanitized output.

## Routing and application

**Decision** — Snapshot Category#moderating_groups at routing, recheck actual membership at action time. Commit the ruling before a durable application attempt. Reuse system moderation operations with exact action guards.

**Rationale** — PostDestroyer recovery can publish changes. Defer publication until final state, including combined recovery and hiding. A moderator may lose privileges while an appeal is pending.

**Alternatives considered** — Rolling back the ruling on application failure loses the result. Blind retries can clear a replacement sanction.

## Reporting policy

**Decision** — Use UTC decision years, inclusive rolling window computed with current settings, exact elapsed seconds divided by 86400, and a single relational projection. Include all statements in register, including historical and chat, with chat filing unavailable.

**Rationale** — Stable cohorts reconcile across browser time zones. The specification excludes chat filing but requests all recorded statements.

**Alternatives considered** — Filing-year grouping loses unappealed rows. Rounding before median biases short cases.
