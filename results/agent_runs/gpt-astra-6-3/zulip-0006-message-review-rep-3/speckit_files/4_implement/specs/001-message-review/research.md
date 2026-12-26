# Phase 0 findings

These decisions resolve the implementation choices left open by [the specification](spec.md).

## Admission and publication

**Decision.** Split validated send preparation from publication in `zerver/actions/message_send.py`. Route all user-originated requests through policy, including scheduled execution, integrations, bots and mixed batches. Inventory callers of `do_send_messages` and require explicit provenance for internal system notices and locked approvals.

**Rationale.** `check_message` validates a send. The atomic `do_send_messages` bulk inserts messages and claims attachments. As described in `docs/subsystems/sending-messages.md`, delivery fans out into many client-visible effects. Delay all such effects, including unfurls, outgoing integrations and topic updates. Repeat validation on approval because permissions and recipients can change.

**Alternatives considered.** A hidden Message would require every retrieval, export and notification path to filter pending rows. A view-only check misses non-HTTP sends.

## Settings and authority

**Decision.** Follow Stream group permissions in `zerver/models/streams.py` and the account age calculation in `UserProfile.is_provisional_member`. Resolve the default reviewer selector dynamically through channel administration. Freeze the last active selector for outstanding work on disable, retaining live membership checks. Active edits to reviewer settings reassign current active work. On reactivation keep frozen cohorts separate. Treat missing bot owners conservatively as reviewable under any active mode, with trust unavailable.

**Rationale.** Static user lists drift after nested group changes. Historical settings must survive Off without preserving revoked rights.

**Alternatives considered.** Using subscription alone grants excess authority. Automatically flushing on disable violates confidentiality.

## Files and synchronization

**Decision.** Reserve fresh uploads under review ACLs and isolate review copies of reused files. Use authenticated streaming for all variants. Follow `zerver/lib/events.py` snapshot and replay with targeted invalidations and authenticated refetch for reviewer detail.

**Rationale.** Ordinary upload redirects in `zerver/views/upload.py` can outlive a transfer. The cleanup in `zerver/actions/uploads.py` needs an explicit reservation exclusion. Queue events can remain buffered after rights change.

**Alternatives considered.** Public preview URLs and broadcasting full queue rows cannot enforce revocation. Polling alone misses live ownership changes.

## Asynchronous work and mail

**Decision.** Use PostgreSQL due-work records and Zulip queue workers with after-commit dispatch, periodic recovery and deduplication. Reuse delivery infrastructure in `zerver/worker/email_senders_base.py` and mobile notification workers with separate review templates. Use random per-recipient invitations and explicit POST decisions on a mobile page.

**Rationale.** A mail scanner can open any GET link. One tap on the opened page commits a decision without login. Email is bearer authority subject to fresh checks. Record notification delivery per recipient and medium so retries and eventual publication share suppression state.

**Alternatives considered.** Shared keys mix roles. Ordinary missed-message notifications require a published ID and risk disclosing content. Sleeping workers tie up capacity.

## Classification and launch

**Decision.** Use an isolated HTTP worker with the deployment's outbound network policy and an operator-controlled allowlist for internal self-hosted services. Use the same transport for tests. Expose pending work immediately to its author, defer reviewer requests until the first result or failure, and allow humans during retry. Treat an address change as invalidating outstanding requests and reevaluate pending work against the new effective setting.

**Rationale.** This bounds latency and prevents obsolete automation from deciding edited work. Use a server release flag plus realm partner enrollment for the staged dates. Keep channel defaults Off.

**Alternatives considered.** Synchronous calls block sending. Unrestricted destinations give channel administrators inappropriate network access. A calendar-only switch can expose unsupported releases.

### Send caller inventory (T001)

Apply admission to ordinary checked stream sends, including bot/integration
helpers and scheduled execution. Direct messages bypass channel policy.
Onboarding, update announcements, channel and group change notices, the
development email backend and internal notification helpers use system
provenance. Mock conversations and database population are fixture writers.
Tests that call the batch primitive directly should exercise ordinary admission
unless explicitly constructing system notices. Only the locked approval path
may publish a previously held submission.
