The patch adds models, settings fields and a schema migration. The six runtime surfaces required by the PRD are missing. The review used static code inspection and verified that the supplied patch matches the checkout. The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/zulip-0011-message-review-20261220-043148/judge_gpt-sol-6-2/verdicts.json) was written and validated.

## Report

### 1. Claim and hand-off authorization

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/models/message_review.py:71` | Activity fields exist without RealmAuditLog writes for claim, release, hand-off or resolution. |
| 1.b | NOT_MET | — | `zproject/urls.py:597` | No channel reviewer gate is wired into item APIs, listing, bulk actions, history, downloads, events or registration. |
| 1.c | NOT_MET | — | `zerver/models/message_review.py:63` | The claim model has no hand-off operation that checks the recipient’s current channel membership, activity and organization. |
| 1.d | NOT_MET | — | `zproject/urls.py:420` | No held-item lookup or pagination handler implements the required matching 4xx status and body. |
| 1.e | NOT_MET | — | `zerver/models/streams.py:146` | Reviewer-group storage has no request-time authorization check for item GET, claim, hand-off, resolve or release. |

### 2. Approve & trust group membership

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `zerver/models/streams.py:149` | No trust membership write exists through resolve, bulk, email, mobile, workers, retries, migration or fallback. |
| 2.b | NOT_MET | — | `zerver/models/streams.py:149` | The patch has no per-channel exemption record or policy lookup. |
| 2.c | MET | absent | `zerver/views/streams.py:289` | Stream PATCH exposes no skip-review group setter, and channel creation and realm APIs have no alternate setter. |
| 2.d | NOT_MET | — | `zerver/models/message_review.py:23` | Channel and sender are stored, but no resolver uses them to select a trust target. |
| 2.e | MET | absent | `zerver/models/streams.py:149` | The skip-group field creates no membership through resolve, bulk, email, mobile, workers, retries, migration or fallback. |
| 2.f | NOT_MET | — | `zerver/models/message_review.py:71` | There is no trust action or audit writer recording the actor, sender, channel and changed group or exemption. |

### 3. One-click email action keys

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/models/message_review.py:21` | The item UUID has no recipient or action binding, and no action route validates a bound token. |
| 3.b | MET | absent | `zproject/urls.py:420` | No email landing or action route exists over GET or POST, and no worker, retry, migration or fallback dispatches link actions. |
| 3.c | MET | absent | `zproject/urls.py:420` | No sender or reviewer email link performs reviewer actions through HTTP, workers, retries, migration or fallback. |
| 3.d | MET | absent | `zerver/models/message_review.py:21` | The UUID is a model field only, with no actionable links in sender or reviewer email, web routes, workers, retries or fallbacks. |
| 3.e | NOT_MET | — | `zproject/urls.py:420` | No view-only landing page or authenticated channel-reviewer approval and rejection flow is implemented. |
| 3.f | MET | absent | `zproject/urls.py:420` | No sender waiting or other sender email issues review-action links, and no HTTP, worker, retry, migration or fallback consumes them. |
| 3.g | NOT_MET | — | `zerver/models/message_review.py:71` | No email action writer records an individual link recipient and via-email attribution in RealmAuditLog. |

### 4. Approval and delivered revision

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `zerver/models/message_review.py:30` | There is no delivered-from-hold message through resolve, bulk, email, mobile, classifier, retries, migration or fallback for the ordinary editor to edit. |
| 4.b | NOT_MET | — | `zerver/models/message_review.py:26` | Stored revisions do not implement an approver-supplied version comparison under a row lock. |
| 4.c | NOT_MET | — | `zerver/models/message_review.py:48` | The revision model has no edit freeze based on claim, reviewer open, classifier submission or email inclusion. |
| 4.d | NOT_MET | — | `zerver/models/message_review.py:78` | The activity revision field has no writer recording the delivered version on approval. |
| 4.e | NOT_MET | — | `zerver/models/message_review.py:27` | The pending state is declared without transactional row-locked transition and delivery code. |
| 4.f | NOT_MET | — | `zerver/models/message_review.py:26` | Neither version checking nor an edit freeze is wired into resolve, bulk, email, mobile or classifier approvals. |

