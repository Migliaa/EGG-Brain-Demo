import { REGION_IDS, regionReading } from "./session.js";
import { capitalize, metricName, sigma } from "./words.js";

const METRICS = ["workload", "engagement"];
const COACH_ARTIFACT =
  "Signal unreadable here — it swung past the accepted limit during this 10-second window, so it is skipped.";
const RESEARCHER_ARTIFACT =
  "Artifact-flagged window excluded from scoring — regional Z-scores suppressed to avoid EOG/EMG noise.";
const COACH_QUIET = "Steady activity, close to this person’s normal resting state.";
const COACH_QUIET_UNEVEN =
  "Overall effort is close to this person’s normal resting state, although some areas differ from it.";
const COACH_BRIEF =
  "Brief fluctuation in this window, but it faded quickly and did not form a sustained shift.";
const COACH_BRIEF_UNCONFIRMED =
  "Brief fluctuation in this window; the neighbouring signal cannot confirm a sustained shift.";

const fact = (label, value) => ({ label, value });
const limit = (events) => events.detection.z_threshold.toFixed(1);

function runLength(windows, index, metric, threshold) {
  const side = Math.sign(windows[index][`${metric}_z`]);
  const crosses = (window) => {
    const z = window?.[`${metric}_z`] ?? null;
    return z !== null && Math.abs(z) >= threshold && Math.sign(z) === side;
  };
  let first = index;
  let last = index;
  while (crosses(windows[first - 1])) {
    first -= 1;
  }
  while (crosses(windows[last + 1])) {
    last += 1;
  }
  return last - first + 1;
}

function isPastThreshold(event, window, threshold) {
  const z = window[`${event.metric}_z`];
  return z !== null && Math.abs(z) >= threshold && Math.sign(z) === Math.sign(event.threshold_used);
}

function sustainedEvents(events, index) {
  const window = events.windows[index];
  return events.events.filter(
    (event) =>
      event.window_indices.includes(index) &&
      (event.type !== "state_transition" ||
        isPastThreshold(event, window, events.detection.z_threshold)),
  );
}

function ignoredCrossings(events, index, sustained) {
  const threshold = events.detection.z_threshold;
  return METRICS.filter((metric) => {
    const z = events.windows[index][`${metric}_z`];
    return z !== null && Math.abs(z) >= threshold && !sustained.some((e) => e.metric === metric);
  }).map((metric) => {
    const next = events.windows[index + 1]?.[`${metric}_z`] ?? null;
    const faded = next !== null && Math.abs(next) < threshold;
    return { metric, faded, length: runLength(events.windows, index, metric, threshold) };
  });
}

function coachSustained(sustained) {
  const lead = sustained.find((event) => event.type !== "state_transition") ?? sustained[0];
  const noun = lead.metric === "workload" ? metricName(lead.metric) : lead.metric;
  const [change, level] = lead.threshold_used > 0 ? ["rise", "elevated"] : ["drop", "low"];
  return `Sustained ${change} in ${noun} — activity stayed ${level} across consecutive windows, strongest in the ${lead.primary_region} area.`;
}

function coachCrossings(crossings) {
  const alone = crossings.filter((crossing) => crossing.length === 1);
  const sentences = crossings
    .filter((crossing) => crossing.length > 1)
    .map(
      ({ metric }) =>
        `${capitalize(metricName(metric))} stays outside the usual range for several windows, but this is not counted as a sustained shift.`,
    );
  if (alone.length > 0) {
    sentences.unshift(alone.every((c) => c.faded) ? COACH_BRIEF : COACH_BRIEF_UNCONFIRMED);
  }
  return sentences.join(" ");
}

function regionOutsideRest(session, index) {
  const threshold = session.events.detection.z_threshold;
  return REGION_IDS.some((region) => {
    const { z } = regionReading(session, index, region);
    return z !== null && Math.abs(z) >= threshold;
  });
}

const unscoredMetric = (window) => METRICS.find((metric) => window[`${metric}_z`] === null);
const otherMetric = (metric) => METRICS.find((candidate) => candidate !== metric);

function coachQuiet(session, index) {
  const uneven = regionOutsideRest(session, index);
  const missing = unscoredMetric(session.events.windows[index]);
  if (!missing) {
    return uneven ? COACH_QUIET_UNEVEN : COACH_QUIET;
  }
  const scored = capitalize(metricName(otherMetric(missing)));
  const areas = uneven ? ", although some areas differ from it" : "";
  return `${scored} is close to this person’s normal resting state${areas}; ${metricName(missing)} has no score in this window.`;
}

