import assert from "node:assert/strict";
import { test } from "node:test";

import { initialState } from "../../app/js/logic/state.js";
import { viewModel } from "../../app/js/logic/view.js";
import { committedSessions, play, stateAt, viewAt } from "./helpers.js";

const activeChapters = (view) => view.inspector.chapters.filter((c) => c.active).map((c) => c.id);
const pills = (view) => view.inspector.evidence.pills;
const outlined = (view) => view.map.regions.filter((r) => r.outlined).map((r) => r.id);

test("test_chapters_and_evidence_follow_the_time", async () => {
  const sessions = await committedSessions();
  const chapterAt = (time, sessionId = "Subject08") => activeChapters(viewAt(sessions, time, { sessionId }));
  assert.deepEqual([0, 44.9, 45, 119.9, 120].map((t) => chapterAt(t)), [
    ["ch-01"], ["ch-01"], ["ch-02"], ["ch-02"], ["ch-02"],
  ]);
  for (const gap of [60, 69.9, 85, 105, 120]) {
    assert.deepEqual(chapterAt(gap, "Subject01"), [], `at ${gap} s`);
  }
  assert.deepEqual(chapterAt(70, "Subject01"), ["ch-02"]);

  const activePills = (time) => pills(viewAt(sessions, time)).filter((p) => p.active).map((p) => p.eventId);
  assert.deepEqual(activePills(44.9), []);
  assert.deepEqual(activePills(45), ["evt-001"]);
  assert.deepEqual(activePills(60), ["evt-001", "evt-002"]);
  assert.deepEqual(activePills(75), ["evt-002"]);
  assert.deepEqual(activePills(120), ["evt-002"]);

  assert.deepEqual(pills(viewAt(sessions, 0)).map((p) => [p.text, p.tag]), [
    ["Shift to focus · 00:45–01:15", "evt-001"],
    ["Peak mental load · 01:00–02:00", "evt-002"],
  ]);
  const researcher = pills(viewAt(sessions, 0, { profile: "researcher" }));
  assert.deepEqual(researcher.map((p) => [p.text, p.tag]), [
    ["Workload transition · Parietal (+3.55σ)", "evt-001"],
    ["Workload peak · Parietal (+5.92σ)", "evt-002"],
  ]);
  assert.match(researcher[0].tooltip, /mean Z shift 3\.551/);
  assert.match(researcher[1].tooltip, /peak Z 5\.915/);
  const footnote = (profile) => viewAt(sessions, 0, { profile }).inspector.evidence.footnote;
  assert.match(footnote("researcher"), /standard deviations.*not comparable/);
  assert.equal(footnote("coach"), null);
  assert.equal(
    pills(viewAt(sessions, 0, { sessionId: "Subject01" }))[0].text,
    "Peak mental load · 01:10–01:25 · low confidence",
  );
  const lines = viewAt(sessions, 0).timeline.events.map((m) => [m.eventId, m.startS, m.endS, m.lane]);
  assert.deepEqual(lines, [["evt-001", 45, 75, 0], ["evt-002", 60, 120, 1]]);

  const { interpretation } = viewAt(sessions, 50).inspector;
  assert.equal(interpretation.title, "The shift to mental arithmetic");
  assert.equal(interpretation.label, "AI summary · 00:45–02:00");
  assert.equal(
    viewAt(sessions, 0, { profile: "researcher" }).map.note,
    "Dominant frequency band per cortical region; shading intensity reflects |Z| from rest baseline.",
  );
  const between = viewAt(sessions, 65, { sessionId: "Subject01" }).inspector;
  assert.equal(between.interpretation, null);
  assert.match(between.gap, /next one starts at 01:10/);
  assert.doesNotMatch(viewAt(sessions, 120, { sessionId: "Subject01" }).inspector.gap, /next/);
});

