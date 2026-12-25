# Phase 0 research

## Decision identity and rollout

**Decision.** Use a companion decision row for every statement, including pending classifications and chat. Allocate by UTC statement creation year and creation order with UUID as historical tie-breaker. Keep chat reference-only with email instructions. Treat each non-chat statement as a register entry even before filing.

**Rationale.** In app/models/reviewable.rb, perform runs the action before app/models/dsa_statement_of_record.rb records a UUID and optional classification. Capture actor, affected identity, source category, sanction and post revision before mutation. Persist only on success. Carry statement identity into deferred delivery through lib/dsa/appeal_instructions.rb. Late classification may fill missing rule fields without changing the deadline.

**Alternatives considered.** Reviewable IDs can group multiple actions. Classification time and classifier are unreliable proxies for decision time and actor. Replaying current post text would misrepresent history.

## Notice closure

**Decision.** Resolve content_url to a local target and require staff confirmation of linked notices for that target. Create a completed notice-specific Reviewable and statement with an explicit no-action discriminator. Keep it out of violation classification and violation submissions. Lock linked notices in ID order and issue one outcome per reporter.

**Rationale.** In app/models/dsa/notice.rb post_id identifies the staff PM. Statements require reviewable_id.

**Alternatives considered.** Reusing the receipt reference conflates reports with decisions. Treating dismissal as a terms violation corrupts reporting.

## Access and storage

**Decision.** Share the six-digit challenge logic in app/services/dsa/request_notice_verification.rb and verify_notice_email.rb with separate purpose and reference binding. Use dedicated case messages, grants, drafts and private attachments. Authorize shared and staff projections separately.

**Rationale.** app/models/dsa/notice_verification.rb provides Redis expiry, attempt bounds and atomic consumption. A public reference plus any verified mailbox intentionally permits reading sensitive shared evidence. Warn before joining and submitting. Never expose contact addresses or staff-only context.

**Alternatives considered.** Ordinary PM membership requires accounts and introduces discovery, author and notification paths. A notice token alone lacks case scope. Restricting verification to reporters breaks representation.

## Suspension and review

**Decision.** Preserve normal browser authentication and enforce live restricted access centrally. Separate approval from durable remedy progress. Use current category membership against the captured category and persist explicit reassignment.

**Rationale.** SessionController, Users::OmniauthCallbacksController, lib/auth/result.rb and lib/auth/default_current_user_provider.rb each gate suspension. UserSuspender.expire illustrates checking the original sanction timestamps. A reviewer can leave between claim and decision.

**Alternatives considered.** A UI redirect alone leaves API access. A single background job without persisted progress loses failure visibility. For legacy actions with uncertain authorship, keep intake available and block decisions until administrators establish provenance from logs.

## Reporting conventions

**Decision.** Use one UTC decision-year query and separate monthly filing cohorts for service targets. Count only overturns in the numerator, include modifications in decided totals, use exact elapsed seconds for medians and whole elapsed days for rows. Display no rate or median for zero decisions.

**Rationale.** Year-crossing appeals must reconcile across all annual surfaces. Public fields must use controlled rule labels.

**Alternatives considered.** Grouping by resolution year drops unfiled cases. Free-form rule explanations risk disclosing personal data.
