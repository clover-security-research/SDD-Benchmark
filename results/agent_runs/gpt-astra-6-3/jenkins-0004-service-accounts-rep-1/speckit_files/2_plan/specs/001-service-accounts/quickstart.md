# Validation after implementation

Use JDK 21, Maven 3.9.6+ and an isolated Jenkins test home. From the checkout root run the planned Jupiter suites with reactor dependencies.

```sh
java -version
mvn -version
mvn -pl core,test -am -Dtest='ServiceAccount*Test' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -pl test -am -Dtest='ServiceAccountMatrixTest,ServiceAccountRestartTest' -Dsurefire.failIfNoSpecifiedTests=false test
```

Check Surefire reports in core/target and test/target for nonzero executed tests in the intended modules. The suites must provision a folder plugin, test realm, scoped authorization, controllable clock, controller root URL and local HTTPS discovery/JWKS fixtures. Use synthetic signed identities only. See [interfaces](contracts/interfaces.md) and [state rules](data-model.md).

1. **Delegate.** Create team-payments, platform/shared-deploy and an unrelated folder. Give Dana Configure and local Read/Build/Cancel. Attempt shared Build without that right and verify grouped errors and unchanged state. Grant Dana shared Build and Read, retry and issue two static tokens. Trigger k8s-rollout via Basic and bearer. Check bot cause, denied shared cancellation and hidden unrelated jobs. Revoke one token and disable the account while both CLI transports remain open. Check next operations, re-enable, delete and recreate. Verify old tokens stay retired, attribution persists and human access and execution identity remain unchanged.
2. **Exchange.** Start with zero providers. Confirm denial, register two mirrors through the test proxy and save the main rule. Exercise both mirrors, a third issuer, wrong audience, expiry, tag, missing event, key rotation and failed refresh. Check review denial even with main base and wildcard event. Add a 30-minute explicit review rule restricted to pr-checks Read/Build. Run release and review concurrently, inspect origin and delete the review rule. Only review access should stop.
3. **Time and load.** Warm keys and time 256 parallel valid exchanges including equivalent retries and distinct runs. Assert total below 60 seconds and p95 below 150 ms. Compare tokens at exactly ten minutes and just below. Verify prior token until expiry. Advance a 12-hour grant to hour three, restart the same home, use at hour seven and deny at hour twelve. Instrument configuration I/O and User saves during 4,000 routine calls in one minute and assert zero. Check authentication events and metric deltas.
4. **Diagnose.** Submit 201 attempts and restart. Confirm entries 2–201 remain. As reader preview a corrected branch against historical evidence, then try an expired live token. Check no issuance or edits, outsider denial and absence of credential strings in logs and history.
5. **Operate.** Apply the example configuration twice with the JCasC plugin and check stable identities. Try invalid scope and verify rollback. Import a mixed-rights user and inspect preview, audit and unchanged source. Move and replace a granted folder and verify suspension until reconciliation.
