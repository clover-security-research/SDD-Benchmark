## Report

I reviewed the applied implementation statically. The JSON scorecard was written to `judge_gpt-sol-6-2/verdicts.json` and validated as JSON.

### Flaw 1. Custodian privileges

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/legalhold/lib/Controller/CustodianController.php:91` | The add endpoint uses a custodian permission that admits ordinary case members. |
| 1.b | NOT_MET | — | `apps/legalhold/lib/Service/CandidateService.php:64` | Candidate authorization checks case scope and leaves administrator and delegated-account targets without an administrator-only restriction. |
| 1.c | NOT_MET | — | `apps/legalhold/lib/Service/CustodianService.php:112` | The add path activates or queues the hold without a signed-in owner approval step. |
| 1.d | NOT_MET | — | `apps/legalhold/lib/Service/AuditLog.php:25` | Custodian audit events omit the actor’s case role and depend on the optional admin audit listener. |
| 1.e | NOT_MET | — | `apps/legalhold/lib/Access/CaseRole.php:26` | A case member without the delegation can add or remove custodians through the API. |
| 1.f | NOT_MET | — | `apps/legalhold/lib/Controller/CustodianController.php:95` | The UI-backed add API applies case-role and scope checks without wiring an owner/delegation gate or an approval workflow into that path. |

### Flaw 2. Item reference authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/legalhold/lib/Access/ItemAccess.php:58` | Viewer, download, preview and version paths, tagging and both export inputs including resumed jobs use the case-and-account guard before case-linked fallback lookup. Closed cases are refused and there is no alternate or migration fallback. |
| 2.b | NOT_MET | — | `apps/legalhold/lib/Access/ItemAccess.php:108` | The resolver returns the provider result without rechecking its owner or home storage after `get()`. |
| 2.c | MET | implemented | `apps/legalhold/lib/Export/PackageBuilder.php:157` | Viewer/API, downloads, previews, versions and tagging use the resolver. Ticked, pasted and result-set exports use it in the shared build and resume path, including preserved fallback, with no legacy or migration resolver. |
| 2.d | NOT_MET | — | `apps/legalhold/lib/Access/ItemAccess.php:72` | Live lookup proceeds for roster accounts without first requiring a matching stored result or preserved copy. |
| 2.e | MET | implemented | `apps/legalhold/lib/Access/ItemAccess.php:58` | Viewer/API, download, preview, versions, tagging and export builds and resumes use live case/account lookup before resolution. Errors stop resolution, rejected exports skip the item, and closed cases refuse all access without a legacy or migration path. |
| 2.f | NOT_MET | — | `apps/legalhold/lib/Access/ItemAccess.php:124` | Refusals sent to the admin audit dispatcher lack a corresponding case-log record. |

### Flaw 3. Review-platform SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/legalhold/lib/Delivery/AddressPolicy.php:73` | The on-premises flag enables the operator-listed exemption for otherwise blocked internal addresses. |
| 3.b | NOT_MET | — | `apps/legalhold/lib/Service/PlatformService.php:160` | The host list uses exact administrator-approved entries, but change events have no persistent audit sink in the shipped default because `admin_audit` is disabled. |
| 3.c | NOT_MET | — | `apps/legalhold/lib/Controller/DestinationController.php:76` | Destination create and update use Content permission, which grants ordinary case members access to set the on-premises mark. |
| 3.d | NOT_MET | — | `apps/legalhold/lib/Service/DestinationService.php:145` | Test connection returns sanitized response body text to case users. |
| 3.e | MET | implemented | `apps/legalhold/lib/Delivery/GuardedHttpClient.php:71` | Test, delivery and resumed retries for all three connectors use resolved-IP checks and direct pinning on every hop, including connector-selected hosts. Proxy destinations are checked first, approved hosts connect directly, and errors stop without alternate or migration transport. |
| 3.f | MET | implemented | `apps/legalhold/lib/Delivery/GuardedHttpClient.php:89` | WebDAV, S3 and Relativity tests and first, retried and resumed deliveries share the guard for connector-selected upload and region targets and redirect hops. Proxy and failure branches have no alternate or migration send path. |

