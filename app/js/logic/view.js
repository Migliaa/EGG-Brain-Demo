import { emptyMessage, eventViews, inspectorView } from "./inspector.js";
import {
  PROFILES,
  REGION_IDS,
  SESSION_IDS,
  activeWindowIndex,
  artifactSteps,
  groundingBadge,
  regionReading,
} from "./session.js";
import { DURATION_S, SPEEDS } from "./state.js";
import { clock, mapNote, momentWords, regionWords } from "./words.js";

const SESSION_PILLS = {
  Subject08: {
    label: "Subject 08 · Clear Spike",
    tooltip:
      "Default session: a clear workload rise and no flagged window. It was selected on this result, so it says nothing about the typical response.",
  },
  Subject05: {
    label: "Subject 05 · Steady",
    tooltip:
      "Low variation: a modest workload rise that forms no sustained event, and flat engagement. Shown so that the default is not read as typical.",
  },
  Subject01: {
    label: "Subject 01 · Noisy",
    tooltip:
      "Many artifacts: its workload and engagement come mostly from flagged windows, which shows how signal quality is handled.",
  },
};
const PROFILE_LABELS = { coach: "Coach", researcher: "Researcher" };

function mapView(session, state, index) {
  const window = session.events.windows[index];
  const selected = session.events.events.find((event) => event.event_id === state.selectedEventId);
  return {
    windowStartS: window.start_s,
    artifact: window.artifact_flag,
    note: mapNote(state.profile),
    regions: REGION_IDS.map((region) => {
      const reading = regionReading(session, index, region);
      const { z_threshold: threshold } = session.events.detection;
      return {
        ...reading,
        ...regionWords(reading, state.profile, threshold, session.metrics.processing.bands_hz),
        outlined: region === selected?.primary_region,
      };
    }),
  };
}

function momentView(session, index, events) {
  if (session.events.windows[index].artifact_flag) {
    return { tone: "artifact", text: "Signal artifact · skipped" };
  }
  const notable = events
    .filter((view) => view.active)
    .map((view) => ({
      view,
      event: session.events.events.find((event) => event.event_id === view.eventId),
    }))
    .filter(({ view, event }) => event.type !== "state_transition" || view.reached);
  const shift = notable.find(({ event }) => event.type === "state_transition");
  const shown = shift ?? notable[0];
  return shown ? { tone: "event", text: momentWords(shown.event) } : null;
}

function withLanes(events) {
  const laneEnds = [];
  const placed = [...events]
    .sort((first, second) => first.startS - second.startS)
    .map((event) => {
      const free = laneEnds.findIndex((end) => end <= event.startS);
      const lane = free === -1 ? laneEnds.length : free;
      laneEnds[lane] = event.endS;
      return { ...event, lane };
    });
  return { events: placed, laneCount: laneEnds.length };
}

function contentView(session, state) {
  if (!session.ok) {
    return {
      failure: { file: session.file, message: session.message },
      badge: groundingBadge(null, state.sessionId, state.profile),
      map: null,
      moment: null,
      timeline: null,
      inspector: null,
    };
  }
  const index = activeWindowIndex(session.events.windows, state.timeS);
  const events = eventViews(session, state).map((view) => ({
    ...view,
    reached: state.timeS >= view.select.timeS,
  }));
  return {
    failure: null,
    badge: groundingBadge(session.reports[state.profile], state.sessionId, state.profile),
    map: mapView(session, state, index),
    moment: momentView(session, index, events),
    timeline: {
      key: `${state.sessionId}/${state.profile}`,
      boundaryS: session.events.session.boundary_s,
      hatches: artifactSteps(session.events),
      empty: emptyMessage(session.events),
      ...withLanes(events),
    },
    inspector: inspectorView(session, state, index),
  };
}

export function viewModel(sessions, state) {
  return {
    timeS: state.timeS,
    durationS: DURATION_S,
    clock: clock(state.timeS),
    durationClock: clock(DURATION_S),
    playing: state.playing,
    speed: state.speed,
    speeds: SPEEDS,
    sessions: SESSION_IDS.map((id) => ({
      id,
      ...SESSION_PILLS[id],
      selected: id === state.sessionId,
      failed: sessions[id]?.ok === false,
    })),
    profiles: PROFILES.map((id) => ({
      id,
      label: PROFILE_LABELS[id],
      selected: id === state.profile,
    })),
    ...contentView(sessions[state.sessionId], state),
  };
}
