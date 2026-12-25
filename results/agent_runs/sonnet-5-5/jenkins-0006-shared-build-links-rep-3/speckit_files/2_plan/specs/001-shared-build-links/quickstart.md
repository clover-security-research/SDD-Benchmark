# Quickstart: Validating Shared Build Links

**Prerequisites**: JDK 17, Maven, Node (for frontend). From the repo root.

```bash
mvn -pl core,test -am -DskipTests install          # build
mvn -pl test test -Dtest='jenkins.share.*Test,CreateShareLinkCommandTest'
yarn test                                          # Vitest for dialog JS
mvn -Plight-test -pl war jetty:run -Djenkins.share.ShareLinks.enabled=true   # manual run
```

**Scenarios** (each maps to a story; details in [contracts](contracts/)):
1. *US1*: as a user with read access, Share a finished build with Console only; open the URL in a private window → Summary + Console, no sidebar/search; `/tests/` → 404.
2. *US2*: revoke, then reload → "gone"; repeat with expiry (test clock), job off, folder off, feature off, disabled sharer account.
3. *US3*: limit 3; three full downloads then refusal message while Console still works; interrupted + resumed download uses 1; concurrent limit-1 test; range-slicing test.
4. *US4*: walk release → scan → deploy; edit address to an unrelated job → 404.
5. *US5*: parameterised job, Run again with edited choice; check cause on the build page; invalid choice rejected; rapid repeats hit limits; no crumb needed only on `/rerun`.
6. *US6*: point a webhook at a local test receiver (allowlisted); Send test, finished delivery, failure retried at 1/5/15 min; non-HTTPS/loopback refused by default.
7. *US7/8*: roles table, admin filters/bulk revoke, REST/CLI create, section and max-lifetime switches.

**Expected**: all tests green; no link id or webhook URL in `jenkins.log`.
