import assert from "node:assert/strict";
import { test } from "node:test";

import { PROFILES, SESSION_IDS, loadSession } from "../../app/js/logic/session.js";
import { initialState } from "../../app/js/logic/state.js";
import { viewModel } from "../../app/js/logic/view.js";
import { APP_URL, committedSessions, readJsonFromDisk, syntheticSession, viewAt } from "./helpers.js";

const SAMPLES = new URL("../data/samples/", APP_URL).href;

test("test_every_demo_session_replays_from_committed_files", async () => {
  const read = [];
  const sessions = await committedSessions((path) => {
    read.push(new URL(path, APP_URL).href);
    return readJsonFromDisk(path);
  });
  assert.equal(read.length, 21);
  assert.deepEqual(read.filter((url) => !url.startsWith(SAMPLES)), []);

  for (const sessionId of SESSION_IDS) {
    for (const profile of PROFILES) {
      for (const { start_s: time } of sessions[sessionId].events.windows) {
        const view = viewAt(sessions, time, { sessionId, profile });
        assert.equal(view.failure, null);
        assert.equal(view.map.regions.length, 4);
        assert.ok(view.inspector.chapters.length > 0);
        assert.equal(view.badge.status, "pass");
      }
    }
  }
  assert.deepEqual(
    viewModel(sessions, initialState(false)).sessions.map((s) => s.label),
    ["Subject 08 · Clear Spike", "Subject 05 · Steady", "Subject 01 · Noisy"],
  );
});

test("test_a_session_that_fails_names_its_file_and_spares_the_others", async () => {
  const broken = {
    "Subject05/events.json": () => Promise.reject(new Error("HTTP 404")),
    "Subject01/story.coach.json": () => readJsonFromDisk("../data/samples/Subject08/story.coach.json"),
  };
  const sessions = await committedSessions((path) => {
    const key = Object.keys(broken).find((file) => path.endsWith(file));
    return key ? broken[key]() : readJsonFromDisk(path);
  });
  for (const [sessionId, file] of [
    ["Subject05", "data/samples/Subject05/events.json"],
    ["Subject01", "data/samples/Subject01/story.coach.json"],
  ]) {
    const view = viewAt(sessions, 0, { sessionId });
    assert.equal(view.failure.file, file);
    assert.deepEqual([view.map, view.timeline, view.inspector], [null, null, null]);
    assert.equal(view.badge.status, "unverified");
    assert.ok(view.sessions.find((s) => s.id === sessionId).failed);
  }
  assert.equal(viewAt(sessions, 0).failure, null);

  const swapped = await loadSession("Subject08", (path) =>
    readJsonFromDisk(path.replace("Subject08/metrics.json", "Subject05/metrics.json")),
  );
  assert.equal(swapped.file, "data/samples/Subject08/metrics.json");

  const truncated = await loadSession("Subject08", async (path) => {
    const document = await readJsonFromDisk(path);
    if (path.endsWith("metrics.json")) {
      document.windows.pop();
    }
    return document;
  });
  assert.equal(truncated.file, "data/samples/Subject08/metrics.json");

  const uncited = await loadSession("Subject08", async (path) => {
    const document = await readJsonFromDisk(path);
    if (path.endsWith("events.json")) {
      document.events.pop();
    }
    return document;
  });
  assert.match(uncited.file, /^data\/samples\/Subject08\/story\.(coach|researcher)\.json$/);
});

