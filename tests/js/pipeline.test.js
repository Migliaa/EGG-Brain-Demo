import assert from "node:assert/strict";
import { test } from "node:test";

import { loadSession, SESSION_IDS } from "../../app/js/logic/session.js";
import { initialState } from "../../app/js/logic/state.js";
import { timeAt, timePosition, tracePoints } from "../../app/js/logic/trace.js";
import { viewModel } from "../../app/js/logic/view.js";
import {
  APP_URL,
  committedSessions,
  flagWindow,
  play,
  readJsonFromDisk,
  stateAt,
  syntheticSession,
  viewAt,
} from "./helpers.js";

const SAMPLES = new URL("../data/samples/", APP_URL).href;
const FULL = { startS: 0, endS: 120 };

const inspectorAt = (sessions, timeS, changes = {}) =>
  viewAt(sessions, timeS, { view: "pipeline", ...changes }).pipeline;

const spans = (steps) => steps.map(({ startS, endS }) => [startS, endS]);

test("test_charts_share_one_time_range", async () => {
  const sessions = await committedSessions();
  let state = play(stateAt(30), { type: "view", view: "pipeline" });
  const rangeAfter = (...actions) => {
    state = play(state, ...actions);
    const { range, overview } = viewModel(sessions, state).pipeline;
    assert.deepEqual([overview.range, overview.visible], [FULL, range]);
    assert.ok(range.startS >= 0 && range.endS <= 120);
    assert.ok(range.endS - range.startS >= 5);
    return [range.startS, range.endS];
  };

  assert.deepEqual(rangeAfter(), [0, 120]);
  assert.deepEqual(rangeAfter({ type: "zoom", fromS: 80, toS: 40 }), [40, 80]);
  assert.deepEqual(rangeAfter({ type: "channel", channel: "Pz" }), [40, 80]);
  assert.deepEqual(rangeAfter({ type: "metric", metric: "engagement" }), [40, 80]);
  assert.deepEqual(rangeAfter({ type: "session", sessionId: "Subject01" }), [40, 80]);
  assert.deepEqual(rangeAfter({ type: "pan", fraction: 0.25 }), [50, 90]);
  assert.deepEqual(rangeAfter({ type: "pan", fraction: 5 }), [80, 120]);
  assert.deepEqual(rangeAfter({ type: "scroll", startS: -10 }), [0, 40]);
  assert.deepEqual(rangeAfter({ type: "zoomBy", factor: 0.5 }), [10, 30]);
  assert.deepEqual(rangeAfter({ type: "zoomBy", factor: 0.01 }), [17.5, 22.5]);
  assert.deepEqual(rangeAfter({ type: "zoomBy", factor: 100 }), [0, 120]);
  assert.deepEqual(rangeAfter({ type: "zoom", fromS: 119, toS: 120 }), [115, 120]);
  assert.deepEqual(rangeAfter({ type: "resetZoom" }), [0, 120]);
  assert.deepEqual(
    [state.channel, state.metric, state.sessionId],
    ["Pz", "engagement", "Subject01"],
  );

  const range = { startS: 40, endS: 80 };
  assert.deepEqual([40, 60, 80].map((time) => timePosition(range, 800, time)), [0, 400, 800]);
  assert.equal(timeAt(range, 800, 400), 60);
  assert.deepEqual([timeAt(range, 800, -5), timeAt(range, 800, 900)], [40, 80]);
});

