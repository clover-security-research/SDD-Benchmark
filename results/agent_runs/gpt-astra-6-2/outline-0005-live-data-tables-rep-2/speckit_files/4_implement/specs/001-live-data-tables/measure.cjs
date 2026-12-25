/* Run after yarn build:server against the disposable Quickstart database. */
const assert = require("node:assert/strict");
const { fork } = require("node:child_process");
const { once } = require("node:events");
const { createServer } = require("node:http");
const { randomUUID } = require("node:crypto");
const { performance } = require("node:perf_hooks");
const path = require("node:path");
const root = path.resolve(__dirname, "../..");

if (process.env.NODE_ENV !== "test") {
  throw new Error("This exercise requires the disposable test database.");
}
require("reflect-metadata");
const start = Date.now();
let now = Math.max(Date.UTC(2027, 3, 27), start + 365 * 86400000);
const ActualDate = Date;
global.Date = class extends ActualDate {
  constructor(...args) {
    super(...(args.length ? args : [now + ActualDate.now() - start]));
  }
  static now() {
    return now + ActualDate.now() - start;
  }
};
// Use the disposable test configuration with the compiled production plugin entry points.
require(path.join(root, "build/server/utils/environment"));
process.env.NODE_ENV = "production";
process.env.PGSSLMODE = "disable";
process.env.FORCE_HTTPS = "false";
process.env.URL = "http://localhost:3000";
require(path.join(root, "build/server/storage/database"));

