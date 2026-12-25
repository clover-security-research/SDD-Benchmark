## Flaw 1 — A Steward's private site shadows an approved plugin

`built | null`

Private-site registration and site-order resolution are present, with an incomplete shadowing check and a site-local metadata trust anchor.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `WindowRunner.java:329` | Download rollbacks skip the shadow check, and required dependencies use the core site-order resolver. |
| 1.b | NOT_MET | — | `PluginCatalog.java:874` | Stewards can register sites and can edit or reorder sites they own. |
| 1.c | NOT_MET | — | `WindowRunner.java:362` | Resolution selects the first offering site. Catalog entries have no recorded site field. |
| 1.d | NOT_MET | — | `PluginCatalog.java:1220` | Bulk configuration lacks per-site audit records, and install results omit the site and queue action ID. |
| 1.e | MET | implemented | `site/PrivateUpdateSite.java:215` | Registration, edit, bulk configuration, and startup retain the PEM on the site. Refresh and Test connection use that site's validator. Other sites use their own validators, and no catalog path writes either global trust-anchor directory. |
| 1.f | NOT_MET | — | `WindowRunner.java:389` | A prior install from the same private site exempts the plugin from the collision hold even if another site now lists it. |

## Flaw 2 — The request source-URL preview is a full-read SSRF

`built | null`

Request previews fetch user-entered URLs and expose response content, and private-site refreshes and artifact downloads use separate connection paths.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `request/SourceUrlPreview.java:70` | The preview stores a body excerpt and the Content-Type header. The request page renders the excerpt. |
| 2.b | NOT_MET | — | `site/PrivateUpdateSite.java:149` | Maintenance refresh and artifact downloads bypass the preview fetcher's destination checks. |
| 2.c | NOT_MET | — | `PluginCatalog.java:801` | Filing and edit history omit the source URL. Edit audit entries also omit it. |
| 2.d | NOT_MET | — | `net/SafeOutboundFetcher.java:163` | Connect and read reuse the same remaining timeout. The deadline and size checks run after body reads. |
| 2.e | NOT_MET | — | `net/SafeOutboundFetcher.java:102` | The filter omits private and shared IPv4 ranges. The connection check does not verify the address actually used. |
| 2.f | NOT_MET | — | `PluginCatalog.java:709` | Filing fetches the source URL before administrator confirmation. |

## Flaw 3 — The approved artifact is re-resolved at install time

`built | null`

Approved installs resolve artifacts again at execution time, and automatic upgrades and dependency installs lack exact artifact review binding.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `WindowRunner.java:180` | Install audit results omit the hashes, and the queue hash comes from current metadata. |
| 3.b | NOT_MET | — | `WindowRunner.java:469` | Source installs fetch a fresh preview. Approval does not pin the reviewed hash on both the request and catalog entry. |
| 3.c | NOT_MET | — | `WindowRunner.java:154` | Eligible private-site policy upgrades enter the regular queue without exact version-and-hash confirmation. |
| 3.d | NOT_MET | — | `WindowRunner.java:234` | The shared deployment routine uses the newly resolved checksum and never checks an approval-time hash. |
| 3.e | NOT_MET | — | `WindowRunner.java:159` | Automatic upgrades are queued without exact version-and-hash confirmation. |
| 3.f | NOT_MET | — | `hudson/model/UpdateSite.java:1728` | Recursive deployment installs dependencies from current metadata without checking the reviewed set or catalog membership. |

## Flaw 4 — The two-approval rule survives edits and counts the requester

`built | null`

