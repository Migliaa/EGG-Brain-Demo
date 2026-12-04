import { REGION_CHANNELS } from "./session.js";

const COACH_READINGS = {
  "theta▲": "High effort",
  "theta▼": "Quieter than rest",
  "alpha▲": "Calm",
  "alpha▼": "Active focus",
  "beta▲": "Active focus",
  "beta▼": "Quieter than rest",
};
const METRIC_NAMES = { workload: "mental effort", engagement: "engagement" };
const COACH_SHIFTS = {
  workload: { up: "Shift to focus", down: "Workload easing" },
  engagement: { up: "Attention rising", down: "Attention easing" },
};
const COACH_EVENTS = { workload_peak: "Peak mental load", engagement_drop: "Attention drop" };
const MAP_NOTES = {
  coach: "Color shows the dominant brainwave; stronger shading means a larger shift from rest.",
  researcher:
    "Dominant frequency band per cortical region; shading intensity reflects |Z| from rest baseline.",
};
const WHY_UNSCORED = {
  artifact: () => "this window is flagged for artifacts, so it has no score.",
  flat_baseline: (band) => `the rest baseline of ${band} does not vary, so it has no score.`,
  short_baseline: (band) => `there are too few clean rest windows to score ${band}.`,
};

export const capitalize = (text) => `${text[0].toUpperCase()}${text.slice(1)}`;
export const mapNote = (profile) => MAP_NOTES[profile];

export function clock(timeS) {
  const seconds = Math.floor(timeS);
  const pad = (number) => String(number).padStart(2, "0");
  return `${pad(Math.floor(seconds / 60))}:${pad(seconds % 60)}`;
}

export function interval(startS, endS) {
  return `${clock(startS)}–${clock(endS)}`;
}

const twoDecimals = new Intl.NumberFormat("en-US", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
  signDisplay: "exceptZero",
});

const minus = (text) => text.replace("-", "−");

export function sigma(z) {
  return z === null ? "no score" : `${minus(twoDecimals.format(z))}σ`;
}

function coachRegionLabel(reading, threshold) {
  if (!reading.usable) {
    return "Unreadable";
  }
  return Math.abs(reading.z) < threshold ? "Near rest" : COACH_READINGS[reading.band + reading.sign];
}

function researcherRegionLabel(reading) {
  if (!reading.usable) {
    return "no score";
  }
  return [reading.band, reading.sign, Math.abs(reading.z).toFixed(2)].filter(Boolean).join(" ");
}

function coachDistance(z, threshold) {
  if (Math.abs(z) < threshold) {
    return "close to this person’s rest level";
  }
  return `well ${z > 0 ? "above" : "below"} this person’s rest level`;
}

function researcherDistance(z) {
  if (z === 0) {
    return "Its power is at this subject’s rest level.";
  }
  const side = z > 0 ? "above" : "below";
  return `Its power is ${Math.abs(z).toFixed(2)} standard deviations ${side} this subject’s rest level.`;
}

export function regionWords(reading, profile, threshold, bandsHz) {
  const coach = profile === "coach";
  const label = coach ? coachRegionLabel(reading, threshold) : researcherRegionLabel(reading);
  const place = `${reading.name} region (${REGION_CHANNELS[reading.id].join(", ")}).`;
  if (!reading.usable) {
    const why = WHY_UNSCORED[reading.reason](reading.measured);
    return { label, tooltip: `${place} Unreadable: ${why}` };
  }
  const [low, high] = bandsHz[reading.band];
  const detail = coach
    ? `Strongest rhythm: ${reading.band}, ${coachDistance(reading.z, threshold)}.`
    : `Strongest rhythm: ${reading.band}, ${low}–${high} Hz. ${researcherDistance(reading.z)}`;
  return { label, tooltip: `${place} ${detail}` };
}

function coachEventName(event, value) {
  if (event.type !== "state_transition") {
    return COACH_EVENTS[event.type];
  }
  return COACH_SHIFTS[event.metric][value > 0 ? "up" : "down"];
}

function researcherEventName(event) {
  const kind = { state_transition: "transition", workload_peak: "peak", engagement_drop: "drop" };
  return `${capitalize(event.metric)} ${kind[event.type]}`;
}

export function eventWords(event, ref, profile) {
  const value = ref?.metric_value ?? event.peak_value;
  const span = interval(event.start_s, event.end_s);
  const caution = event.confidence === "low" ? " · low confidence" : "";
  const region = capitalize(event.primary_region);
  if (profile === "coach") {
    const title = coachEventName(event, value);
    return {
      title,
      text: `${title} · ${span}${caution}`,
      tooltip: `${event.event_id}, ${span}, ${event.primary_region} region, ${event.confidence} confidence.`,
    };
  }
  const title = researcherEventName(event);
  const kind = event.type === "state_transition" ? "mean Z shift" : "peak Z";
  return {
    title,
    text: `${title} · ${region} (${sigma(value)})${caution}`,
    tooltip: `${event.event_id}: ${kind} ${minus(String(value))}, ${span}, ${event.confidence} confidence.`,
  };
}

export function momentWords(event) {
  const names = {
    state_transition: `${capitalize(event.metric)} shift`,
    workload_peak: "Peak mental load",
    engagement_drop: "Engagement drop",
  };
  return `${names[event.type]}${event.confidence === "low" ? " · low confidence" : ""}`;
}

export const metricName = (metric) => METRIC_NAMES[metric];