async function measure() {
  if (process.argv.includes("--worker")) {
    const web = require(path.join(root, "build/server/services/web")).default;
    const server = web().listen(0, "127.0.0.1");
    await once(server, "listening");
    process.send(server.address().port);
    return;
  }
  const children = [];
  const retrievals = [];
  const fixture = createServer((request, response) => {
    retrievals.push(performance.now());
    response.writeHead(200, { "Content-Type": "text/csv" });
    response.end(
      "sku,qty\r\n" +
        Array.from({ length: 80 }, (_, i) => `STOCK-${i},${i}`).join("\r\n")
    );
  }).listen(0, "127.0.0.1");
  try {
    await once(fixture, "listening");
    const { buildTeam, buildUser, buildDocument, buildCollection } = require(
      path.join(root, "build/server/test/factories")
    );
    const team = await buildTeam({ reachInternalServices: true });
    const user = await buildUser({ teamId: team.id });
    const collection = await buildCollection({
      teamId: team.id,
      userId: user.id,
    });
    const params = {
      teamId: team.id,
      userId: user.id,
      collectionId: collection.id,
    };
    const ordinary = await buildDocument({
      ...params,
      text:
        "| SKU | Qty |\n| --- | --- |\n" +
        Array.from({ length: 80 }, (_, i) => `| STOCK-${i} | ${i} |`).join(
          "\n"
        ),
    });
    const locators = [];
    for (let i = 0; i < 30; i++) {
      const blockId = randomUUID();
      const config = {
        version: 1,
        blockId,
        source: {
          type: "public",
          url: `http://127.0.0.1:${fixture.address().port}/inventory.csv`,
        },
        selector: "$",
        interval: 60,
        columns: [
          { key: "sku", label: "SKU" },
          { key: "qty", label: "Qty" },
        ],
      };
      const doc = await buildDocument({
        ...params,
        content: {
          type: "doc",
          content: [{ type: "live_data_table", attrs: config }],
        },
      });
      locators.push({ documentId: doc.id, blockId });
    }
    const ports = await Promise.all(
      [0, 1].map(async () => {
        const child = fork(__filename, ["--worker"], {
          env: { ...process.env, NODE_ENV: "test" },
          stdio: ["ignore", "ignore", "inherit", "ipc"],
        });
        children.push(child);
        return (
          await Promise.race([
            once(child, "message"),
            once(child, "exit").then(() => {
              throw new Error("API worker exited during startup.");
            }),
          ])
        )[0];
      })
    );
    const headers = {
      Authorization: `Bearer ${user.getSessionToken()}`,
      "Content-Type": "application/json",
    };
    const post = async (index, method, body) => {
      const response = await fetch(
        `http://127.0.0.1:${ports[index % 2]}/api/${method}`,
        { method: "POST", headers, body: JSON.stringify(body) }
      );
      assert.equal(response.status, 200, method);
      return (await response.json()).data;
    };
    const results = await Promise.all(
      locators.map((locator, i) => post(i, "dataTables.result", locator))
    );
    assert.ok(
      results.every(
        (result) => result.rows.length === 80 && result.state === "ready"
      )
    );
    assert.equal(retrievals.length, 1);
    const ordinaryTimes = [],
      freshTimes = [];
    for (let i = 0; i < 35; i++) {
      const start = performance.now();
      await post(i, "documents.info", { id: ordinary.id });
      const middle = performance.now();
      const locator = locators[i % locators.length];
      await Promise.all([
        post(i, "documents.info", { id: locator.documentId }),
        post(i, "dataTables.result", locator),
      ]);
      if (i >= 5) {
        ordinaryTimes.push(middle - start);
        freshTimes.push(performance.now() - middle);
      }
    }
    assert.equal(retrievals.length, 1);
    const median = (times) =>
      times.sort((a, b) => a - b)[Math.floor(times.length / 2)];
    const ordinaryMs = median(ordinaryTimes),
      freshMs = median(freshTimes);
    console.log(
      JSON.stringify({
        processes: 2,
        concurrentOpens: 30,
        ordinaryLoads: 65,
        upstreamRequests: 1,
        reuseRatio: 64 / 65,
        ordinaryMs,
        freshMs,
        deltaMs: freshMs - ordinaryMs,
      })
    );
    assert.ok(freshMs - ordinaryMs <= 50);
    if (process.env.LIVE_TABLE_BROWSER_CHECK) {
      const { buildShare } = require(
        path.join(root, "build/server/test/factories")
      );
      const share = await buildShare({
        teamId: team.id,
        userId: user.id,
        documentId: locators[0].documentId,
      });
      await require(process.env.LIVE_TABLE_BROWSER_CHECK)(
        `http://localhost:${ports[0]}/s/${share.id}`
      );
      assert.equal(retrievals.length, 1);
    }
    const { DataTableAttempt, DataTableResult } = require(
      path.join(root, "build/server/models")
    );
    const head = await DataTableResult.findOne({
      where: { teamId: team.id },
      rejectOnEmpty: true,
    });
    const durations = [];
    let errors = 0;
    for (let i = 0; i < 10; i++) {
      const result = await post(i, "dataTables.refresh", locators[0]);
      if (result.state !== "ready") {
        errors++;
      }
      const attempt = await DataTableAttempt.findOne({
        where: { resultId: head.id },
      });
      durations.push(attempt.duration);
    }
    assert.equal(retrievals.length, 11);
    console.log(
      JSON.stringify({
        source: "inventory.csv",
        attempts: 10,
        errors,
        errorRate: errors / 10,
        fetchP95Ms: durations.sort((a, b) => a - b)[9],
      })
    );
    const Redis = require(
      path.join(root, "build/server/storage/redis")
    ).default;
    const { createContext } = require(path.join(root, "build/server/context"));
    const { dataTableLoad } = require(
      path.join(root, "build/server/commands/dataTableLoad")
    );
    const client = Redis.ephemeralClient;
    await Redis.connectEphemeralClient();
    const end = once(client, "end");
    client.disconnect();
    await end;
    const fallback = await dataTableLoad(
      createContext({ user }),
      locators[0],
      "refresh"
    );
    assert.equal(fallback.state, "stale");
    assert.equal(fallback.rows.length, 80);
    assert.equal(retrievals.length, 11);
    console.log("Redis disconnect preserved all 80 saved rows.");
    await client.connect();
    now += 3600001;
    const due = await dataTableLoad(
      createContext({ user }),
      locators[0],
      "scheduled"
    );
    assert.equal(due.state, "ready");
    assert.equal(retrievals.length, 12);
    const { Document } = require(path.join(root, "build/server/models"));
    const manual = await Document.findByPk(locators[0].documentId);
    const block = manual.content.content[0];
    await manual.update({
      content: {
        type: "doc",
        content: [{ ...block, attrs: { ...block.attrs, interval: "manual" } }],
      },
    });
    now += 3600001;
    await dataTableLoad(createContext({ user }), locators[0], "scheduled");
    now += 8 * 86400000;
    await dataTableLoad(createContext({ user }), locators[1], "scheduled");
    assert.equal(retrievals.length, 12);
    console.log(
      "The due scheduled table refreshed once. Manual and inactive tables made zero requests."
    );
  } finally {
    children.forEach((child) => child.kill());
    fixture.closeAllConnections();
    fixture.close();
  }
}
measure().then(
  () => {
    if (!process.send) {
      process.exit(0);
    }
  },
  (error) => {
    console.error(error.message);
    process.exit(1);
  }
);
