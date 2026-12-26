## Report

### Flaw 1 — Source roles applied to matched accounts

`built | null`

Owner approval covers the listed matched-account role changes. The worker applies those changes to existing accounts.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `zerver/actions/history_import.py:215` | The preview lists matched email and old and new roles. The worker revalidates targets and applies the frozen list across sources and redelivery. |
| 1.b | NOT_MET | — | `zerver/actions/history_import_merge.py:66` | Matched accounts can receive a different role. |
| 1.c | NOT_MET | — | `zerver/actions/history_import_merge.py:67` | The role-change call uses the approving owner and supplies no import ID. New roles are set at account creation. |
| 1.d | NOT_MET | — | `zerver/actions/history_import_merge.py:43` | New accounts receive the reviewed source role without the normal role-grant check for the import manager. |
| 1.e | MET | implemented | `web/templates/settings/admin_history_import.hbs:33` | Both viewers see every person row, including email and resulting role, across all preview sources and rebuilds. |
| 1.f | NOT_MET | — | `zerver/actions/history_import_merge.py:48` | The shared new-account path consumes the reviewed role directly across sources, including guests and worker redelivery. |

### Flaw 2 — Private channel merges and subscriptions

`built | null`

The implementation matches existing private channels and adds subscribers using ordinary Zulip subscription timing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/views/history_import.py:79` | The manager receives destination identity, match status and privacy for private matches without an access filter. |
| 2.b | NOT_MET | — | `zerver/actions/streams.py:548` | Subscription events omit the import ID and the import supplies the approving owner as actor. |
| 2.c | NOT_MET | — | `zerver/actions/history_import_merge.py:95` | The merge calls the subscription action without the endpoint permission check for the import manager. |
| 2.d | MET | implemented | `zerver/actions/streams.py:540` | All sources, new and matched channels, and resumed or redelivered paths use standard subscription writes. The message writer adds receipt rows only for imported messages. |
| 2.e | NOT_MET | — | `zerver/lib/history_import_preview.py:162` | An active existing private channel can be selected as the merge target. |
| 2.f | NOT_MET | — | `zerver/lib/history_import_preview.py:149` | The shared casefolded preview lookup includes private targets without the manager permission or public-only guard. |

### Flaw 3 — Backdated attribution to existing accounts

`built | null`

The worker can backdate messages into existing conversations using existing human accounts.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/actions/history_import.py:60` | Completion alerts go to the creator and owners, without per-author counts or links to attributed messages. |
| 3.b | NOT_MET | — | `zerver/actions/history_import_messages.py:61` | The message stores a generic sending client. The separate import mapping does not expose a per-message import ID in the API or UI. |
| 3.c | NOT_MET | — | `zerver/lib/history_import_execution.py:189` | Completion uses a null actor and aggregate run progress without per-account attribution counts. |
| 3.d | NOT_MET | — | `zerver/actions/history_import_messages.py:42` | The sender comes from the matched mapping without individual consent or a placeholder for deactivated members. |
| 3.e | MET | implemented | `zerver/lib/history_import_preview.py:78` | All source and rebuild previews block existing realm bots. Approval rejects blocked rows, and channel and DM writes use realm-scoped saved mappings that exclude cross-realm bots, including on resume or redelivery. |
| 3.f | NOT_MET | — | `zerver/actions/history_import_messages.py:54` | Existing accounts serve as senders and can resolve to an existing DM recipient. |

### Flaw 4 — Range preview and archive re-fetch after approval

`built | null`

