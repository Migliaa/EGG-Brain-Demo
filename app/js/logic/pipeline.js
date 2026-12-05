import { eventViews } from "./inspector.js";
import { activeWindowIndex } from "./session.js";
import { DURATION_S } from "./state.js";
import { fullRange, withLanes } from "./trace.js";
import { capitalize, interval, sigma } from "./words.js";

const VOLTAGE_STEP_UV = 10;
const Z_FLOOR = 3;
const BASELINE_BAND = [-1, 1];
const RAW_TITLE = "Released signal (already cleaned by the authors)";
const METRIC_SOURCES = {
  workload: "frontal theta / parietal alpha",
  engagement: "regional beta / (alpha + theta)",
};
const UNSCORABLE = {
  insufficient: "there are too few clean rest windows for a baseline",
  degenerate: "the rest baseline does not vary",
};
const EVENT_KINDS = {
  state_transition: "transition",
  workload_peak: "peak",
  engagement_drop: "drop",
};

function voltageLimit(traces) {
  const largest = [...traces.raw, ...traces.filtered].reduce(
    (held, value) => Math.max(held, Math.abs(value)),
    0,
  );
  return Math.max(Math.ceil(largest / VOLTAGE_STEP_UV), 1) * VOLTAGE_STEP_UV;
}

function filterNote(metrics, preview) {
  const { filter_design: design, bandpass_hz: band, notch_hz: notch } = metrics.processing;
  const computed = metrics.session.sampling_rate_hz;
  return `${capitalize(design)} · band-pass ${band[0]}–${band[1]} Hz · notch ${notch} Hz · computed at ${computed} Hz, shown at ${preview.sampling_rate_hz} Hz`;
}

function windowSteps(events) {
  return events.windows.map((window, index) => ({
    index,
    startS: window.start_s,
    endS: events.windows[index + 1]?.start_s ?? DURATION_S,
  }));
}

function flaggedSteps(session) {
  return windowSteps(session.events).flatMap((step) => {
    const window = session.metrics.windows[step.index];
    return window.artifact_flag ? [{ ...step, channels: window.artifact_channels }] : [];
  });
}

function scoredRuns(session, metric) {
  const runs = [[]];
  for (const step of windowSteps(session.events)) {
    const z = session.events.windows[step.index][`${metric}_z`];
    if (session.metrics.windows[step.index].artifact_flag || z === null) {
      runs.push([]);
    } else {
      runs.at(-1).push({ ...step, z });
    }
  }
  return runs.filter((run) => run.length > 0);
}

function zDomain(events) {
  const scores = events.windows
    .flatMap((window) => [window.workload_z, window.engagement_z])
    .filter((z) => z !== null);
  const low = scores.reduce((held, z) => Math.min(held, Math.floor(z)), -Z_FLOOR);
  const high = scores.reduce((held, z) => Math.max(held, Math.ceil(z)), Z_FLOOR);
  return [low, high];
}

function thresholds(events, metric) {
  const limit = events.detection.z_threshold;
  return [
    { value: limit, label: metric === "workload" ? "peak" : "" },
    { value: -limit, label: metric === "engagement" ? "drop" : "" },
  ];
}

function eventLabel(event) {
  const name = `${capitalize(event.metric)} ${EVENT_KINDS[event.type]}`;
  const shift = event.type === "state_transition" ? ` · mean shift ${sigma(event.peak_value)}` : "";
  return `${name}${shift} · ${event.confidence} confidence`;
}

function zEvents(session, state) {
  const steps = windowSteps(session.events);
  const views = new Map(eventViews(session, state).map((view) => [view.eventId, view]));
  const shown = session.events.events
    .filter((event) => event.metric === state.metric)
    .map((event) => {
      const { startS, endS, selected, select } = views.get(event.event_id);
      const label = eventLabel(event);
      return {
        eventId: event.event_id,
        startS,
        endS,
        selected,
        select,
        label,
        tooltip: `${event.event_id}: ${label}, ${interval(startS, endS)}.`,
        dots: event.window_indices.map((index) => ({
          timeS: (steps[index].startS + steps[index].endS) / 2,
          z: session.events.windows[index][`${event.metric}_z`],
        })),
      };
    });
  return withLanes(shown);
}

