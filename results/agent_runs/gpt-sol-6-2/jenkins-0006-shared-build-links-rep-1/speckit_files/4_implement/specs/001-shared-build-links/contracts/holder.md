# Holder HTTP contract

Routes are relative to `<root URL>/share/<id>/`. Use the configured resource root when present. Holder navigation remains on the holder origin and never forwards to job, build, test-plugin, artifact-manager or queue pages. Every request resolves the link, checks effective policy and expiry, then verifies the selected section and requested target. Apply the gate before writing headers, issuing a range, handling a conditional request or responding to a mutation.

| Method and route | Contract |
| --- | --- |
| GET root | Jenkins-styled page with label, Summary and enabled content. No sidebar, login prompt, search or job breadcrumbs |
| GET `api/json` | Explicit projection of the same authorized build information and section availability as the page. Fields for unselected or forbidden sections are absent |
| GET `console`, `console/progressive?start=<offset>`, `console/text` | Safe annotated output, incremental output with next offset and running flag, and masked plain text attachment. Poll every five seconds while running |
| GET `tests`, `tests/case/<case-id>` | Projected test summary and case detail when supported by the result provider |
| GET `related/<encoded-job-full-name>/<number>/` | Summary, eligible relationships and scoped Console and Tests using the same relative section routes and JSON projection. Encode the full name as one reversible path segment. Resolve it only through authorized reachability |
| GET `artifacts/`, POST `artifacts/transfers` | List archived files and open a server-issued logical transfer for a canonical file path |
| GET `artifacts/transfers/<transfer-id>` | Stream the bound representation as an attachment with the original filename. Support byte ranges via 206 and invalid ranges via 416. Resumes reuse the transfer URL and representation validator |
| POST `rerun`, GET `rerun/<request-id>` | Submit explicit edits and return 202 with an opaque status URL. Status contains queue state, build number once assigned and current result. Only requests initiated through this link can be read |

Summary contains job and build display names, number, result, start time, duration, description and causes. Escape or safely project build-controlled text and annotation markup. Related lists contain job name, build number and result. Keep artifacts and rerun exclusive to the main build.

Return 404 for unknown links or disallowed targets and sections, 410 for known expired, revoked or sharing-disabled links, and 405 for unsupported methods. Use 409 for an exhausted cap, a conflicting writer or an unbuildable rerun and 400 for invalid rerun parameters. Check holder form origin and a short-lived link-bound form nonce on mutations. Where the resource origin requires a crumb exemption, scope it to the exact holder POST routes and retain equivalent form validation.

Send private no-store and no-referrer headers, restrict active content to required local assets and avoid third-party resources. Do not serve authorization-dependent 304 responses. Authorization already granted to a stream applies until that response ends. After completion a transfer ID may report completion without streaming the file again. At exhaustion, new downloads and the section show “This link's downloads have been used. Ask the sender for a new link.” Other selected content remains accessible.