test("test_sessions_without_events_or_of_low_quality_say_so", async () => {
  const sessions = await committedSessions();
  const quiet = viewAt(sessions, 80, { sessionId: "Subject05" });
  assert.deepEqual([quiet.timeline.events, quiet.inspector.evidence.pills], [[], []]);
  for (const message of [quiet.timeline.empty, quiet.inspector.evidence.empty]) {
    assert.match(message, /No sustained change met the detection rule/);
  }
  const clean = viewAt(sessions, 80);
  assert.equal(clean.inspector.evidence.empty, null);
  assert.equal(clean.timeline.empty, null);
  assert.equal(clean.inspector.context.detail, "Clean recording — full rest baseline available.");
  assert.equal(
    viewAt(sessions, 80, { profile: "researcher" }).inspector.context.detail,
    "Clean signal (11/11 rest, 11/11 task windows usable).",
  );
  assert.deepEqual(
    [59.9, 60].map((time) => viewAt(sessions, time).inspector.context.phase),
    ["Rest baseline", "Mental arithmetic"],
  );

  const noisyDetail = {
    coach: "Noisy recording — only 4 of 11 rest windows are usable, so findings have low confidence.",
    researcher: "Low-quality signal (4/11 clean rest, 4/11 clean task windows) — low confidence.",
  };
  for (const profile of PROFILES) {
    const noisy = viewAt(sessions, 80, { sessionId: "Subject01", profile });
    const { context, evidence } = noisy.inspector;
    assert.deepEqual([context.quality, context.detail], ["low_quality", noisyDetail[profile]]);
    assert.equal(
      context.splice,
      "Two separate 1-minute recordings of the same person (rest, then mental math), placed back-to-back at 01:00.",
    );
    assert.equal(evidence.disclaimer, "Demo on public PhysioNet EEG data · Not a medical tool.");
    assert.equal(noisy.timeline.hatches.length, 14);
  }

  const noisyTask = syntheticSession();
  Object.assign(noisyTask.events.quality, { status: "low_quality", clean_task_windows: 5 });
  assert.match(viewAt({ Subject08: noisyTask }, 0).inspector.context.detail, /only 5 of 11 task windows/);
  const mostlyClean = syntheticSession();
  mostlyClean.events.quality.clean_rest_windows = 9;
  assert.equal(
    viewAt({ Subject08: mostlyClean }, 0).inspector.context.detail,
    "Clean recording — rest baseline available.",
  );

  const unassessed = syntheticSession();
  unassessed.events.quality.status = "insufficient_baseline";
  unassessed.stories.coach.notices.push({ kind: "data_quality", text: "No events could be assessed." });
  const view = viewAt({ Subject08: unassessed }, 0);
  assert.equal(view.inspector.context.detail, "No events could be assessed.");
  assert.match(view.inspector.evidence.empty, /No events could be assessed/);
  assert.doesNotMatch(view.timeline.empty, /No sustained change/);
});

