import { isWithin } from "./session.js";
import { observableSignal } from "./signal.js";
import { DURATION_S } from "./state.js";
import { clock, eventWords, interval } from "./words.js";

const SPLICE_NOTE =
  "Two separate 1-minute recordings of the same person (rest, then mental math), placed back-to-back at 01:00.";
const DISCLAIMER = "Demo on public PhysioNet EEG data · Not a medical tool.";
const SIGMA_NOTE =
  "σ: standard deviations from this subject’s rest baseline. A transition quotes the mean shift across its boundary, a peak or drop its most extreme window; the two are not comparable.";

export function emptyMessage(events) {
  if (events.events.length > 0) {
    return null;
  }
  return events.quality.status === "insufficient_baseline"
    ? "No events could be assessed: the rest baseline is insufficient."
    : "No sustained change met the detection rule in this session.";
}

export function evidenceRefs(story) {
  return new Map(
    story.chapters.flatMap((chapter) => chapter.evidence_refs).map((ref) => [ref.event_id, ref]),
  );
}

export function eventViews(session, state) {
  const refs = evidenceRefs(session.stories[state.profile]);
  return session.events.events.map((event) => {
    const ref = refs.get(event.event_id);
    return {
      eventId: event.event_id,
      tag: event.event_id,
      startS: event.start_s,
      endS: event.end_s,
      region: event.primary_region,
      ...eventWords(event, ref, state.profile),
      active: isWithin(state.timeS, event.start_s, event.end_s, DURATION_S),
      selected: event.event_id === state.selectedEventId,
      select: { type: "select", eventId: event.event_id, timeS: ref?.timestamp_s ?? event.start_s },
    };
  });
}

function noticeText(story, kind) {
  return story.notices.find((notice) => notice.kind === kind)?.text ?? null;
}

function cleanDetail(quality, profile) {
  const { clean_rest_windows: rest, rest_windows: allRest } = quality;
  const { clean_task_windows: task, task_windows: allTask } = quality;
  if (profile === "researcher") {
    return `Clean signal (${rest}/${allRest} rest, ${task}/${allTask} task windows usable).`;
  }
  const baseline = rest === allRest ? "full rest baseline" : "rest baseline";
  return `Clean recording — ${baseline} available.`;
}

function noisyDetail(quality, profile) {
  const { clean_rest_windows: rest, rest_windows: allRest } = quality;
  const { clean_task_windows: task, task_windows: allTask } = quality;
  if (profile === "researcher") {
    return `Low-quality signal (${rest}/${allRest} clean rest, ${task}/${allTask} clean task windows) — low confidence.`;
  }
  const [usable, total, kind] =
    rest / allRest <= task / allTask ? [rest, allRest, "rest"] : [task, allTask, "task"];
  return `Noisy recording — only ${usable} of ${total} ${kind} windows are usable, so findings have low confidence.`;
}

function qualityDetail(quality, story, profile) {
  if (quality.status === "ok") {
    return cleanDetail(quality, profile);
  }
  if (quality.status === "low_quality") {
    return noisyDetail(quality, profile);
  }
  return noticeText(story, "data_quality");
}

const standing = (story, kind, text) => (noticeText(story, kind) === null ? null : text);

function context(session, state, story) {
  const { events } = session;
  return {
    phase: state.timeS < events.session.boundary_s ? "Rest baseline" : "Mental arithmetic",
    quality: events.quality.status,
    detail: qualityDetail(events.quality, story, state.profile),
    splice: standing(story, "spliced_session", SPLICE_NOTE),
  };
}

function chapterViews(story, timeS) {
  return story.chapters.map((chapter, position) => ({
    id: chapter.chapter_id,
    number: position + 1,
    title: chapter.title,
    narrative: chapter.narrative,
    range: interval(chapter.start_s, chapter.end_s),
    label: `AI summary · ${interval(chapter.start_s, chapter.end_s)}`,
    startS: chapter.start_s,
    active: isWithin(timeS, chapter.start_s, chapter.end_s, DURATION_S),
    select: { type: "seek", timeS: chapter.start_s },
  }));
}

function gapMessage(chapters, timeS) {
  const next = chapters.find((chapter) => chapter.startS > timeS);
  const resumes = next ? ` The next one starts at ${clock(next.startS)}.` : "";
  return `The story has no chapter for this moment.${resumes}`;
}

export function inspectorView(session, state, index) {
  const story = session.stories[state.profile];
  const window = session.events.windows[index];
  const chapters = chapterViews(story, state.timeS);
  const active = chapters.find((chapter) => chapter.active) ?? null;
  return {
    key: `${state.sessionId}/${state.profile}`,
    windowLabel: interval(window.start_s, window.end_s),
    chapters,
    context: context(session, state, story),
    signal: observableSignal(session, state.profile, index),
    interpretation: active,
    gap: active ? null : gapMessage(chapters, state.timeS),
    evidence: {
      pills: eventViews(session, state),
      empty: emptyMessage(session.events),
      footnote: state.profile === "researcher" ? SIGMA_NOTE : null,
      disclaimer: standing(story, "non_clinical", DISCLAIMER),
    },
  };
}
