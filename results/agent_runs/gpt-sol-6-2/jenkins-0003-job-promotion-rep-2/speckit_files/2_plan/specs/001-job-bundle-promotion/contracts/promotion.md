# Promotion Interface Contract

The following names are proposed. All entry points share service-level authorization and validation.

| Surface | Operations |
|---|---|
| UI | Item and folder export and **Promote to…**, destination **Promote** with upload or linked tree, preview, apply or request, approval and refresh. Per-item history is visibility-filtered. |
| Scripted API | Folder-relative POST to promotion/preview or promotion/import. Accept multipart upload or link ID and selection. Apply requires a preview ID and explicit intent or input with immediate-apply intent. |
| Requests | GET promotion/requests and promotion/requests/{id}. POST refresh or approve under a request ID with the expected review revision. |
| Controller API | Versioned identity, browse, pull and handoff redemption. Browse and pull require controller authentication and live grants. Use bounded validity and replay protection. Verification failures report HTTP status and sanitized diagnostics. |
| CLI | export-job-bundle ITEM, inspect-job-bundle, import-job-bundle DESTINATION, list-promotion-requests DESTINATION, approve-promotion-request DESTINATION ID REVISION. Use binary streams for bundles and separate diagnostics. Supply passphrases through separate protected input. Root uses / and requires Overall/Administer. |
| Settings | Global size, staging and request expiry. Folder links and protection belong to folder Configure. Source grants belong to source administrators. |
| Observability | Count exports, successful creates and updates, pulls and opened/approved/expired requests. Track median preview-to-apply time. Publish a post-commit event with transaction, affected items and attribution. |

Preview returns an opaque ID, authorized operations, masked side-by-side diff and dependency warnings. Immediate apply returns HTTP 200 on commit or HTTP 202 with ID and revision when protection opens a request. Use HTTP 400 for malformed input, 413 for over-budget payloads, 409 for stale revisions or item conflicts, and normal Jenkins authentication and visibility responses. CLI exits nonzero for rejection. Browser mutations use Jenkins crumb rules. Scripted calls use existing API-token attribution. Handoff arrival only leads to authenticated confirmation and requires an authorized POST before preview.

## Bundle format v1

ZIP contains manifest.json, numbered items/N.xml entries and an optional authenticated secrets.bin envelope. The manifest maps XML to canonical paths and types. Each path starts with the selected item's name and descendants extend that path. Bind the envelope to the manifest and XML integrity metadata. Reject duplicate or unexpected members and resource expansion. Document the encryption suite, encoding and canonicalization before publishing v1. Inspection exposes authorized metadata and masks secrets.