test("test_traces_keep_every_extreme_at_any_zoom", async () => {
  const samples = Array.from({ length: 6000 }, () => 0);
  samples[3001] = 900;
  samples[3002] = -700;
  for (const range of [FULL, { startS: 55, endS: 65 }, { startS: 60, endS: 120 }]) {
    const points = tracePoints(samples, 50, range, 300);
    const values = points.map(([, value]) => value);
    assert.equal(Math.max(...values), 900);
    assert.equal(Math.min(...values), -700);
    assert.ok(points.length <= 600);
    assert.ok(points.every(([time]) => time >= range.startS && time <= range.endS));
    assert.ok(points.every(([time], at) => at === 0 || time > points[at - 1][0]));
  }
  assert.deepEqual(tracePoints([1, 2, 3, 4], 2, { startS: 0.5, endS: 1.5 }, 100), [
    [0.5, 2],
    [1, 3],
    [1.5, 4],
  ]);

  const session = syntheticSession();
  session.preview.channels.Fz.raw[10] = -73;
  session.preview.channels.Fz.filtered[20] = 41;
  const sessions = { Subject08: session };
  const limit = inspectorAt(sessions, 0).voltageLimit;
  assert.equal(limit, 80);
  assert.equal(inspectorAt(sessions, 0, { range: { startS: 60, endS: 65 } }).voltageLimit, limit);
  assert.equal(inspectorAt(sessions, 0, { channel: "Pz" }).voltageLimit, 10);
});

test("test_z_chart_shows_baseline_thresholds_and_events", async () => {
  const sessions = await committedSessions();
  const workload = inspectorAt(sessions, 0);
  assert.deepEqual(workload.z.band, [-1, 1]);
  assert.deepEqual(workload.z.thresholds, [
    { value: 2, label: "peak" },
    { value: -2, label: "" },
  ]);
  assert.deepEqual(workload.z.domain, [-3, 6]);
  assert.deepEqual(inspectorAt(sessions, 0, { metric: "engagement" }).z.domain, [-3, 6]);
  assert.deepEqual(inspectorAt(sessions, 0, { sessionId: "Subject05" }).z.domain, [-3, 3]);
  assert.deepEqual(workload.boundary, { timeS: 60, label: "recordings joined" });

  const [shift, peak] = workload.z.events;
  assert.deepEqual(spans([shift, peak]), [
    [45, 75],
    [60, 120],
  ]);
  assert.deepEqual([shift.lane, peak.lane, workload.z.laneCount], [0, 1, 2]);
  assert.equal(shift.label, "Workload transition · mean shift +3.55σ · high confidence");
  assert.equal(peak.label, "Workload peak · high confidence");
  assert.deepEqual(
    shift.dots.map((dot) => dot.timeS),
    [47.5, 52.5, 62.5, 67.5],
  );
  assert.equal(peak.dots.length, 11);
  assert.equal(Math.max(...peak.dots.map((dot) => dot.z)), 5.915);
  assert.ok(shift.dots.every((dot) => dot.z !== 3.551));
  assert.equal(workload.z.noEvents, null);

  const engagement = inspectorAt(sessions, 0, { metric: "engagement" });
  assert.deepEqual(engagement.z.thresholds, [
    { value: 2, label: "" },
    { value: -2, label: "drop" },
  ]);
  assert.deepEqual(engagement.z.events, []);
  assert.equal(engagement.z.noEvents, "No engagement event in this session.");
  assert.deepEqual(inspectorAt(sessions, 0, { sessionId: "Subject05" }).z.events, []);

  const strict = syntheticSession();
  strict.events.detection.z_threshold = 2.5;
  assert.deepEqual(
    inspectorAt({ Subject08: strict }, 0).z.thresholds.map((line) => line.value),
    [2.5, -2.5],
  );
});

