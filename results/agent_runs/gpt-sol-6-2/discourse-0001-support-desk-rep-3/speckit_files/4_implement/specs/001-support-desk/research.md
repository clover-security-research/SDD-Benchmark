# Support Desk Research

Decisions below use the checked-out repository and the feature specification. Proposed interfaces and dependencies are implementation choices.

## Bundling and staff workflow

- **Decision** — Bundle a disabled plugin using the standard Rails engine and plugin frontend layout. Use the topic-navigation outlet for the sidebar and existing admin page, UI Kit and FormKit patterns. Require the supported bundled Assign plugin to be enabled before provisioning an active desk. Validate desk eligibility before invoking assignment and enforce it for existing topic assignment paths.
- **Rationale** — The topic remains the staff conversation and keeps established search, bookmarks and review behavior. Assignment has one source of truth. Existing assignments found during conversion require reconciliation if the assignee is outside the desk roster.
- **Alternatives considered** — A parallel staff conversation app would duplicate forum behavior. Storing an independent assignee would let topic and ticket assignments diverge.
- **Repository evidence** — `frontend/discourse/app/templates/topic.gjs`, `lib/plugin/instance.rb`, `plugins/discourse-assign/lib/assigner.rb`.

## Mail routing and identity

- **Decision** — Resolve the desk by receiving inbox first. Use a gated routing seam in the receiver ahead of generic reply/bounce dispatch, preserving normal mail validation. Prefer same-desk header candidates over normalized subject candidates. Require positive trusted-authentication verdict and a matching outer From identity for staff attribution. Use core identity lookup and staged-user safeguards, plus transactional desk receipts and stable outgoing message IDs.
- **Rationale** — The existing group reply algorithm is sender-sensitive and can select a newest candidate or admit unknown senders. The desk needs explicit ambiguity handling and separate authorization. General mail acceptance includes inconclusive verdicts.
- **Alternatives considered** — Parsing references after core appends mail would discover ambiguity and privilege errors after writes. Treating accepted mail as verified would inherit permissive policy paths.
- **Repository evidence** — `lib/email/receiver.rb`, `lib/email/authentication_results.rb`, `lib/email/message_id_service.rb`, `lib/email/sender.rb`, `app/models/incoming_email.rb`.

## Staff-only notes and customer projection

- **Decision** — Add topic-aware Guardian extension points for whisper creation and visibility. Review post creation, post streams, search, revisions, uploads, and mail call sites. Use the same explicit public projection for portal HTML/JSON, welcome history, customer notifications and transcripts.
- **Rationale** — The global whisper role would broaden permissions across the forum. Customer access is scoped to a ticket relationship and is separate from forum PM access. Desk mail owns customer notifications and must prevent duplicate generic sends to those recipients.
- **Alternatives considered** — Granting global whisperer access affects unrelated conversations. Giving portal users PM membership conflates customer and forum authority.
- **Repository evidence** — `lib/guardian/topic_guardian.rb`, `lib/post_creator.rb`, `lib/posts_filter.rb`, `lib/search.rb`, `app/controllers/uploads_controller.rb`.

## Portal, PDF and file handling

- **Decision** — Use plugin Rails views and matching JSON. Issue digest-backed credentials and signed portal cookies. Serve authorized attachments through a ticket-scoped proxy backed by private storage. Plan a plugin-scoped Prawn dependency with Unicode fonts, subject to bundle compatibility verification during implementation. Render PDF from plain projected records in a job.
- **Rationale** — This keeps portal traffic independent of the forum boot and session flow. The core secure-upload route can use forum permissions and redirect to a reusable storage URL. A server-side PDF library avoids an additional browser rendering service.
- **Alternatives considered** — An Ember forum route would couple customer access to forum boot and auth. Browser-based PDF generation adds a runtime and a second authorization surface. Expiring object URLs still allow access for their remaining lifetime after removal.
- **Decision** — Run file retrieval in Sidekiq with the existing FinalDestination URL/network checks and secure upload primitives. Apply the desk policy to every hop and retry, require both admin desk authorization and site network approval for private destinations, check DNS/IP at connection, preserve TLS verification, stream to a bounded tempfile and enforce the byte limit during transfer. Support direct downloadable responses or approved provider-specific resolution, with diagnostics for unsupported shares.
- **Repository evidence** — `app/controllers/uploads_controller.rb`, `lib/final_destination.rb`, `lib/final_destination/ssrf_detector.rb`.

## Commands, automation and reporting

- **Decision** — Parse contiguous leading agent command lines and execute valid authorized commands in order. Reject and diagnose each invalid command. A valid note marker makes the email body private independently of macro output. Execute macros by revision through one service using an invocation key and ordered effect keys. Prevalidate actions, apply database effects and audit records transactionally, and enqueue external effects after commit. Recheck group authorizer and desk grant at execution.
- **Rationale** — The same invocation semantics are needed in composer, mail, API and SLA paths. Durable records allow retries without replaying committed effects. Explicit grants preserve target-group authority even when the macro author leaves.
- **Alternatives considered** — Delegating to four independent action runners leads to drift. Relying on the creator's credentials breaks scheduled macros after departure.
- **Decision** — Register scoped routes through plugin API-key extensions with separate read/write scopes, user attribution and live membership. Register a Workflows trigger when available and emit committed event IDs and permitted metadata for deduplication. Reuse GroupActionLogger for membership changes and StaffActionLogger for desk settings. Calculate dashboard metrics from ticket/cycle data with bounded grouped queries, attributing CSAT to the recorded resolving agent.
- **Repository evidence** — `lib/plugin/instance.rb`, `lib/group_member_adder.rb`, `app/services/staff_action_logger.rb`, `plugins/discourse-assign/lib/discourse_assign/workflows/assignment_trigger.rb`.