function coachText(session, index, sustained, crossings) {
  if (sustained.length > 0) {
    return coachSustained(sustained);
  }
  if (crossings.length > 0) {
    return coachCrossings(crossings);
  }
  return coachQuiet(session, index);
}

function eventValue(session, profile, event) {
  const refs = session.stories[profile].chapters.flatMap((chapter) => chapter.evidence_refs);
  const ref = refs.find((candidate) => candidate.event_id === event.event_id);
  const kind = event.type === "state_transition" ? "mean shift" : "peak";
  return `${event.event_id} ${kind} ${sigma(ref?.metric_value ?? event.peak_value)}`;
}

function researcherSustained(session, profile, sustained) {
  const { events } = session;
  const lead = sustained.find((event) => event.type !== "state_transition") ?? sustained[0];
  const windows = events.detection.min_consecutive_windows;
  const values = sustained.map((event) => eventValue(session, profile, event)).join(", ");
  return `Sustained ${lead.metric} shift (|Z| ≥ ${limit(events)} across ≥ ${windows} consecutive clean windows), peaking in the ${lead.primary_region} region (${values}).`;
}

function researcherCrossings(events, crossings, named) {
  const windows = events.detection.min_consecutive_windows;
  const sentences = crossings
    .filter((crossing) => crossing.length > 1)
    .map(
      ({ metric, length }) =>
        `${capitalize(metric)} beyond threshold for ${length} windows; the detection rule defines no such event.`,
    );
  const alone = crossings.filter((crossing) => crossing.length === 1);
  if (alone.length > 0) {
    const sentence = `Isolated threshold crossing — did not persist across ${windows} consecutive clean windows.`;
    const names = alone.map((crossing) => capitalize(crossing.metric)).join(" and ");
    sentences.unshift(named ? `${names}: ${sentence.toLowerCase()}` : sentence);
  }
  return sentences;
}

function researcherQuiet(session, index) {
  const { events } = session;
  const threshold = events.detection.z_threshold;
  const outside = Object.values(events.windows[index].regions)
    .flatMap((scores) => Object.values(scores))
    .some((z) => z !== null && Math.abs(z) >= threshold);
  const missing = unscoredMetric(events.windows[index]);
  if (missing) {
    const scored = `${capitalize(otherMetric(missing))} within normal resting range (|Z| < ${limit(events)})`;
    const regions = outside ? " Some regional band scores exceed it." : "";
    return `${scored}; ${missing} has no score.${regions}`;
  }
  return outside
    ? `Workload and engagement within normal resting range (|Z| < ${limit(events)}); some regional band scores exceed it.`
    : `Within normal resting range — no region exceeds the |Z| ≥ ${limit(events)} threshold.`;
}

function researcherText(session, profile, index, sustained, crossings) {
  const lead = sustained.length > 0 ? [researcherSustained(session, profile, sustained)] : [];
  const rest = researcherCrossings(session.events, crossings, sustained.length > 0);
  return [...lead, ...rest].join(" ") || researcherQuiet(session, index);
}

function researcherFacts(events, index, text) {
  const window = events.windows[index];
  const threshold = text.includes("|Z|") ? [] : [fact("Threshold", `|Z| ≥ ${limit(events)}`)];
  return [
    fact("Workload", sigma(window.workload_z)),
    fact("Engagement", sigma(window.engagement_z)),
    ...threshold,
  ];
}

function artifactSignal(session, profile, index) {
  if (profile === "coach") {
    return { kind: "artifact", text: COACH_ARTIFACT, facts: [] };
  }
  const channels = session.metrics.windows[index].artifact_channels.join(", ");
  const amplitude = `${session.metrics.processing.artifact_threshold_uv} µV peak-to-peak`;
  return {
    kind: "artifact",
    text: RESEARCHER_ARTIFACT,
    facts: [fact("Channels over the limit", channels), fact("Limit", amplitude)],
  };
}

export function observableSignal(session, profile, index) {
  const { events } = session;
  const window = events.windows[index];
  if (window.artifact_flag) {
    return artifactSignal(session, profile, index);
  }
  if (window.workload_z === null && window.engagement_z === null) {
    const text = "This window has no score: the rest baseline cannot support one.";
    return { kind: "unscored", text, facts: [] };
  }
  const sustained = sustainedEvents(events, index);
  const crossings = ignoredCrossings(events, index, sustained);
  if (profile === "coach") {
    return { kind: "clean", text: coachText(session, index, sustained, crossings), facts: [] };
  }
  const text = researcherText(session, profile, index, sustained, crossings);
  return { kind: "clean", text, facts: researcherFacts(events, index, text) };
}