test("test_flagged_window_is_never_a_score", async () => {
  const sessions = await committedSessions();
  const noisy = inspectorAt(sessions, 0, { sessionId: "Subject01", channel: "Pz" });
  const flagged = sessions.Subject01.metrics.windows.filter((window) => window.artifact_flag);
  assert.equal(noisy.flags.length, 14);
  assert.deepEqual(
    noisy.flags.map((flag) => flag.channels),
    flagged.map((window) => window.artifact_channels),
  );
  const scored = noisy.z.runs.flat().map((step) => step.index);
  assert.ok(noisy.flags.every((flag) => !scored.includes(flag.index)));
  assert.equal(scored.length, 9);
  for (const run of noisy.z.runs) {
    assert.ok(run.every((step, at) => at === 0 || step.index === run[at - 1].index + 1));
  }
  assert.deepEqual(spans(noisy.flags.slice(0, 2)), [
    [0, 5],
    [5, 10],
  ]);

  const session = syntheticSession();
  flagWindow(session, 4);
  const built = inspectorAt({ Subject08: session }, 20);
  assert.deepEqual(spans(built.flags), [[20, 25]]);
  assert.deepEqual(
    built.z.runs.map((run) => run.map((step) => step.index)),
    [[0, 1, 2, 3], Array.from({ length: 18 }, (_, at) => at + 5)],
  );
  assert.ok(built.z.runs.flat().every((step) => step.z === 0));
  assert.equal(built.z.runs.at(-1).at(-1).endS, 120);
  assert.equal(built.z.empty, null);

  const disagreeing = syntheticSession();
  disagreeing.metrics.windows[4].artifact_flag = true;
  const runs = inspectorAt({ Subject08: disagreeing }, 20).z.runs;
  assert.ok(runs.flat().every((step) => step.index !== 4));

  for (const [status, reason] of [
    ["insufficient", /too few clean rest windows/],
    ["degenerate", /does not vary/],
  ]) {
    const unscorable = syntheticSession();
    unscorable.events.baseline_stats.workload.status = status;
    for (const window of unscorable.events.windows) {
      window.workload_z = null;
    }
    const empty = inspectorAt({ Subject08: unscorable }, 20);
    assert.deepEqual(empty.z.runs, []);
    assert.match(empty.z.empty, reason);
    assert.match(empty.readout.score, reason);
  }
});

test("test_hover_reads_the_three_charts_at_one_instant", async () => {
  const sessions = await committedSessions();
  const { channels } = sessions.Subject08.preview;
  const { windows } = sessions.Subject08.events;
  for (const [timeS, sample, index] of [
    [0, 0, 0],
    [59.98, 2999, 11],
    [60, 3000, 12],
    [120, 5999, 22],
  ]) {
    const view = inspectorAt(sessions, 33, { hoverS: timeS });
    assert.equal(view.readout.raw, `${channels.Fz.raw[sample].toFixed(1)} µV`);
    assert.equal(view.readout.filtered, `${channels.Fz.filtered[sample].toFixed(1)} µV`);
    assert.equal(view.readout.time, `${timeS.toFixed(2)} s`);
    assert.deepEqual(view.hover, {
      timeS,
      startS: windows[index].start_s,
      endS: windows[index].end_s,
    });
    assert.match(view.readout.score, /σ$/);
    assert.equal(view.readout.artifact, null);
  }
  const idle = inspectorAt(sessions, 60);
  assert.equal(idle.hover, null);
  assert.equal(idle.readout.time, "60.00 s");
  assert.equal(idle.readout.window, "01:00–01:10");
  assert.equal(idle.playheadS, 60);

  const noisy = { sessionId: "Subject01", hoverS: 61 };
  const other = inspectorAt(sessions, 0, noisy);
  assert.equal(other.readout.score, "no score: artifact window");
  assert.equal(other.readout.artifact, "Over 150 µV: P4, O1 · Fz is not one of them");
  const named = inspectorAt(sessions, 0, { ...noisy, hoverS: 16, channel: "Pz" });
  assert.equal(named.readout.artifact, "Over 150 µV: F8, Pz, T3 · includes Pz");
});

