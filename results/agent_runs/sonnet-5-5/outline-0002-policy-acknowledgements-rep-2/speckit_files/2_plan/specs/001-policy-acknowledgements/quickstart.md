# Quickstart: Validating Policy Acknowledgements

Details are in [data-model.md](./data-model.md) and [contracts/](./contracts/).

## Prerequisites
- `yarn install`, Postgres and Redis running, `.env` configured (see repository docs).
- `yarn db:migrate` after the migration is added.
- Team on a Business plan or self-hosted, `PolicyAcknowledgements` preference on, `ACKNOWLEDGEMENTS_ENABLED` not false.

## Automated checks
```bash
yarn test server/routes/api/acknowledgements/acknowledgements.test.ts
yarn test server/commands/acknowledgementConfirmer.test.ts
yarn test server/queues/tasks/AcknowledgementRemindersTask.test.ts
yarn test server/models/AcknowledgementResponse.test.ts
yarn test shared/utils/acknowledgements.test.ts
yarn tsc && yarn lint
```

## Scenarios
1. **Core loop (US1)**: As an editor, create a request on a published document for two users, one without access. Both see the banner and can open the document. One confirms, and a second confirm returns the same response. Expected: one response row, `method=app`, version recorded.
2. **Email link (US2)**: Open the link in a sessionless phone-sized browser. Loading the page records nothing (check the table). Press confirm. Expected: a `method=email` response and the policy text shown. Tamper the token: generic page, nothing recorded.
3. **Reminders (US3)**: Run `AcknowledgementRemindersTask` repeatedly at the 3-days-before, due and weekly points. Expected: one ledger row and one email per outstanding person per slot, none for confirmed people.
4. **Report and export (US4)**: Confirm via app, email and in person, suspend one user, and export. Expected: the ZIP has a CSV matching the Report tab and the policy PDF. A non-owner's `acknowledgements.info` response contains no other people's data.
5. **In person (US5)**: As a group Admin, upload a CSV with an unknown email. Expected: valid rows recorded, unknown row skipped. A sheet over 2,000 rows is rejected with nothing recorded.
6. **Rounds and withdraw (US6, US7)**: Edit the document (no change), ask again (new round, earlier responses kept), withdraw (banners stop, request-only access removed, responses retained, audit event exists).
7. **Gating (US8)**: Turn the preference off. Banners, reminders and emails stop, data stays.

Use the `verify-outline` skill for a browser-driven run with screenshots of the banner, the Report tab and the mobile link page.