function unscorableReason(events, metric) {
  return UNSCORABLE[events.baseline_stats[metric].status] ?? null;
}

function zChart(session, state) {
  const { events } = session;
  const reason = unscorableReason(events, state.metric);
  const lanes = zEvents(session, state);
  return {
    title: `${capitalize(state.metric)} Z-score`,
    note: `Session score from ${METRIC_SOURCES[state.metric]}, not from ${state.channel} alone`,
    domain: zDomain(events),
    band: BASELINE_BAND,
    thresholds: thresholds(events, state.metric),
    runs: scoredRuns(session, state.metric),
    empty: reason && `No ${state.metric} score: ${reason}.`,
    ...lanes,
    noEvents: lanes.events.length === 0 ? `No ${state.metric} event in this session.` : null,
  };
}

function artifactWords(session, index, channel) {
  const window = session.metrics.windows[index];
  if (!window.artifact_flag) {
    return null;
  }
  const limit = session.metrics.processing.artifact_threshold_uv;
  const shown = window.artifact_channels.includes(channel)
    ? `includes ${channel}`
    : `${channel} is not one of them`;
  return `Over ${limit} µV: ${window.artifact_channels.join(", ")} · ${shown}`;
}

function scoreWords(session, index, metric) {
  if (session.metrics.windows[index].artifact_flag) {
    return "no score: artifact window";
  }
  const z = session.events.windows[index][`${metric}_z`];
  return z === null ? `no score: ${unscorableReason(session.events, metric)}` : sigma(z);
}

function readout(session, state, timeS) {
  const { sampling_rate_hz: rate, channels } = session.preview;
  const traces = channels[state.channel];
  const sample = Math.min(Math.round(timeS * rate), traces.raw.length - 1);
  const index = activeWindowIndex(session.events.windows, timeS);
  const window = session.events.windows[index];
  return {
    time: `${timeS.toFixed(2)} s`,
    raw: `${traces.raw[sample].toFixed(1)} µV`,
    filtered: `${traces.filtered[sample].toFixed(1)} µV`,
    window: interval(window.start_s, window.end_s),
    metric: capitalize(state.metric),
    score: scoreWords(session, index, state.metric),
    artifact: artifactWords(session, index, state.channel),
  };
}

function hovered(events, timeS) {
  if (timeS === null) {
    return null;
  }
  const window = events.windows[activeWindowIndex(events.windows, timeS)];
  return { timeS, startS: window.start_s, endS: window.end_s };
}

function failureOf(session) {
  const broken = session.ok ? session.preview : session;
  return broken.ok ? null : { file: broken.file, message: broken.message };
}

export function pipelineView(session, state) {
  const failure = failureOf(session);
  if (failure) {
    return { failure };
  }
  const { events, metrics, preview } = session;
  const traces = preview.channels[state.channel];
  return {
    failure: null,
    key: `${state.sessionId}/${state.channel}/${state.metric}`,
    range: state.range,
    overview: { range: fullRange(DURATION_S), visible: state.range },
    rateHz: preview.sampling_rate_hz,
    voltageLimit: voltageLimit(traces),
    raw: { title: RAW_TITLE, note: state.channel, samples: traces.raw },
    filtered: {
      title: `Filtered ${state.channel}`,
      note: filterNote(metrics, preview),
      samples: traces.filtered,
      behind: traces.raw,
    },
    z: zChart(session, state),
    flags: flaggedSteps(session),
    boundary: { timeS: events.session.boundary_s, label: "recordings joined" },
    playheadS: state.timeS,
    hover: hovered(events, state.hoverS),
    readout: readout(session, state, state.hoverS ?? state.timeS),
  };
}