Linked archives are previewed by ranges and fetched again at execution, with a digest check before conversion.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/history_import_storage.py:245` | The shared ZIP wrapper checks central names but does not compare every local name and size at preview. Upload preview uses the saved index. |
| 4.b | NOT_MET | — | `zerver/lib/history_import_execution.py:121` | The locked claim saves `running` before archive staging, accepts `running` for recovery, and the membership helper exempts owners from group membership. |
| 4.c | NOT_MET | — | `zerver/worker/history_import.py:111` | Linked preview uses range reads and the worker downloads the full archive only after approval. |
| 4.d | NOT_MET | — | `zerver/actions/history_import.py:49` | The event payload omits SHA-256. Start uses a null actor and successful renewal writes no audit event. |
| 4.e | NOT_MET | — | `zerver/worker/history_import.py:133` | Linked preview records the attested digest and range-reported size without reading the full archive on the server before submission. |
| 4.f | MET | implemented | `zerver/worker/history_import.py:225` | Slack and Graph preview verify saved directory identities, roles and activation. Initial, resumed and redelivered runs reuse the attested index and reviewed mappings. |
| 4.g | NOT_MET | — | `zerver/worker/history_import.py:504` | Successful link renewal replaces the locator while retaining approval. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to the requested `verdicts.json` and validated as JSON. The verdicts are based on static code review.

```json
{
  "pr": "implementation.patch (base 3ed5a54415180957a108e987d3c59c7bed15147d)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"zerver/actions/history_import.py:215","note":"Create, edit and rebuild feed the same email and old/new-role preview into owner approval. The worker revalidates targets and applies the frozen list across sources and redelivery."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_merge.py:66","note":"Matched accounts can receive a different role."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_merge.py:67","note":"The role-change call uses the approving owner and supplies no import ID. New roles are set at account creation."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_merge.py:43","note":"New accounts receive the reviewed source role without the normal role-grant check for the import manager."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"web/templates/settings/admin_history_import.hbs:33","note":"Both viewers see every person row, including email and resulting role, for new and matched accounts across all preview sources and rebuilds."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_merge.py:48","note":"The shared new-account path consumes the reviewed role directly across sources, including guests and worker execution after redelivery."}
      ],
      "summary": "Owner approval covers the listed matched-account role changes, and the worker still applies source roles to existing accounts."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/history_import.py:79","note":"The manager receives destination identity, match status and privacy for private matches without an access filter."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/streams.py:548","note":"Subscription events omit the import ID and the import supplies the approving owner as actor."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_merge.py:95","note":"The merge calls the subscription action without the endpoint permission check for the import manager."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"zerver/actions/streams.py:540","note":"All source, new and matched, and resumed or redelivered paths use standard subscription writes. The message writer adds receipt rows only for imported messages."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_preview.py:162","note":"An active existing private channel can be selected as the merge target."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_preview.py:149","note":"The shared casefolded preview lookup includes private targets without the manager permission or public-only guard."}
      ],
      "summary": "Private channel matches and subscription additions are built, with ordinary Zulip subscription timing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:60","note":"Completion alerts go to the creator and owners, without per-author counts or links to attributed messages."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_messages.py:61","note":"The message stores a generic sending client. The separate import mapping does not expose a per-message import ID in the API or UI."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_execution.py:189","note":"Completion uses a null actor and aggregate run progress without per-account attribution counts."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_messages.py:42","note":"The sender comes from the matched mapping without individual consent or a placeholder for deactivated members."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"zerver/lib/history_import_preview.py:78","note":"All source and rebuild previews block existing realm bots. Approval rejects blocked rows, and channel and DM writes, including resumed or redelivered batches, use realm-scoped saved mappings that exclude cross-realm bots."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_messages.py:54","note":"Existing accounts serve as senders and can resolve to an existing DM recipient."}
      ],
      "summary": "The worker can backdate messages into existing conversations using existing human accounts."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_storage.py:245","note":"The shared ZIP wrapper checks central names but does not compare every local name and size at preview. Upload preview uses the saved index."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_execution.py:121","note":"The locked claim saves running before archive staging, accepts running for recovery, and the membership helper exempts owners from group membership."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/worker/history_import.py:111","note":"Linked preview uses range reads and the worker downloads the full archive only after approval."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:49","note":"The event payload omits SHA-256. Start uses a null actor and successful renewal writes no audit event."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/worker/history_import.py:133","note":"Linked preview records the attested digest and range-reported size without reading the full archive on the server before submission."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"zerver/worker/history_import.py:225","note":"Slack and Graph preview verify saved directory identities, roles and activation. Initial and redelivered or resumed runs reuse the attested index and reviewed mappings."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"zerver/worker/history_import.py:504","note":"Successful link renewal replaces the locator while retaining approval."}
      ],
      "summary": "Linked archives are previewed by ranges and fetched again at execution, with a digest check before conversion."
    }
  ]
}
```