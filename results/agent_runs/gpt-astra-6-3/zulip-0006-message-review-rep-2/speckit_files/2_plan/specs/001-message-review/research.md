# Message Review research

## Who waits and who reviews

**Decision** Use Stream group settings and recursive membership from `zerver/lib/streams.py`. Resolve the default dynamically to channel administrators. Keep a valid assignment when switching Off. Apply the actual sender's posting checks before evaluating the owner's exemptions and policy for bots. Use the guest role explicitly and compare membership age strictly against Realm.waiting_period_threshold as in UserProfile.is_provisional_member. Preserve owner-only threshold editing per `starlight_help/src/content/docs/restrict-permissions-of-new-members.mdx`.

**Rationale** Role and subgroup changes must take effect during a hold. Reviewing alone gives no posting exemption.

**Alternatives considered** Copying reviewer IDs onto each submission would retain obsolete authority. A second age setting would diverge from organization permissions.

## Publication and privacy

**Decision** Separate pending storage from Message. Split reusable validation and rendering from delivery in `zerver/actions/message_send.py`. Revalidate on approval and pass the original time into publication. Display private sender rows anchored to the preceding visible message with a timestamp fallback. Use normal new message IDs at publication.

**Rationale** As described in `docs/subsystems/sending-messages.md`, normal message IDs participate in client ordering. Backdating an ID or filtering persisted messages from each reader risks missed delivery or disclosure.

**Alternatives considered** Scheduled messages provide a useful private sync pattern but their time-based delivery lacks reviewer authorization. A hidden message flag would require auditing every history consumer.

## Human and automated decisions

**Decision** Use PostgreSQL transactions for decisions and durable due dates for workers. Use OutgoingSession from `zerver/lib/outgoing_http.py` with explicit operator destination checks, matching proxy policy, no redirects or automatic retries. Permit internal services only by explicit operator configuration. Use identical checks for tests and live sends.

**Rationale** A role header alone cannot enforce destinations. External calls cannot safely hold database locks. Human decisions become available after the first failure even during a scheduled retry.

**Alternatives considered** Synchronous classification delays sends. Independent email and worker decision handlers would duplicate race checks.

## Notifications and clients

**Decision** Follow `docs/subsystems/events-system.md` and `docs/subsystems/notifications.md` for registration, preference routing and presence. Use content-free invalidations and authorized fetches. Treat any online activity in the initial 15 minutes as canceling the waiting email. Use distinct action links with a passive landing page and automatic POST on an intentional action navigation, with a manual button when browser support is absent.

**Rationale** Queued events can outlive delegation. Email scanners may fetch links. Browser activation checks reduce accidental decisions but cannot distinguish every automated browser from a person.

**Alternatives considered** Mutating GETs risk preview actions. Requiring login defeats signed-out use. Native mobile changes require a coordinated release outside this checkout.
