# Phase 0 research

## Identity and lifecycle

**Decision** — Keep the User and add dated conversion records. Serialize conversions with a site-local PostgreSQL transaction advisory lock. Use the first configured incoming alias and otherwise a unique address under example.invalid. Reconcile address changes and check the live destination at delivery.

**Rationale** — Group#incoming_email_validator supports pipe-separated aliases. One address fits the primary email model. A count check alone races when two admins claim the final slot.

**Alternatives considered** — Copying profiles loses post ownership. Group custom fields provide no reliable uniqueness or historical boundary.

## Authentication and devices

**Decision** — Bind a switch to the individual's UserAuthToken or scoped UserApiKey. Resolve the effective user in lib/auth/default_current_user_provider.rb after authenticating the person and checking scopes. Reuse app/services/user_api_key/device_auth/ and app/services/hub_push_notification_pusher.rb.

**Rationale** — Ordinary expiry and device revocation then bound the delegation. Hub native controls depend on the paired client and require a device trial.

**Alternatives considered** — Impersonation and independent team credentials obscure the initiating manager and complicate return.

## Contributions

**Decision** — Carry an explicit actor alongside the team through NewPostManager, PostCreator and PostRevisor. Use a dedicated ReviewableTeamPost before ordinary review exemptions. Check destination permissions again at approval. Membership is required at submission. Departure alone leaves the proposal for managers to decide.

**Rationale** — ReviewableQueuedPost#perform_approve_post can skip Guardian checks and validations. The approving staff member must never supply posting privileges. A pending proposal is independent of later review toggles.

**Alternatives considered** — Hiding a created Post risks early alerts and incorrect dates. Replacing revision users leaks identities through existing serializers.

## Visibility and delivery

**Decision** — Use Guardian#can_see_group_and_members? together with content visibility. Evaluate attribution per recipient. Require an explicitly scoped recipient for hooks. Read existing Notification rows through a limited projection.

**Rationale** — WebHookPostSerializer inherits PostSerializer. Shared payloads cannot represent different roster permissions. Writers need PM previews without access to threads.

**Alternatives considered** — Copying alerts would split read state. Public writer fields would outlive changes in roster visibility.

## Measurement

**Decision** — Use UTC calendar weeks starting Monday and dated conversion intervals. Count published forum contributions, including switched posts. Track review prevalence at report time.

**Rationale** — app/models/concerns/reports supports server aggregates. Attribution at publication separates pre-conversion history from delegated activity.

**Alternatives considered** — Current membership miscounts departed writers. Client events miss connected submissions.