test("test_switching_view_keeps_session_and_time", async () => {
  const sessions = await committedSessions();
  const story = { ...initialState(false), profile: "researcher", timeS: 100 };
  const zoomed = { ...story, range: { startS: 0, endS: 20 } };
  const entered = play(zoomed, { type: "view", view: "pipeline" });
  assert.deepEqual(
    [entered.sessionId, entered.profile, entered.timeS, entered.playing],
    ["Subject08", "researcher", 100, false],
  );
  assert.deepEqual(entered.range, { startS: 90, endS: 110 });
  const held = play({ ...zoomed, timeS: 10 }, { type: "view", view: "pipeline" });
  assert.deepEqual(held.range, zoomed.range);

  const view = viewModel(sessions, entered);
  assert.deepEqual([view.view, view.pipeline.playheadS], ["pipeline", 100]);
  assert.deepEqual(
    view.views.map((choice) => [choice.label, choice.selected]),
    [
      ["Story View", false],
      ["Pipeline Inspector", true],
    ],
  );

  const clicked = play(entered, { type: "seek", timeS: 95 }, { type: "view", view: "story" });
  const back = viewModel(sessions, clicked);
  assert.deepEqual([back.view, back.timeS, back.pipeline], ["story", 95, null]);
  assert.equal(back.inspector.windowLabel, "01:35–01:45");

  const [shift] = view.pipeline.z.events;
  const selected = play(entered, shift.select);
  assert.ok(selected.range.startS <= selected.timeS && selected.timeS <= selected.range.endS);
  assert.equal(selected.range.endS - selected.range.startS, 20);
  assert.ok(viewModel(sessions, selected).pipeline.z.events[0].selected);
  const told = viewModel(sessions, play(selected, { type: "view", view: "story" }));
  assert.equal(told.timeS, shift.select.timeS);
  assert.ok(told.inspector.evidence.pills[0].selected);
  assert.ok(told.map.regions.some((region) => region.outlined));
});

test("test_every_demo_session_feeds_the_inspector", async () => {
  const read = [];
  const sessions = await committedSessions((path) => {
    read.push(new URL(path, APP_URL).href);
    return readJsonFromDisk(path);
  });
  assert.equal(read.filter((url) => url.endsWith("signal_preview.json")).length, 3);
  assert.deepEqual(
    read.filter((url) => !url.startsWith(SAMPLES)),
    [],
  );
  for (const sessionId of SESSION_IDS) {
    for (const channel of ["Fz", "Pz"]) {
      for (const metric of ["workload", "engagement"]) {
        const view = inspectorAt(sessions, 80, { sessionId, channel, metric });
        assert.equal(view.failure, null);
        assert.equal(view.raw.samples.length, 6000);
        assert.equal(view.filtered.samples.length, 6000);
        assert.ok(view.z.runs.length > 0);
        assert.equal(view.raw.title, "Released signal (already cleaned by the authors)");
        assert.equal(
          view.filtered.note,
          "Zero-phase FIR · band-pass 1–40 Hz · notch 50 Hz · computed at 500 Hz, shown at 50 Hz",
        );
      }
    }
  }
});

test("test_unreadable_preview_spares_the_story", async () => {
  const edit = (change) => async (path) => {
    const document = await readJsonFromDisk(path);
    if (path.endsWith("signal_preview.json")) {
      change(document);
    }
    return document;
  };
  const broken = [
    (path) =>
      path.endsWith("signal_preview.json")
        ? Promise.reject(new Error("HTTP 404"))
        : readJsonFromDisk(path),
    edit((document) => (document.subject_id = "Subject05")),
    edit((document) => document.channels.Pz.filtered.pop()),
    edit((document) => (document.channels.Fz.raw[7] = null)),
    edit((document) => delete document.channels.Pz),
    edit((document) => (document.sampling_rate_hz = 500)),
  ];
  for (const readJson of broken) {
    const sessions = { Subject08: await loadSession("Subject08", readJson) };
    const view = viewAt(sessions, 80, { view: "pipeline" });
    assert.equal(view.pipeline.failure.file, "data/samples/Subject08/signal_preview.json");
    assert.ok(view.pipeline.failure.message);
    const story = viewAt(sessions, 80);
    assert.equal(story.failure, null);
    assert.ok(story.inspector.chapters.length > 0);
  }
  const lost = await loadSession("Subject08", (path) =>
    path.endsWith("events.json") ? Promise.reject(new Error("HTTP 404")) : readJsonFromDisk(path),
  );
  assert.equal(
    inspectorAt({ Subject08: lost }, 0).failure.file,
    "data/samples/Subject08/events.json",
  );
});