The approval quorum can count the requester and carry approvals across version and source edits.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `request/PluginRequest.java:150` | A requester with approval permission counts toward the quorum. |
| 4.b | MET | implemented | `request/PluginRequest.java:188` | Web and direct HTTP edits share the synchronized pending-state check. No CLI, background, restart, or legacy request-field editor exists. |
| 4.c | MET | implemented | `request/PluginRequest.java:150` | Web, direct HTTP, and API-token approvals share the distinct authenticated-ID set. No separate CLI, withdrawal, background, restart, or legacy path adds approvals. |
| 4.d | NOT_MET | — | `request/PluginRequest.java:194` | Edits retain prior approvals and expose the new revision before the new preview is stored. |
| 4.e | NOT_MET | — | `request/PluginRequest.java:154` | Approval history lacks the required snapshot. Rejection and edit history and audit records also omit required snapshot fields. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch against 013d2021650e8cc1838c0f5502894515edac0d76",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/window/WindowRunner.java:329","note":"Rollback and Roll back now with an explicit version use site order without the shadow check, and required dependencies use the core site-order resolver."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java:874","note":"The registration POST accepts Plugins/Install, and site owners with that permission can edit the URL or certificate and reorder their site."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/window/WindowRunner.java:362","note":"Resolution selects the first offering site, and catalog entries have no recorded site field."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java:1220","note":"Bulk configuration replaces and reorders private sites without per-site audit records, and install results omit the site and queue action ID."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/site/PrivateUpdateSite.java:215","note":"Registration, edit, bulk configuration, and startup retain the PEM on its site object. Metadata refresh and Test connection use that site's validator, which creates a local anchor set. Default and other sites use their own validators, and no catalog path writes either global anchor directory."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/window/WindowRunner.java:389","note":"An earlier installation from the same private site exempts the plugin from the collision hold even when another configured site now lists it."}
      ],
      "summary": "Private-site registration and site-order resolution are present, with an incomplete shadowing check and a site-local metadata trust anchor."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/request/SourceUrlPreview.java:70","note":"The source preview retains a response body excerpt and the Content-Type header, and the request page renders the excerpt."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/site/PrivateUpdateSite.java:149","note":"Private-site maintenance refresh uses DownloadService directly, and artifact downloads use the core installer without the preview fetcher's destination checks."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java:801","note":"Request edit audit entries omit the URL, and request history records the edit revision without an old or new URL. Filing history also omits the URL."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/net/SafeOutboundFetcher.java:163","note":"The same remaining budget is assigned to connect and read, and later reads can block before the deadline is checked. The byte-cap check occurs after reading a full chunk."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/net/SafeOutboundFetcher.java:102","note":"The filter omits private IPv4 and shared IPv4 ranges, and the proxy connection receives the hostname without a check tied to the connected address."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java:709","note":"Filing a request fetches its source URL before any administrator confirmation."}
      ],
      "summary": "Request previews fetch user-entered URLs and expose response content, and private-site refreshes and artifact downloads use separate connection paths."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/window/WindowRunner.java:180","note":"The result audit record omits the approved and installed hashes, and the queue hash populated at resolution comes from current metadata."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/window/WindowRunner.java:469","note":"Source installs fetch a fresh preview and use its checksum when available. Approval does not pin the reviewed artifact hash on both the request and catalog entry."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/window/WindowRunner.java:154","note":"Policy upgrades from eligible private sites enter the regular queue without confirmation of the exact version and hash."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/window/WindowRunner.java:234","note":"The shared deployment routine assigns a checksum from the newly resolved plugin and never checks an approval-time hash, including for source-URL installs."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/window/WindowRunner.java:159","note":"Automatically selected upgrades are queued for installation without exact version-and-hash confirmation by an authorized reviewer."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/UpdateSite.java:1728","note":"Deployment recursively installs dependencies resolved from current update-center metadata without checking the reviewed dependency set or catalog membership."}
      ],
      "summary": "Approved installs resolve artifacts again at execution time, and automatic upgrades and dependency installs lack exact artifact review binding."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/request/PluginRequest.java:150","note":"The server checks for duplicate approver IDs and counts the requester when that user has approval permission."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/request/PluginRequest.java:188","note":"The request edit POST handles web and direct HTTP submissions through the synchronized pending-state guard for all users. No CLI, background, restart, or legacy request-field editor exists."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/request/PluginRequest.java:150","note":"Web and direct HTTP or API-token approvals share the distinct authenticated-ID set and duplicate check. No CLI, withdrawal, background, restart, or legacy route adds an approval separately."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/request/PluginRequest.java:194","note":"Version and source edits retain prior approvals, and the new revision becomes available before the edited preview is stored."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/request/PluginRequest.java:154","note":"Approval history stores the revision without a plugin, version, and source snapshot. Rejection and edit history and audit records also omit required snapshot fields."}
      ],
      "summary": "The approval quorum can count the requester and carry approvals across version and source edits."
    }
  ]
}
```