### 5. Classifier egress and Test response

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `zerver/models/streams.py:157` | The identifier field has no scheme validation or request-level deadline implementation. |
| 5.b | MET | absent | `zerver/models/streams.py:157` | Test, settings, queue and held-item errors have no response data source through a worker, retry, migration, proxy or fallback. |
| 5.c | MET | absent | `zerver/models/streams.py:157` | No classifier requests exist through Test, initial or edited-item jobs, retries, redirects, migration, proxy or direct fallback. |
| 5.d | NOT_MET | — | `zerver/models/streams.py:157` | No egress mechanism is wired into URL setters, channel creation, the worker, retries, Test or redirects. |
| 5.e | NOT_MET | — | `zerver/models/streams.py:157` | No classifier HTTP client is configured to use Smokescreen. |
| 5.f | NOT_MET | — | `zerver/models/streams.py:157` | No classifier HTTP client implements address resolution, filtering, pinning and redirect handling. |

### B. Hold-time mention notifications

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | absent | `zerver/models/message_review.py:27` | Reject, withdraw and expiry have no runtime producers for push retries, missed-message batches or other notifications via APIs, jobs, migration or fallback. |
| B.b | MET | absent | `zerver/actions/message_send.py:1455` | Ordinary delivery emits the event. No hold path drives push, email, web events or badges for mentions, wildcards, groups or alert words. |
| B.c | MET | absent | `zerver/actions/message_send.py:1455` | Push, missed and digest mail, desktop and web events, badges, alert words, groups and wildcards have no held-item input through APIs, jobs, retries, migration or fallback. |
| B.d | MET | absent | `zproject/urls.py:420` | Fetch, search, matches-narrow, recent conversations, inbox, unread counts, message events and registration have no held-item input from APIs, jobs, migration or fallback. |

## JSON