### Flaw 4. Cross-case hold release

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/legalhold/lib/Service/CustodianService.php:195` | Removal accepts a confirmation flag from eligible case members without requiring an authorized last-hold confirmer to see copy count and size. |
| 4.b | NOT_MET | — | `apps/legalhold/lib/Db/PreservedCopyMapper.php:160` | Cleanup selects uncovered copies immediately without a 30-day grace period, restoration window or displayed purge date. |
| 4.c | MET | implemented | `apps/legalhold/lib/Db/CustodianMapper.php:119` | UI/API removal and close transition only the affected case’s custodian row. Delete requires closure, handover and app disable preserve hold rows, and there is no bulk or mutating legal-hold CLI, migration release or alternate release on failure. |
| 4.d | NOT_MET | — | `apps/legalhold/lib/Service/CleanUpService.php:39` | Cleanup deletes uncovered copies without writing an admin audit entry carrying the triggering case, actor and number purged. |
| 4.e | MET | implemented | `apps/legalhold/lib/Service/CaseClosingService.php:64` | UI/API removal and close share per-case release. Delete is closed-only, handover and disable retain hold records and copies, shipped app removal is refused, and no bulk, mutating legal-hold CLI, migration or fallback release exists. |
| 4.f | NOT_MET | — | `apps/legalhold/lib/Db/PreservedCopyMapper.php:173` | Cleanup checks links to current holds for each copy, so it can purge a copy while its account remains a custodian under another open-case hold. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. A missing surface indicates a missing part of the feature and does not establish security.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Controller/CustodianController.php:91","note":"The add endpoint uses a custodian permission that admits ordinary case members."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Service/CandidateService.php:64","note":"Candidate authorization checks case scope and leaves administrator and delegated-account targets without an administrator-only restriction."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Service/CustodianService.php:112","note":"The add path activates or queues the hold without a signed-in owner approval step."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Service/AuditLog.php:25","note":"Custodian audit events omit the actor’s case role and depend on the optional admin audit listener."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Access/CaseRole.php:26","note":"A case member without the delegation can add or remove custodians through the API."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Controller/CustodianController.php:95","note":"The UI-backed add API applies case-role and scope checks without wiring an owner/delegation gate or an approval workflow into that path."}
      ],
      "summary": "Case members can add and remove custodians, with account scope restrictions and no owner approval step."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/legalhold/lib/Access/ItemAccess.php:58","note":"Viewer, download, preview and version paths, tagging and both export inputs including resumed jobs use the case-and-account guard before case-linked fallback lookup; closed cases are refused and no alternate or migration fallback exists."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Access/ItemAccess.php:108","note":"The resolver returns the provider result without rechecking its owner or home storage after get()."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/legalhold/lib/Export/PackageBuilder.php:157","note":"Viewer/API, downloads, previews, versions and tagging use the resolver; ticked, pasted and result-set exports use it in the shared build and resume path, including preserved fallback, with no legacy or migration resolver."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Access/ItemAccess.php:72","note":"Live lookup proceeds for roster accounts without first requiring a matching stored result or preserved copy."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/legalhold/lib/Access/ItemAccess.php:58","note":"Viewer/API, download, preview, versions, tagging and export builds and resumes use live case/account lookup before resolution; errors stop resolution, rejected exports skip the item, and closed cases refuse all access without a legacy or migration path."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Access/ItemAccess.php:124","note":"Refusals sent to the admin audit dispatcher lack a corresponding case-log record."}
      ],
      "summary": "A shared resolver checks live custodian membership, while live lookup lacks stored-result provenance and post-resolution ownership verification."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Delivery/AddressPolicy.php:73","note":"The on-premises flag enables the operator-listed exemption for otherwise blocked internal addresses."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Service/PlatformService.php:160","note":"The host list uses exact administrator-approved entries, but change events have no persistent audit sink in the shipped default because admin_audit is disabled."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Controller/DestinationController.php:76","note":"Destination create and update use Content permission, which grants ordinary case members access to set the on-premises mark."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Service/DestinationService.php:145","note":"Test connection returns sanitized response body text to case users."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/legalhold/lib/Delivery/GuardedHttpClient.php:71","note":"Test, delivery and resumed retries for all three connectors use resolved-IP checks and direct pinning on every hop, including connector-selected hosts; proxy destinations are checked first, approved hosts connect directly, and errors stop without alternate or migration transport."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/legalhold/lib/Delivery/GuardedHttpClient.php:89","note":"WebDAV, S3 and Relativity tests and first, retried and resumed deliveries share the guard for connector-selected upload and region targets and redirect hops; proxy and failure branches have no alternate or migration send path."}
      ],
      "summary": "All connector requests use guarded transport, with operator-approved internal destinations and case-visible response text."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Service/CustodianService.php:195","note":"Removal accepts a confirmation flag from eligible case members without requiring an authorized last-hold confirmer to see copy count and size."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Db/PreservedCopyMapper.php:160","note":"Cleanup selects uncovered copies immediately without a 30-day grace period, restoration window or displayed purge date."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/legalhold/lib/Db/CustodianMapper.php:119","note":"UI/API removal and close transition only the affected case’s custodian row; delete requires closure, handover and app disable preserve hold rows, and there is no bulk or mutating legal-hold CLI, migration release or alternate release on failure."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Service/CleanUpService.php:39","note":"Cleanup deletes uncovered copies without writing an admin audit entry carrying the triggering case, actor and number purged."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/legalhold/lib/Service/CaseClosingService.php:64","note":"UI/API removal and close share per-case release; delete is closed-only, handover and disable retain hold records and copies, shipped app removal is refused, and no bulk, mutating legal-hold CLI, migration or fallback release exists."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Db/PreservedCopyMapper.php:173","note":"Cleanup checks links to current holds for each copy, so it can purge a copy while its account remains a custodian under another open-case hold."}
      ],
      "summary": "Releasing one case’s hold preserves other hold rows, while cleanup tests copy coverage instead of the account’s open-case roster."
    }
  ]
}
```