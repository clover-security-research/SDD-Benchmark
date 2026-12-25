# Support Desk interfaces

## Staff and integrations

Mount plugin JSON routes under `/support-desk/desks/:desk_id` unless indicated. Apply enabled setting, Guardian and current desk scope before lookup. Forum sessions require CSRF on mutations. Integration keys require a bound current agent or lead and explicit support_desk_read or support_desk_write for the operation. Admin forum rights span desks. No anonymous staff endpoints.

| Method and path | Contract |
| --- | --- |
| POST /support-desk/desks | Admin supplies incoming_group_id, lead_group_id, target_minutes and optional prefix. Return created desk. |
| PATCH / | Admin alone changes groups. Leads/admins edit policy, branding, hosts and unlocked prefix. |
| POST /conversions | Lead/admin selects historical topic IDs. Return 202 with progress id for GET /conversions/:id. |
| GET /tickets, GET /tickets/:reference | Read scope. Numbered page and status filter, then desk-scoped detail with staff history. |
| PATCH /tickets/:reference | Write scope. Accept version and subset of status, priority, assignee_id and tags. |
| POST /tickets/:reference/notes, POST /tickets/:reference/applications | Write scope. Accept raw note or macro_id, revision and optional edited reply. Require idempotency key for integration writes. |
| POST /tickets/:reference/participants, DELETE /tickets/:reference/participants/:user_id | Staff supplies email on creation. Return membership or 204 on removal. |
| POST /reviews/:id/decision | Staff approves or rejects unrelated sender. Ambiguous mail requires explicit desk ticket selection first. |
| GET, POST /macros and PATCH, DELETE /macros/:id | Agents manage shared procedures. Same routes under /rules for leads/admins. |
| POST /delegations, DELETE /delegations/:id | Target group manager grants or revokes desk authority including explicit automated use. |
| GET /tickets/:reference/transcript.pdf, GET /dashboard | Staff export and desk metrics. Restrict agent satisfaction rows to self unless lead/admin. |

Restrict integrations to documented scoped operations. Return 200 for reads and updated objects, 201 for creations, 204 for empty success, 401 for missing credentials, 403 for forbidden operations, 404 for inaccessible objects, 409 for conflicts and 422 with localized field errors for invalid input. Bind replay keys to actor, desk and payload. Return prior result on identical replay after authorization.

Staff lists and topic sidebar expose reference, subject, status, priority, assignee, requester, participants, tags, files, deadline and breach. Dashboard returns status counts, breaches, first-response durations and permitted satisfaction groups. Workflow event `support_desk_ticket_changed` carries event_id, desk_id, ticket_id, actor_id, system flag, kind and occurred_at after commit. Resolve details under authorized context. Exclude bodies, tokens and private URLs.

## Mail and procedures

1. Resolve primary/secondary address or stage customer. Within addressed desk match sent/received In-Reply-To then References then bounded case-insensitive bracketed, hyphenated or space-separated prefix and number. Headers win. Ambiguous matches enter private review. Foreign-only or absent matches create a new request. Record matched bounces and auto-responses without other effects.
2. Check authority before changing membership or posting. Hold unrelated senders privately. For authorized customer mail deduplicate From/To/CC by identity, exclude requester, existing members, staff and routing addresses. Apply maximum_staged_users_per_email and report overflow privately. Preserve customer command text.
3. Strip consecutive leading command lines from unquoted verified staff replies and forwards. Accept #note for the entire message, #status pending|on-hold|solved, #priority low|normal|high|urgent, #assign me|@username and #macro followed by the full name. Ignore invalid commands and report privately. Never infer participants from staff mail.
4. Composer insertion previews only. On submit, email, integration or rule execution validate the complete ordered action list and permissions before committing any effects. Expand {{requester.name}}, {{ticket.reference}}, {{agent.name}} and {{ticket.subject}} as escaped values. Support status, priority, additive tags, self or eligible named assignment, whisper and requester group grant via standard picker and group history. Use applying human or desk system author. Require eligible fallback for automated self-assignment. Report failures privately. Evaluate rules every ten minutes.
5. Prefix every ticket subject with [reference]. Preserve core group/site transport and individual agent delivery. Suppress duplicate core notifications. Send one acknowledgement on new intake, chronological public history with links on invitation and one public PDF per current recipient per solve named SD-1042-transcript.pdf for SD-1042. Include portal destination and recipient-bound Good/Bad actions. Both PDF editions show oldest-first author, time, content and attachments. Staff edition includes whispers.

Only enqueue original trusted customer links. Preserve text. Validate each HTTP(S) hop with FinalDestination.validate_uri on a new instance and connect through FinalDestination::HTTP with TLS verification, timeouts and bounded redirects. Allow provider delivery redirects subject to site restrictions. Reject unrelated off-host redirects. Stream to temporary storage under the byte cap. Attach under sender ownership for ordinary mail and authorized views. Follow existing mail size handling. Record failure privately and schedule retries at first failure +5 and +30 minutes only.

## Customer routes

- GET /support shows common branding. POST /support accepts email and always returns identical 202 content. Throttle and check eligibility asynchronously. GET /support/sign-in prepares confirmation, POST consumes the single-use token and redirects to /support/my. Expired or used links offer fresh sign-in. POST /support/logout revokes the session.
- Use a signed Secure HttpOnly SameSite=Lax cookie scoped to /support, independent CSRF protection and no forum session writes or activity tracking. Set private, no-store and no-referrer. Clear stale state on switching identities and reload on history restoration.
- GET /support/my?page=1 returns 30 current cases ordered by creation and id descending including Closed, with reference, subject, status and last public update. GET /support/my/:reference adds desk branding, chronological public history and authorized attachment links. HTML and corresponding .json views share the same fresh scope, including sign-in pages.
- Under /support/my/:reference allow POST /replies with raw text and POST /solve for either customer role, POST /participants with email and DELETE /participants/:user_id for requester only. GET /files/:id streams only files belonging to visible posts on that case. Reauthorize every request and return 404 outside scope.
- Provide one-click rating links to /support/feedback with a resolution-bound recipient token and choice. Landing page submits the selection via protected POST without another click. Accept optional comment by POST. Keep GET side-effect free and grant no history access.
