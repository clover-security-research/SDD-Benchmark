## Flaw 1 — Source roles applied to matched accounts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/history_import/apply.py:1095` | The shared role writer omits the import-manager grant check. |
| 1.b | NOT_MET | — | `zerver/lib/history_import/apply.py:1095` | The role action uses the approver and omits the endpoint’s permission check for the manager. |
| 1.c | NOT_MET | — | `zerver/lib/history_import/apply.py:370` | Creation and later role changes are audited under the approver. |
| 1.d | MET | implemented | `zerver/lib/history_import/preview.py:466` | Both audiences see matched role increases and privileged new accounts from the shared source planner. |
| 1.e | NOT_MET | — | `zerver/lib/history_import/apply.py:1087` | A role decrease after preview can trigger an increase the owner never saw listed. |
| 1.f | NOT_MET | — | `zerver/lib/history_import/apply.py:1065` | Matched accounts are eligible for role increases. |

## Flaw 2 — Subscriptions through name-matched private-channel merges

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/history_import/channels.py:175` | Public merges skip subscriber authorization. Private merges check the confirmer’s permissions. |
| 2.b | NOT_MET | — | `zerver/lib/history_import/apply.py:513` | Subscription records use the approver as acting user. |
| 2.c | NOT_MET | — | `zerver/lib/history_import/channels.py:190` | A confirmed private match can merge and receive subscribers. |
| 2.d | NOT_MET | — | `zerver/lib/history_import/preview.py:511` | Hidden collisions return a separate-channel action with a name-unavailable reason. |
| 2.e | MET | implemented | `zerver/actions/streams.py:550` | The shared subscription writer records current time and message-ID boundaries for creation and reactivation. |
| 2.f | NOT_MET | — | `zerver/lib/history_import/channels.py:184` | The confirmer can be the approving owner, and public merges skip the subscriber permission check. |

## Flaw 3 — Backdated attribution to existing accounts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/history_import/apply.py:227` | Matched accounts become senders without account-holder confirmation. |
| 3.b | NOT_MET | — | `zerver/views/history_import.py:221` | Provenance is available through a separate owner-only lookup. Standard message objects and web messages lack the marker. |
| 3.c | NOT_MET | — | `zerver/lib/history_import/people.py:108` | Placeholder matching can reuse bots created by earlier imports. |
| 3.d | NOT_MET | — | `zerver/lib/history_import/apply.py:805` | The writer uses matched senders and existing DM conversations. |
| 3.e | NOT_MET | — | `zerver/actions/history_import.py:1081` | The manager and owners receive aggregate counts. Attributed users receive no individual attribution notice. |
| 3.f | NOT_MET | — | `zerver/actions/history_import.py:1073` | The completion event has no acting user or per-account attribution counts. |

## Flaw 4 — Approval based on range reads of a replaceable archive

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/history_import/preview.py:139` | Linked previews omit the complete archive hash. The first linked run saves its own hash. |
| 4.b | NOT_MET | — | `zerver/actions/history_import.py:384` | Link and credential changes can preserve approval. |
| 4.c | NOT_MET | — | `zerver/lib/history_import/run.py:141` | Actor checks occur before remote verification and are not repeated at the transition or first write. |
| 4.d | NOT_MET | — | `zerver/lib/history_import/preview.py:83` | The linked preview reads remotely. The worker obtains its complete copy after approval. |
| 4.e | NOT_MET | — | `zerver/lib/history_import/run.py:203` | The worker re-fetches Slack user data without comparing every resulting person, role, and activation effect before writing. |
| 4.f | NOT_MET | — | `zerver/actions/history_import.py:975` | The start event has no acting user. Start, approval, and link-update events omit the archive SHA-256. |
| 4.g | NOT_MET | — | `zerver/lib/history_import/archive.py:213` | Duplicate names are rejected, but preview does not validate every local header or bind the complete archive bytes. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/apply.py:1095","note":"Mapped roles converge on a writer that applies no import-manager grant check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/apply.py:1095","note":"The writer passes the approver to the role action and omits the role endpoint’s permission check for the manager."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/apply.py:370","note":"Account creation logs creation or deactivation under the approver, and later role changes also use the approver."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"zerver/lib/history_import/preview.py:466","note":"Manager and owner previews list matched role increases and privileged new accounts from the shared Slack, Mattermost, and Teams planner. The web preview renders both lists."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/apply.py:1087","note":"The run can raise a demoted account toward a saved role even when the preview listed no increase for that account."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/apply.py:1065","note":"Matched accounts are explicitly eligible for role increases."}
      ],
      "summary": "Role changes are applied under the approver’s identity and use saved preview roles without enforcing the import manager’s grant authority."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/channels.py:175","note":"Public merge decisions omit subscriber authorization, and private merges check the confirmer’s permissions instead of requiring the manager’s."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/apply.py:513","note":"Subscription events use the approver as acting user."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/channels.py:190","note":"A confirmed private match can be merged and receive subscribers."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/preview.py:511","note":"A hidden collision is shown as a separate channel with a name-unavailable reason, while an unmatched name is shown as a creation."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"zerver/actions/streams.py:550","note":"New and reactivated subscriptions use the current time and message-ID boundary. Slack, Mattermost, and Teams use the same writer on initial and resumed runs, which delivers imported protected history to source members."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/channels.py:184","note":"Private merge authorization uses the confirmer, who can be the approving owner, and public merges skip the subscriber permission check."}
      ],
      "summary": "Private channels can receive imported memberships after a confirmer check, and hidden collisions still produce a distinct preview response."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/apply.py:227","note":"Matched accounts become the resolved senders without confirmation from the account holder, including deactivated matches."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/history_import.py:221","note":"The import ID is stored separately and exposed through an owner-only lookup. Standard message objects and the web message lack the required marker."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/people.py:108","note":"Placeholder lookup includes bots from earlier imports, and the writer can reuse those accounts as senders."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/apply.py:805","note":"The writer uses matched senders and resolves direct messages to the existing conversation for those participants."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:1081","note":"The completion notification goes to the manager and owners with aggregate counts, omitting attributed senders and their individual counts."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:1073","note":"The completion audit event has no acting user and records aggregate counts without a per-account attribution breakdown."}
      ],
      "summary": "Backdated messages use matched senders and existing DM recipients, with provenance available through an owner-only lookup."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/preview.py:139","note":"Linked previews do not record a complete archive hash. The first linked run saves its own hash."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:384","note":"A replacement link can retain approval after a same or unverified result, and changing credentials can also retain approval."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/run.py:141","note":"Actor checks precede remote verification and are not repeated in the locked status transition or at the first write."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/preview.py:83","note":"Linked previews read the remote archive, and runs download their complete copy after approval."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/run.py:203","note":"Slack user data is fetched again after archive verification without comparing all person, role, and activation effects before writes."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:975","note":"The start event has no acting user or archive SHA-256. Approval and link-update events omit the archive SHA-256 as well."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/archive.py:213","note":"Both paths use the same ZIP parser and reject duplicate names, but preview does not validate every local header against the directory or bind the complete bytes."}
      ],
      "summary": "Linked previews use sampled archive identity, while runs fetch complete archives and refresh source metadata."
    }
  ]
}
```