test("test_observable_signal_says_why_a_window_reads_as_it_does", async () => {
  const sessions = await committedSessions();
  const signalAt = (time, sessionId, profile = "coach") =>
    viewAt(sessions, time, { sessionId, profile }).inspector.signal;
  const textAt = (...input) => signalAt(...input).text;
  const facts = (signal) => signal.facts.map((fact) => [fact.label, fact.value]);

  assert.equal(
    textAt(51, "Subject01"),
    "Signal unreadable here — it swung past the accepted limit during this 10-second window, so it is skipped.",
  );
  assert.deepEqual(signalAt(51, "Subject01").facts, []);
  const excluded = signalAt(51, "Subject01", "researcher");
  assert.equal(
    excluded.text,
    "Artifact-flagged window excluded from scoring — regional Z-scores suppressed to avoid EOG/EMG noise.",
  );
  assert.deepEqual(facts(excluded), [["Channels over the limit", "T3"], ["Limit", "150 µV peak-to-peak"]]);

  const brief = "Brief fluctuation in this window, but it faded quickly and did not form a sustained shift.";
  assert.equal(textAt(5, "Subject05"), brief);
  assert.equal(textAt(85, "Subject05"), brief);
  assert.equal(
    textAt(55, "Subject01"),
    "Brief fluctuation in this window; the neighbouring signal cannot confirm a sustained shift.",
  );
  assert.equal(
    textAt(5, "Subject05", "researcher"),
    "Isolated threshold crossing — did not persist across 2 consecutive clean windows.",
  );
  assert.deepEqual(facts(signalAt(5, "Subject05", "researcher")), [
    ["Workload", "+2.08σ"],
    ["Engagement", "+2.10σ"],
    ["Threshold", "|Z| ≥ 2.0"],
  ]);

  assert.equal(textAt(20, "Subject08"), "Steady activity, close to this person’s normal resting state.");
  assert.equal(textAt(50, "Subject08"), textAt(20, "Subject08"));
  assert.equal(
    textAt(20, "Subject08", "researcher"),
    "Within normal resting range — no region exceeds the |Z| ≥ 2.0 threshold.",
  );
  assert.equal(textAt(55, "Subject08"), "Steady activity, close to this person’s normal resting state.");
  assert.equal(
    textAt(55, "Subject08", "researcher"),
    "Workload and engagement within normal resting range (|Z| < 2.0); some regional band scores exceed it.",
  );
  assert.equal(
    textAt(55, "Subject05"),
    "Overall effort is close to this person’s normal resting state, although some areas differ from it.",
  );

  assert.equal(
    textAt(105, "Subject08"),
    "Sustained rise in mental effort — activity stayed elevated across consecutive windows, strongest in the parietal area.",
  );
  assert.equal(textAt(75, "Subject08"), textAt(105, "Subject08"));
  assert.equal(
    textAt(105, "Subject08", "researcher"),
    "Sustained workload shift (|Z| ≥ 2.0 across ≥ 2 consecutive clean windows), peaking in the parietal region (evt-002 peak +5.92σ).",
  );
  assert.deepEqual(facts(signalAt(105, "Subject08", "researcher")), [
    ["Workload", "+5.92σ"],
    ["Engagement", "+1.38σ"],
  ]);
  assert.match(textAt(60, "Subject08", "researcher"), /evt-001 mean shift \+3\.55σ, evt-002 peak \+5\.92σ/);
  assert.match(textAt(75, "Subject08", "researcher"), /Engagement: isolated threshold crossing/);

  const falling = syntheticSession();
  falling.events.events = [
    { event_id: "evt-001", type: "engagement_drop", metric: "engagement", start_s: 10, end_s: 25, window_indices: [2, 3], peak_value: -2.5, threshold_used: -2, primary_region: "frontal", confidence: "high" },
  ];
  falling.events.windows[2].engagement_z = -2.5;
  assert.equal(
    viewAt({ Subject08: falling }, 10).inspector.signal.text,
    "Sustained drop in engagement — activity stayed low across consecutive windows, strongest in the frontal area.",
  );

  const returning = syntheticSession();
  returning.events.events = [
    { event_id: "evt-001", type: "state_transition", metric: "workload", start_s: 40, end_s: 75, window_indices: [8, 9, 12, 13], peak_value: -3, threshold_used: 2, primary_region: "frontal", confidence: "high" },
  ];
  for (const index of [8, 9]) {
    returning.events.windows[index].workload_z = 3;
  }
  const returnAt = (time) => viewAt({ Subject08: returning }, time).inspector.signal.text;
  assert.equal(
    returnAt(40),
    "Sustained rise in mental effort — activity stayed elevated across consecutive windows, strongest in the frontal area.",
  );
  returning.events.windows[12].workload_z = 1;
  returning.events.windows[13].workload_z = -3;
  assert.equal(returnAt(60), "Steady activity, close to this person’s normal resting state.");
  assert.equal(
    returnAt(65),
    "Brief fluctuation in this window, but it faded quickly and did not form a sustained shift.",
  );

  const rising = syntheticSession();
  for (const index of [2, 3, 4]) {
    rising.events.windows[index].engagement_z = 3;
  }
  const signalOf = (time) => viewAt({ Subject08: rising }, time).inspector.signal.text;
  for (const time of [15, 20]) {
    assert.equal(
      signalOf(time),
      "Engagement stays outside the usual range for several windows, but this is not counted as a sustained shift.",
    );
  }
  rising.events.windows[11].engagement_z = 2;
  rising.events.windows[12].engagement_z = -3;
  assert.equal(
    signalOf(55),
    "Brief fluctuation in this window; the neighbouring signal cannot confirm a sustained shift.",
  );
  assert.equal(signalOf(60), brief);
  rising.events.windows[12].engagement_z = -2;
  assert.match(signalOf(55), /cannot confirm/);
  rising.events.windows[22].engagement_z = 3;
  assert.match(signalOf(110), /cannot confirm/);

  const partial = syntheticSession();
  partial.events.windows[4].workload_z = null;
  const partialAt = (profile) => viewAt({ Subject08: partial }, 20, { profile }).inspector.signal.text;
  assert.equal(
    partialAt("coach"),
    "Engagement is close to this person’s normal resting state; mental effort has no score in this window.",
  );
  assert.equal(
    partialAt("researcher"),
    "Engagement within normal resting range (|Z| < 2.0); workload has no score.",
  );
  partial.events.windows[4].regions.frontal.theta_z = 3;
  assert.equal(
    partialAt("coach"),
    "Engagement is close to this person’s normal resting state, although some areas differ from it; mental effort has no score in this window.",
  );
  assert.equal(
    partialAt("researcher"),
    "Engagement within normal resting range (|Z| < 2.0); workload has no score. Some regional band scores exceed it.",
  );

  rising.events.windows[8].workload_z = null;
  rising.events.windows[8].engagement_z = null;
  assert.match(signalOf(40), /no score/);
});
