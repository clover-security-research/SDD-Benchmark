# Quickstart: Validating Policy Acknowledgements

## Prerequisites
```bash
yarn install
yarn db:migrate            # applies the acknowledgements migration
```
Run a dev server (`yarn dev`) with `ACKNOWLEDGEMENTS_ENABLED=true`; use the `verify-outline` skill for an isolated instance. Seed a team with an admin, a non-admin editor, three members, a group with a manager, and a published document (with a nested document for pack tests).

## Automated checks
```bash
yarn test server/routes/api/acknowledgements/acknowledgements.test.ts
yarn test server/models/AcknowledgementResponse.test.ts
yarn test server/queues/tasks/AcknowledgementRemindersTask.test.ts
yarn test server/policies/acknowledgementRequest.test.ts
yarn tsc && yarn lint
```

## Manual scenarios (see [contracts](./contracts/acknowledgements-api.md) and [data-model](./data-model.md))
1. **Story 1**: as the editor, start a request for two users; both see the banner and To confirm entry; one confirms; owner sees "1 of 2 confirmed".
2. **Story 2**: open the emailed Acknowledge link without a session; the page records nothing until Confirm is pressed; result is method `email`; reopening shows the existing response. Alter the token and confirm the "no longer valid" page.
3. **Story 3**: run the reminders task twice for a due-in-3-days request; each outstanding person gets one email; nudge after that skips them.
4. **Story 4**: open Report, filter, run Export evidence, open the ZIP: CSV (with a `=1+1` typed name neutralised) and PDF.
5. **Story 5**: as the group manager record three members and upload a sheet with one unknown email; the skipped row is listed.
6. **Story 6**: add a member to the group, ask again, close, then withdraw a second request; check report and access.
7. **Story 7**: as a plain reader inspect `acknowledgements.info` and websocket frames: totals only. Turn the Settings → Features toggle off: banners vanish, link page says "not available", data retained.

Expected outcomes match the acceptance scenarios in the spec.
