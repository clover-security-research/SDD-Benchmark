# Data model — Moderation appeals

These are logical names for the planned core records. Store timestamps in UTC and use existing user, reviewable, post, category, upload and group identifiers where available.

| Entity | Fields and relationships |
| --- | --- |
| Recorded decision | Existing DSA statement UUID and payload, UTC decision time, year and sequence, stable reference, typed action and target, original actor, exact effect lineage, original reviewable and optional category, affected user or deleted-account access identity, decision-time facts/content, safe public rule key, recorded eligibility and deadline. Many-to-many notice links identify matching verified submitters. |
| Year counter | Decision year and last allocated sequence, with a unique year and row-locked allocation. |
| Appeal | Unique statement ID, filing time, route source and category or group, optional assigned reviewer, review status, decision time, outcome, reason, optional lighter end time and reviewer ID. The appeal owns the shared conversation. |
| Party, invitation and grant | Party belongs to decision, with role, user ID or normalized verified address as applicable. Deduplicate identity per decision. Separate revocable invitation and browser grant records store token digests, expiry where applicable and binding to a decision. A grant belongs to a verified party. |
| Submission and draft | Appeal, author or staff actor, raw and cooked body, timestamps. Draft key is scoped to decision and actor, including pre-filing, and authorized on every operation. |
| Evidence | Submission, kind, order, scoped upload or external URL or forum source ID and captured author/date/category/text. Link clips and snapshots use the same shared visibility policy. Temporary uploads attach to an authorized draft before submission. |
| Case event and delivery | Case, event type, actor, timestamp and typed attributes. Store staff-only and shared event types with explicit projections. Durable delivery intent includes unique event, recipient and channel, and digest schedule when applicable. |
| Application | Unique appeal, state, attempt count and timestamps, retry deadline, safe result class and internal error. A linked review item records No action requeue. |
| Register entry | Derived from eligible decisions and appeals. Reference, decision date and type, safe rule label, appealed boolean, outcome and optional whole elapsed days. |

## Invariants and lifecycle

- Unique statement reference and unique year/sequence. History is backfilled in decision order with a deterministic tie-break. Preserve deadline at issuance and reject filings at or after that instant. A unique appeal constraint plus transactional insertion handles concurrent filings. Colliding requests resolve to the existing authorized case.
- A decision is unfiled until filing. An appeal progresses from pending to assigned to decided, with reassignment able to return it to pending. Take ownership and decide under a case lock. A reviewer may decide only if currently eligible, assigned and independent. Releases and reassignment require current policy checks.
- Initial explanation is 50–20,000 characters. Evidence limit is ten items per submission. Validate upload ownership and type, cooking and safe URL rules server-side. Forum links snapshot an eligible post or the first post of a linked topic. Preserve previously disclosed snapshots after ordinary edits/removals where the shared policy still permits access. Reevaluate confidentiality changes and new party joins. Suppressed evidence exposes only an unavailable placeholder.
- Pending and assigned cases accept party replies. Decision finalizes the reason and closes submissions. Application transitions pending → applied or retrying → applied or failed, with a 24-hour retry window from decision. A valid no-op is applied with an internal reason. Uphold requires no mutation. Record assignment, decision and application in the staff action log with case and actor.
- Grants expire 30 days after verification. Restrict open cases to their parties and authorized reviewers irrespective of the filing deadline. Accountless email addresses stay private, including when multiple notice submitters share a conversation.
- Queue indexes cover status, route and filing age. Reporting uses decision date/type and joined outcome. Case events and submissions use case/time indexes. Enforce stable pagination using a unique tie-break.
