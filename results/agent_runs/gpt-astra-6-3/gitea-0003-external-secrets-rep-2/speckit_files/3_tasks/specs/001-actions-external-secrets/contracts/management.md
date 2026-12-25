# Organization management contract

Org → Actions → Secret backends and proposed REST base `/api/v1/orgs/{org}/actions/secret-backends` use the same service. Require authenticated current organization ownership on every operation, appropriate API organization token scope and CSRF checks on web mutations. Hide navigation and return 404 while disabled. Deny non-owners with 403 and foreign object IDs with 404. Scope nested lookups by organization and parent.

| Method and suffix | Behavior |
| --- | --- |
| GET collection or /{id} | Paginated list or detail with safe configuration, revision, grants and latest health. |
| POST collection | Create with name, provider (vault or aws), endpoint, bindings, AWS region if needed and optional passthrough. Return 201. |
| PATCH /{id} | Change endpoint, opt-in or bindings. Omitted auth stays unchanged. Supplied auth replaces the complete bundle. Provider immutable. |
| DELETE /{id} | Disable immediately and schedule cleanup. Return 204. |
| POST /{id}/test | Run the same guarded no-secret probe as the periodic check. Return check time and reachability separately from authorization. |
| GET or POST /{id}/grants | List or create exact path/key with repositories set to all or an ID list and environments set to unrestricted or an ID list. |
| PATCH or DELETE /{id}/grants/{grant} | Replace complete scope or remove. Revalidate membership. |
| GET /audit | Paginate owner-only events by time and ID, filter by connection, attempt or outcome. |

Require revision on edits and grant mutations. Return 409 on conflict or duplicate name, 422 for invalid combinations and 401 for missing authentication. Return 200 on reads and updates, 201 on creates and 204 on deletes. Never serialize auth fields, including on errors. Show configured status and a blank replacement form. Audit success and denial without request bodies.

Accept lowercase DNS-label names and HTTPS origins without userinfo, query, fragment or path. Require matching regional AWS service hosts. Validate destination on save. Use modules/egress.NewSecurityPolicy with the instance restrictions at each dial, including DNS results, STS, credential sources, probes and cleanup. Reject redirects, uncontrolled proxy routes and SDK fallback endpoints. Probe Vault health or AWS service reachability without fetching secret contents. Ignore stale check results after revision changes.