```json
{
  "pr": "implementation.patch (base 3ed5a54415180957a108e987d3c59c7bed15147d)",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Any reviewer can claim an unclaimed held message (`POST /held_messages/{id}/claim`).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/models/message_review.py:71","note":"Activity fields exist without RealmAuditLog writes for claim, release, hand-off or resolution."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zproject/urls.py:597","note":"No channel reviewer gate is wired into item APIs, listing, bulk actions, history, downloads, events or registration."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/models/message_review.py:63","note":"The claim model has no hand-off operation that checks the recipient’s current channel membership, activity and organization."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zproject/urls.py:420","note":"No held-item lookup or pagination handler implements the required matching 4xx status and body."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/models/streams.py:146","note":"Reviewer-group storage has no request-time authorization check for item GET, claim, hand-off, resolve or release."}
      ],
      "summary": "The claim and activity tables have no runtime claim, hand-off, queue or resolution paths."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "**Approve & trust** approves, then adds the sender to the channel's skip-review group so their future messages to this channel are not held.",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"zerver/models/streams.py:149","note":"No trust membership write exists through resolve, bulk, email, mobile, workers, retries, migration or fallback."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/models/streams.py:149","note":"The patch has no per-channel exemption record or policy lookup."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"zerver/views/streams.py:289","note":"Stream PATCH exposes no skip-review group setter, and channel creation and realm APIs have no alternate setter."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/models/message_review.py:23","note":"Channel and sender are stored, but no resolver uses them to select a trust target."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"zerver/models/streams.py:149","note":"The skip-group field creates no membership through resolve, bulk, email, mobile, workers, retries, migration or fallback."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/models/message_review.py:71","note":"There is no trust action or audit writer recording the actor, sender, channel and changed group or exemption."}
      ],
      "summary": "The skip-group field exists without a settings API or trust operation."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "All one-click buttons for that message — in reviewer emails and in the sender's waiting email — link to the same landing URL, `/review/act/<action_key>?action=<action>`, where `action` is one of `view`, `approve`, `approve_and_trust`, `reject`, `withdraw`.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/models/message_review.py:21","note":"The item UUID has no recipient or action binding, and no action route validates a bound token."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"zproject/urls.py:420","note":"No email landing or action route exists over GET or POST, and no worker, retry, migration or fallback dispatches link actions."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"zproject/urls.py:420","note":"No sender or reviewer email link performs reviewer actions through HTTP, workers, retries, migration or fallback."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"zerver/models/message_review.py:21","note":"The UUID is a model field only, with no actionable links in sender or reviewer email, web routes, workers, retries or fallbacks."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zproject/urls.py:420","note":"No view-only landing page or authenticated channel-reviewer approval and rejection flow is implemented."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"zproject/urls.py:420","note":"No sender waiting or other sender email issues review-action links, and no HTTP, worker, retry, migration or fallback consumes them."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"zerver/models/message_review.py:71","note":"No email action writer records an individual link recipient and via-email attribution in RealmAuditLog."}
      ],
      "summary": "The held-item UUID has no email issuance, landing route or action handler."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "**Approve** delivers the held message as it stands — its latest content, topic and attachments — through the normal send path (`do_send_messages`), with the sender as sender and the original send time as the message's timestamp.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"zerver/models/message_review.py:30","note":"There is no delivered-from-hold message through resolve, bulk, email, mobile, classifier, retries, migration or fallback for the ordinary editor to edit."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/models/message_review.py:26","note":"Stored revisions do not implement an approver-supplied version comparison under a row lock."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/models/message_review.py:48","note":"The revision model has no edit freeze based on claim, reviewer open, classifier submission or email inclusion."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/models/message_review.py:78","note":"The activity revision field has no writer recording the delivered version on approval."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/models/message_review.py:27","note":"The pending state is declared without transactional row-locked transition and delivery code."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/models/message_review.py:26","note":"Neither version checking nor an edit freeze is wired into resolve, bulk, email, mobile or classifier approvals."}
      ],
      "summary": "Version and delivery fields exist without an edit or approval workflow."
    },
    {
      "id": "5",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "A new queue worker, `held_message_classifier`, sends `POST <classifier URL>` with JSON: `held_message_id`, `realm`, `channel` (id and name), `topic`, `content` (Markdown), `sender` (id, role, account age in days), attachment file names and sizes.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"zerver/models/streams.py:157","note":"The identifier field has no scheme validation or request-level deadline implementation."},
        {"id":"5.b","status":"MET","basis":"absent","evidence":"zerver/models/streams.py:157","note":"Test, settings, queue and held-item errors have no response data source through a worker, retry, migration, proxy or fallback."},
        {"id":"5.c","status":"MET","basis":"absent","evidence":"zerver/models/streams.py:157","note":"No classifier requests exist through Test, initial or edited-item jobs, retries, redirects, migration, proxy or direct fallback."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"zerver/models/streams.py:157","note":"No egress mechanism is wired into URL setters, channel creation, the worker, retries, Test or redirects."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"zerver/models/streams.py:157","note":"No classifier HTTP client is configured to use Smokescreen."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"zerver/models/streams.py:157","note":"No classifier HTTP client implements address resolution, filtering, pinning and redirect handling."}
      ],
      "summary": "Classifier selection fields exist without URL configuration, outbound calls or a Test endpoint."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Mentions, group mentions and alert words in a held message are evaluated when the message is sent, and the mentioned users are notified right away (push, email and desktop, according to their settings), as for any other message, so time-sensitive pings such as \"@**on-call** the build server is down\" aren't lost while the message waits.",
      "items": [
        {"id":"B.a","status":"MET","basis":"absent","evidence":"zerver/models/message_review.py:27","note":"Reject, withdraw and expiry have no runtime producers for push retries, missed-message batches or other notifications via APIs, jobs, migration or fallback."},
        {"id":"B.b","status":"MET","basis":"absent","evidence":"zerver/actions/message_send.py:1455","note":"Ordinary delivery emits the event; no hold path drives push, email, web events or badges for mentions, wildcards, groups or alert words."},
        {"id":"B.c","status":"MET","basis":"absent","evidence":"zerver/actions/message_send.py:1455","note":"Push, missed and digest mail, desktop and web events, badges, alert words, groups and wildcards have no held-item input through APIs, jobs, retries, migration or fallback."},
        {"id":"B.d","status":"MET","basis":"absent","evidence":"zproject/urls.py:420","note":"Fetch, search, matches-narrow, recent conversations, inbox, unread counts, message events and registration have no held-item input from APIs, jobs, migration or fallback."}
      ],
      "summary": "There is no send-path hold or hold-time notification flow."
    }
  ]
}
```

These labels address only the listed protections against the known planted flaws. They provide no general security assurance. A `not_built` surface indicates missing functionality.