test("test_selecting_a_reference_moves_timeline_and_map", async () => {
  const sessions = await committedSessions();
  const playing = initialState(false);
  const view = viewModel(sessions, playing);
  const pill = pills(view)[1];
  const marker = view.timeline.events[1];
  assert.deepEqual(marker.select, pill.select);

  const selected = play(playing, pill.select);
  assert.deepEqual([selected.timeS, selected.playing], [105, false]);
  const shown = viewModel(sessions, selected);
  assert.equal(shown.map.windowStartS, 105);
  assert.deepEqual(outlined(shown), ["parietal"]);
  assert.deepEqual(pills(shown).filter((p) => p.selected).map((p) => p.eventId), ["evt-002"]);
  assert.deepEqual(shown.timeline.events.filter((m) => m.selected).map((m) => m.eventId), ["evt-002"]);

  const chapter = view.inspector.chapters[1];
  const moved = play(selected, chapter.select);
  assert.deepEqual([moved.timeS, moved.playing], [45, false]);
  assert.deepEqual(outlined(viewModel(sessions, moved)), []);
  for (const next of [{ type: "seek", timeS: 10 }, { type: "play" }, { type: "toggle" }, { type: "restart" }]) {
    assert.deepEqual(outlined(viewModel(sessions, play(selected, next))), [], next.type);
  }
  assert.deepEqual(outlined(viewModel(sessions, play(selected, { type: "speed", speed: 1 }))), ["parietal"]);
  assert.deepEqual(outlined(viewAt(sessions, 105)), []);
  assert.deepEqual(play(stateAt(0), { type: "seek", timeS: 500 }).timeS, 120);
  assert.deepEqual(play(stateAt(0), { type: "seek", timeS: -3 }).timeS, 0);
});

test("test_profile_switch_keeps_the_moment", async () => {
  const sessions = await committedSessions();
  const before = play(
    initialState(false),
    { type: "select", eventId: "evt-002", timeS: 105 },
    { type: "speed", speed: 2 },
  );
  const researcher = play(before, { type: "profile", profile: "researcher" });
  assert.deepEqual(researcher, { ...before, profile: "researcher" });
  const view = viewModel(sessions, researcher);
  assert.equal(view.inspector.interpretation.title, "From rest to arithmetic");
  assert.deepEqual(outlined(view), ["parietal"]);

  const running = { ...before, playing: true };
  assert.deepEqual(play(running, { type: "profile", profile: "researcher" }), {
    ...running,
    profile: "researcher",
  });
  assert.deepEqual(play(running, { type: "session", sessionId: "Subject01" }), {
    ...running,
    sessionId: "Subject01",
    selectedEventId: null,
  });
});

test("test_playback_starts_before_the_task_and_yields_to_the_reader", () => {
  const opening = {
    sessionId: "Subject08",
    profile: "coach",
    timeS: 55,
    playing: true,
    speed: 4,
    selectedEventId: null,
    view: "story",
    channel: "Fz",
    metric: "workload",
    range: { startS: 0, endS: 120 },
    hoverS: null,
  };
  assert.deepEqual(initialState(false), opening);
  assert.deepEqual(initialState(true), { ...opening, playing: false });

  const tick = (elapsedS) => ({ type: "tick", elapsedS });
  assert.equal(play(opening, tick(1)).timeS, 59);
  assert.equal(play(opening, { type: "speed", speed: 1 }, tick(1)).timeS, 56);
  assert.equal(play(opening, { type: "speed", speed: 1 }).playing, true);
  assert.deepEqual(play(initialState(true), tick(1)), initialState(true));

  const scrubbed = play(opening, { type: "seek", timeS: 30 });
  assert.deepEqual([scrubbed.timeS, scrubbed.playing], [30, false]);
  assert.equal(play(opening, { type: "toggle" }).playing, false);
  assert.equal(play(scrubbed, { type: "toggle" }).playing, true);
  assert.equal(play(scrubbed, { type: "play" }).timeS, 30);

  const ended = play(opening, tick(100));
  assert.deepEqual([ended.timeS, ended.playing], [120, false]);
  for (const type of ["play", "toggle"]) {
    const again = play(ended, { type });
    assert.deepEqual([again.timeS, again.playing], [0, true]);
  }
  const restartedStill = play(ended, { type: "restart" });
  assert.deepEqual([restartedStill.timeS, restartedStill.playing], [0, false]);
  const restartedRunning = play(opening, { type: "restart" });
  assert.deepEqual([restartedRunning.timeS, restartedRunning.playing], [0, true]);
});

test("test_event_badge_appears_only_at_notable_moments", async () => {
  const sessions = await committedSessions();
  const badgeAt = (time, sessionId = "Subject08") => viewAt(sessions, time, { sessionId }).moment?.text ?? null;
  assert.deepEqual([0, 44.9, 45, 55, 59.9].map((t) => badgeAt(t)), [null, null, null, null, null]);
  assert.deepEqual([60, 74.9, 75, 120].map((t) => badgeAt(t)), [
    "Workload shift", "Workload shift", "Peak mental load", "Peak mental load",
  ]);
  for (const { start_s: time } of sessions.Subject05.events.windows) {
    assert.equal(badgeAt(time, "Subject05"), null);
  }
  assert.equal(badgeAt(50, "Subject01"), "Signal artifact · skipped");
  assert.equal(badgeAt(72, "Subject01"), "Peak mental load · low confidence");
  assert.equal(badgeAt(80, "Subject01"), "Signal artifact · skipped");
});
