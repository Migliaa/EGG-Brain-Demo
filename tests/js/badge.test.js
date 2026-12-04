import assert from "node:assert/strict";
import { test } from "node:test";

import { loadSession } from "../../app/js/logic/session.js";
import { committedSessions, readJsonFromDisk, syntheticSession, viewAt } from "./helpers.js";

function report(changes = {}) {
  return {
    session_id: "Subject08",
    profile: "coach",
    verdict: "pass",
    checked: { values: 1, timestamps: 0, event_ids: 0, evidence_refs: 0 },
    violations: [],
    ...changes,
  };
}

function badgeFor(coachReport) {
  const session = syntheticSession();
  session.reports.coach = coachReport;
  return viewAt({ Subject08: session }, 0).badge;
}

test("test_badge_claims_no_more_than_the_report", async () => {
  const sessions = await committedSessions();
  const passed = viewAt(sessions, 0).badge;
  assert.deepEqual([passed.status, passed.label], ["pass", "✓ Verified against data"]);
  assert.equal(passed.summary, "9 references verified · 0 mismatches");
  assert.deepEqual(passed.counts.map((c) => [c.label, c.value]), [
    ["Timestamps", 6],
    ["Event links", 2],
    ["Numeric values", 1],
  ]);
  assert.match(passed.subtitle, /^Every number, timestamp, and event in the AI summary is checked/);
  assert.equal(passed.note, "Checks numbers, times and event links; not meaning or direction.");
  const empty = viewAt(sessions, 0, { sessionId: "Subject05", profile: "researcher" }).badge;
  assert.deepEqual(
    [empty.status, empty.label, empty.summary, empty.counts],
    ["pass", "✓ Verified against data", "No numeric claims to verify", []],
  );
  assert.equal(badgeFor(report()).summary, "1 reference verified · 0 mismatches");

  const violations = [
    { kind: "value", chapter_id: "ch-01", field: "narrative", detail: "9.9 is not supported" },
    { kind: "story_contract", chapter_id: null, field: null, detail: "stale source hash" },
  ];
  const failed = badgeFor(report({ verdict: "fail", violations }));
  assert.deepEqual([failed.status, failed.label], ["fail", "✕ Failed · 2 violations"]);
  assert.equal(failed.summary, "1 reference checked · 2 mismatches");
  assert.deepEqual(failed.violations, [
    "value, ch-01 narrative: 9.9 is not supported",
    "story_contract: stale source hash",
  ]);
  assert.equal(badgeFor(report({ verdict: "fail", violations: [violations[1]] })).label, "✕ Failed · 1 violation");

  const unproven = [
    null,
    report({ session_id: "Subject05" }),
    report({ profile: "researcher" }),
    report({ violations }),
    report({ verdict: "unknown" }),
    report({ checked: { values: 1 } }),
    report({ violations: undefined }),
    report({ verdict: "fail", violations: [null] }),
    report({ verdict: "fail", violations: ["stale source hash"] }),
  ];
  for (const candidate of unproven) {
    const badge = badgeFor(candidate);
    assert.deepEqual(
      [badge.status, badge.label, badge.counts, badge.summary, badge.subtitle],
      ["unverified", "Not verified", [], null, null],
    );
  }

  const missing = await loadSession("Subject08", (path) =>
    path.includes("eval_report") ? Promise.reject(new Error("HTTP 404")) : readJsonFromDisk(path),
  );
  assert.equal(missing.ok, true);
  assert.equal(viewAt({ Subject08: missing }, 0).badge.status, "unverified");
});
