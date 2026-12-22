# Interface contracts

Proposed route names follow the existing application, integration and Space URL registries. All mutations validate server-side identities and permissions.

## Authoring and CI

| Surface | Request and result |
| --- | --- |
| Session `/api/workspaces/{workspace}/releases/` | GET paginated list with status, project, owner and target-date filters. POST name, version and target date returns new draft owned by caller. |
| `…/releases/{id}/` | GET full authorized authoring representation. PATCH metadata, targeting and editorial fields by field-level permission and state, including optimistic revision. Published content changes use correction action. |
| `…/{id}/items/` and `…/{id}/item-picker/` | Membership-scoped picker returns minimal issue summaries. POST list of at most 500 pasted references or selected IDs. Return added, already present and unresolved per input, with foreign references indistinguishable from unknown. DELETE membership before publication. |
| `…/{id}/items/{item}/note/` | PATCH editor content to issue release note and log actor. Work-item detail and peek use normal item edit policy and issue APIs. |
| `…/{id}/editors/`, `…/{id}/transfer/` | Owner manages eligible editors or transfers to an eligible Member/Admin. |
| `…/{id}/actions/{action}/` | POST submit, approve, return, schedule, unschedule, publish, correct or archive. Return requires comment. Scheduling sends local date/time, IANA zone and explicit offset for ambiguous time. Publish/correct may return 202 with attempt status tracked in release detail and publish log. Return the existing publication outcome on duplicate publish. |
| `/api/v1/workspaces/{workspace}/releases/` and `…/{id}/items/` | CI POST routes resolve the API token's user and enforce the same creation/addition policy. |
| `…/changelog-settings/` | Admin reads/writes settings and audiences, selects eligible feedback project and sources, rotates embed key, and obtains confidential signing credential through a dedicated admin-only action. Credential issuance responses are private no-store. |

Use 400 for invalid fields, oversized batches and time validation, 401 for missing required credentials, 403 for authenticated callers without action rights, 404 for invisible resources, and 409 for stale revisions and invalid transitions. Release permissions never propagate to normal project endpoints.

## Space, subscriptions and embed

- Under the Space deployment prefix, register `/{workspaceSlug}/changelog`, `/{workspaceSlug}/changelog/{releaseSlug}` and `/{workspaceSlug}/changelog/feed.xml` before generic project routing (deployed CE prefix `/spaces`). List newest published public releases. Detail returns 404 for archived or empty public projections. Feed returns full sanitized public HTML for up to 50 eligible releases and uses a stable release GUID and effective publication time.
- Explicit preview uses release ID and current workspace session. List and detail render the same reader presentation with a Preview ribbon. Preview and highlighted audience inspection are private no-store and produce no reader side effects.
- Space subscription POST accepts email and always returns a generic accepted response for valid submissions. Confirmation consumes a 48-hour token. Unsubscribe uses an opaque idempotent token and supports the one-click POST from announcement headers. Queue mail only for eligible public content and check changelog enablement at handoff.
- Space widget iframe and JSON endpoints validate the current embed key. Entries return latest 20 eligible releases with nested eligible content, unread count and public reaction aggregates where applicable. Apply release, section and item filters before returning content or counts. Each targeted level requires an intersection and all targeted ancestors must match. Drop empty sections and releases with no eligible content.
- Widget read and reaction mutations verify visibility against the current snapshot. Reaction upserts a single emoji per reader/entry. Feedback POST accepts entry ID and text, requires identified reader and an eligible Intake project, creates an Intake item titled “Feedback on <release> — <entry>” with release link and verified requester metadata. Reject stale embed keys immediately, including on mutations.
- On the host backend issue HS256 JWTs with `iss` identifying the integration, `aud` equal to immutable workspace ID, `sub` the stable reader ID, `email`, `name`, `audiences` as workspace audience keys, and Unix `iat` and `exp`. Validate all claims and current workspace binding. Expired, invalid or wrong-workspace proofs reduce to anonymous reads. Integration docs will include short backend-only Node and Python signing examples.
- Reader clients revalidate on open, navigation and focus, and refresh open panels so archived or disabled content is removed. Authorize assets using the same visibility rules. Public cache hits must use the current workspace generation after enablement and embed-key checks. Preview, credential-bearing and per-reader state responses use private no-store. Separate anonymous cached entries from browser-local unread state.
- Workspace webhook event `release.published` carries a stable event ID, release/workspace IDs, version and effective publication time. Emit once on initial publication, with no targeted note bodies or subscriber data. Corrections and archive only change reader state and audit.
