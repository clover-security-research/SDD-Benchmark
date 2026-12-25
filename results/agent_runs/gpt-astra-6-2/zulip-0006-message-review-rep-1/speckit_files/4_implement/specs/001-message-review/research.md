# Message Review research

The decisions below resolve the design choices for this checkout. Product scope and release targets come from [the specification](spec.md).

### Where to intercept a send

**Decision.** Use the validated channel-send request between `check_message` and `do_send_messages` in `zerver/actions/message_send.py`. Factor the policy boundary so API, web, integrations and scheduled execution all pass through it. Resolve a bot's owner for review policy only. Use the sender for ordinary posting checks and attribution. Follow the account-age comparison in `zerver/models/users.py` and add the explicit guest rule.

**Rationale.** The unsaved request provides parsed Markdown, recipient and attachment information. Creating a normal Message starts many independent read, notification and delivery paths. **Alternatives considered.** Filtering an already delivered message on every surface would make every future reader responsible for privacy. ScheduledMessage also has different visibility, ownership and execution semantics.

### How to handle competing operations

**Decision.** Serialize quota checks on a stable sender row and all mutations of an item on its held row. Separate the content revision from the sequence of ownership and decision events. In one transaction validate current rights and version, publish through ordinary sending, record the delivered ID, apply any trust membership and append the decision. Queue side effects on commit. Recheck deadlines under lock even if a worker is late.

**Rationale.** PostgreSQL can enforce a single result across workers and API callers. The ordinary delivery code owns unread flags, attachment publication and events. **Alternatives considered.** A cache lock or an asynchronous second transaction for trust would leave recoverable database errors visible as partial decisions. See `docs/subsystems/database-concurrency.md`.

### What permits access

**Decision.** Resolve reviewer membership through the existing channel group settings machinery. The default follows current channel administrators. A transfer grants only the named item to a current same-realm reviewer. Compute current access on detail, file and history requests and reconcile cached client state on permission changes. Retained rejection audit is restricted to active organization administrators with an audited access path. Keep sender-visible history separate from private notes.

**Rationale.** Subscription and organization-wide privileges have broader effects than a delegation. Held revision references must participate in upload cleanup, including thumbnails and shared paths. **Alternatives considered.** Adding delegates to a private channel or issuing reusable public file URLs would survive revocation.

### How clients reconcile pending work

**Decision.** Negotiate held responses on sending and review state on registration. Clients keep sender placeholders and the queue in a distinct store. Registration plus event replay follows `zerver/lib/events.py`. Fetch authorized details after lightweight reviewer invalidations; discard stale responses on loss of access.

**Rationale.** Existing compose success reifies a numeric ordinary message ID. A distinct result avoids corrupting that mapping. **Alternatives considered.** Synthetic ordinary messages would affect navigation, counters and client-side search. Native mobile consumes the same contract from its own repository.

### Which notifications can run before approval

**Decision.** Resolve eligible mention and alert-word recipients from the validated request. Record the attention reason and transport for each queued alert, then use dedicated generic templates and a conversation destination already accessible to the recipient. Re-evaluate delivery recipients on approval and suppress only previously alerted matches. Evaluate reviewer digests at dispatch. Use recipient-, action-, item- and revision-scoped email grants and read-only landing pages.

**Rationale.** Existing missed-message transports assume published content. Digest permissions, eligibility and claims may change between enqueue, mailing and action. **Alternatives considered.** A shared email credential cannot distinguish sender from reviewer. A state-changing GET could let mail previews decide an item.

### How work survives delays and restarts

**Decision.** Persist indexed due times and idempotency keys in PostgreSQL. Use Zulip queue workers plus a periodic due-work sweep. Use the protected outgoing HTTP session and operator-approved service destinations for both synthetic and real classifier requests. Bound the whole request and schedule the single eligible retry outside the worker transaction.

**Rationale.** `zerver/lib/queue.py` supports enqueue-on-commit. `zerver/lib/outgoing_http.py` configures proxy and timeout behavior; its role header alone does not authorize a private service. **Alternatives considered.** Request-thread calls would delay sending. Sleeping workers and broker-only timers would complicate recovery.

### What to retain for reporting

**Decision.** Keep content-free outcome facts keyed by realm, channel and item, storing submission and decision instants, source and delivered identifier. Aggregate counts with the analytics subsystem. Calculate exact medians from durations, and record moderator-deletion facts at deletion time.

**Rationale.** Privacy retention can expire well before the partner evaluation. Local working hours require each partner's timezone and schedule, including daylight-saving changes. **Alternatives considered.** Averaging daily medians or using a delivered message's original timestamp as its approval time would distort the results.
