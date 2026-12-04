import assert from "node:assert/strict";
import { test } from "node:test";

import { PROFILES, SESSION_IDS, activeWindowIndex } from "../../app/js/logic/session.js";
import { committedSessions, flagWindow, regionOf, syntheticSession, viewAt } from "./helpers.js";

test("test_active_window_follows_the_time", async () => {
  const sessions = await committedSessions();
  const { windows } = sessions.Subject08.events;
  const indices = [0, 4.9, 5, 119.9, 120].map((time) => activeWindowIndex(windows, time));
  assert.deepEqual(indices, [0, 0, 1, 22, 22]);

  let references = 0;
  for (const sessionId of SESSION_IDS) {
    for (const profile of PROFILES) {
      for (const chapter of sessions[sessionId].stories[profile].chapters) {
        for (const { timestamp_s: time } of chapter.evidence_refs) {
          const view = viewAt(sessions, time, { sessionId, profile });
          assert.equal(view.map.windowStartS, time);
          references += 1;
        }
      }
    }
  }
  assert.equal(references, 8);
  assert.equal(viewAt(sessions, 55).inspector.windowLabel, "00:55–01:05");
});

test("test_map_shows_dominant_band_and_size_of_its_z", () => {
  const session = syntheticSession();
  const powers = {
    frontal: { theta: 9, alpha: 2, beta: 1 },
    parietal: { theta: 2, alpha: 9, beta: 1 },
    temporal: { theta: 2, alpha: 3, beta: 9 },
    occipital: { theta: 1, alpha: 5, beta: 4 },
  };
  const scores = {
    frontal: { theta_z: 1, alpha_z: -9, beta_z: -9 },
    parietal: { theta_z: 0.1, alpha_z: -4, beta_z: 0.1 },
    temporal: { theta_z: 9, alpha_z: 9, beta_z: -0.5 },
    occipital: { theta_z: 9, alpha_z: -8, beta_z: 9 },
  };
  session.metrics.windows[0].regions = powers;
  session.events.windows[0].regions = scores;
  const view = viewAt({ Subject08: session }, 0, { profile: "researcher" });

  const shown = view.map.regions.map(({ id, band, opacity, glow, sign }) => ({ id, band, opacity, glow, sign }));
  assert.deepEqual(shown, [
    { id: "frontal", band: "theta", opacity: 0.4375, glow: 0.25, sign: "▲" },
    { id: "parietal", band: "alpha", opacity: 1, glow: 1, sign: "▼" },
    { id: "temporal", band: "beta", opacity: 0.34375, glow: 0.125, sign: "▼" },
    { id: "occipital", band: "alpha", opacity: 1, glow: 1, sign: "▼" },
  ]);
  assert.equal(regionOf(view, "parietal").label, "alpha ▼ 4.00");
  assert.match(regionOf(view, "parietal").tooltip, /alpha, 8–13 Hz.*4\.00 standard deviations below/);
  assert.match(regionOf(view, "frontal").tooltip, /1\.00 standard deviations above/);
});

test("test_unscored_region_is_never_shown_as_zero", () => {
  const session = syntheticSession();
  for (const index of [0, 5, 22]) {
    flagWindow(session, index);
  }
  session.events.windows[1].regions.frontal.theta_z = null;
  session.events.baseline_stats.regions.frontal.theta.status = "degenerate";
  session.events.windows[1].regions.parietal.theta_z = 0;
  const sessions = { Subject08: session };
  const unscored = { usable: false, band: null, z: null, opacity: null, glow: null, sign: "" };
  const readings = (region) =>
    Object.fromEntries(Object.keys(unscored).map((key) => [key, region[key]]));

  const flagged = viewAt(sessions, 0);
  for (const [profile, label] of [["coach", "Unreadable"], ["researcher", "no score"]]) {
    for (const region of viewAt(sessions, 0, { profile }).map.regions) {
      assert.deepEqual(readings(region), unscored);
      assert.equal(region.label, label);
      assert.match(region.tooltip, /flagged for artifacts/);
    }
  }
  assert.equal(flagged.map.artifact, true);
  assert.equal(flagged.moment.tone, "artifact");

  session.events.windows[2].artifact_flag = true;
  assert.deepEqual(viewAt(sessions, 10).map.regions.map((r) => r.usable), [false, false, false, false]);
  session.events.windows[2].artifact_flag = false;

  const researcher = { profile: "researcher" };
  const partly = viewAt(sessions, 5, researcher);
  assert.deepEqual(readings(regionOf(partly, "frontal")), unscored);
  assert.equal(regionOf(partly, "frontal").label, "no score");
  assert.match(regionOf(partly, "frontal").tooltip, /does not vary/);
  const level = regionOf(partly, "parietal");
  assert.deepEqual(
    [level.usable, level.band, level.opacity, level.glow, level.sign],
    [true, "theta", 0.25, 0, ""],
  );
  assert.match(level.tooltip, /at this subject’s rest level/);

  session.events.baseline_stats.regions.frontal.theta.status = "insufficient";
  assert.match(regionOf(viewAt(sessions, 5), "frontal").tooltip, /too few clean rest windows/);
  assert.equal(regionOf(viewAt(sessions, 5), "frontal").label, "Unreadable");

  assert.deepEqual(flagged.timeline.hatches, [
    { startS: 0, endS: 5 },
    { startS: 25, endS: 30 },
    { startS: 110, endS: 120 },
  ]);
});

test("test_coach_labels_say_the_state_in_words_without_numbers", async () => {
  const session = syntheticSession();
  const cases = [
    ["theta", 3, "High effort"],
    ["alpha", -4, "Active focus"],
    ["beta", 2.5, "Active focus"],
    ["alpha", 2, "Calm"],
    ["theta", -3, "Quieter than rest"],
    ["beta", -3, "Quieter than rest"],
    ["alpha", -1.999, "Near rest"],
    ["theta", 0, "Near rest"],
  ];
  for (const [band, z, label] of cases) {
    session.metrics.windows[0].regions.frontal = { theta: 1, alpha: 1, beta: 1, [band]: 9 };
    session.events.windows[0].regions.frontal[`${band}_z`] = z;
    assert.equal(regionOf(viewAt({ Subject08: session }, 0), "frontal").label, label, `${band} ${z}`);
  }

  const sessions = await committedSessions();
  for (const sessionId of SESSION_IDS) {
    for (const { start_s: time } of sessions[sessionId].events.windows) {
      const view = viewAt(sessions, time, { sessionId });
      for (const { label, tooltip } of view.map.regions) {
        assert.doesNotMatch(label, /[0-9▲▼σ]/);
        assert.doesNotMatch(tooltip, /standard deviations|[▲▼σ]/);
      }
      assert.equal(
        view.map.note,
        "Color shows the dominant brainwave; stronger shading means a larger shift from rest.",
      );
    }
  }
});
