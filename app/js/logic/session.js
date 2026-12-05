export const SESSION_IDS = ["Subject08", "Subject05", "Subject01"];
export const PROFILES = ["coach", "researcher"];
export const REGION_IDS = ["frontal", "parietal", "temporal", "occipital"];
export const BANDS = ["theta", "alpha", "beta"];
export const CHANNELS = ["Fz", "Pz"];
export const REGION_CHANNELS = {
  frontal: ["Fp1", "Fp2", "F3", "F4", "F7", "F8", "Fz"],
  parietal: ["P3", "P4", "Pz"],
  temporal: ["T3", "T4", "T5", "T6"],
  occipital: ["O1", "O2"],
};
export const DATA_ROOT = "../data/samples/";
const PREVIEW_RATE_HZ = 50;

const OPACITY_FLOOR = 0.25;
const SATURATION_Z = 4;
const COUNT_LABELS = {
  timestamps: "Timestamps",
  evidence_refs: "Event links",
  values: "Numeric values",
  event_ids: "Event IDs",
};
const CHECK_SUBTITLE =
  "Every number, timestamp, and event in the AI summary is checked against the EEG data to prevent hallucinations.";
const CHECK_LIMIT = "Checks numbers, times and event links; not meaning or direction.";

class SessionFileError extends Error {
  constructor(file, cause) {
    super(cause.message);
    this.file = file;
  }
}

function requireThat(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

function checkPreview(preview, id, durationS) {
  requireThat(preview.subject_id === id, "the file names another subject");
  requireThat(
    preview.sampling_rate_hz === PREVIEW_RATE_HZ &&
      preview.duration_s === durationS &&
      preview.unit === "uV",
    "the file is not a 50 Hz preview of this session in µV",
  );
  const length = durationS * PREVIEW_RATE_HZ;
  const isTrace = (trace) =>
    Array.isArray(trace) && trace.length === length && trace.every(Number.isFinite);
  requireThat(
    CHANNELS.every((channel) =>
      [preview.channels?.[channel]?.raw, preview.channels?.[channel]?.filtered].every(isTrace),
    ),
    `the file does not hold ${length} numbers for each trace of ${CHANNELS.join(" and ")}`,
  );
}

export async function loadSession(id, readJson) {
  async function read(name, check) {
    const file = `${id}/${name}`;
    try {
      const document = await readJson(DATA_ROOT + file);
      check(document);
      return document;
    } catch (error) {
      throw new SessionFileError(`data/samples/${file}`, error);
    }
  }
  const ofThisSubject = (document) =>
    requireThat(document.session.subject_id === id, "the file names another subject");
  const ofThisStory = (profile, events) => (story) => {
    requireThat(
      story.session_id === id && story.profile === profile,
      "the file names another session or profile",
    );
    const known = new Set(events.events.map((event) => event.event_id));
    const refs = story.chapters.flatMap((chapter) => chapter.evidence_refs);
    requireThat(
      refs.every((ref) => known.has(ref.event_id)),
      "the story cites an event that events.json does not hold",
    );
  };
  const report = (profile) =>
    readJson(`${DATA_ROOT}${id}/eval_report.${profile}.json`).catch(() => null);

  async function readPreview(durationS) {
    try {
      const check = (document) => checkPreview(document, id, durationS);
      return { ok: true, ...(await read("signal_preview.json", check)) };
    } catch (error) {
      if (!(error instanceof SessionFileError)) {
        throw error;
      }
      return { ok: false, file: error.file, message: error.message };
    }
  }

  try {
    const events = await read("events.json", ofThisSubject);
    const metrics = await read("metrics.json", (document) => {
      ofThisSubject(document);
      requireThat(
        document.windows.length === events.windows.length,
        "the file does not hold the windows of events.json",
      );
    });
    const stories = await Promise.all(
      PROFILES.map((profile) => read(`story.${profile}.json`, ofThisStory(profile, events))),
    );
    const reports = await Promise.all(PROFILES.map(report));
    const byProfile = (documents) =>
      Object.fromEntries(PROFILES.map((profile, index) => [profile, documents[index]]));
    return {
      ok: true,
      id,
      metrics,
      events,
      preview: await readPreview(events.session.duration_s),
      stories: byProfile(stories),
      reports: byProfile(reports),
    };
  } catch (error) {
    if (!(error instanceof SessionFileError)) {
      throw error;
    }
    return { ok: false, id, file: error.file, message: error.message };
  }
}

export function activeWindowIndex(windows, timeS) {
  return windows.findLastIndex((window) => window.start_s <= timeS);
}

export function isWithin(timeS, startS, endS, sessionEndS) {
  return timeS >= startS && (timeS < endS || (timeS === sessionEndS && endS === sessionEndS));
}

function unscoredReason(session, window, region, band) {
  if (window.artifact_flag) {
    return "artifact";
  }
  const status = session.events.baseline_stats.regions[region][band].status;
  return status === "degenerate" ? "flat_baseline" : "short_baseline";
}

export function regionReading(session, index, region) {
  const powers = session.metrics.windows[index].regions[region];
  const window = session.events.windows[index];
  const strongest = BANDS.reduce((best, next) => (powers[next] > powers[best] ? next : best));
  const z = window.regions[region][`${strongest}_z`];
  const reading = { id: region, name: `${region[0].toUpperCase()}${region.slice(1)}` };
  if (window.artifact_flag || z === null) {
    return {
      ...reading,
      usable: false,
      band: null,
      z: null,
      opacity: null,
      glow: null,
      sign: "",
      reason: unscoredReason(session, window, region, strongest),
      measured: strongest,
    };
  }
  const strength = Math.min(Math.abs(z), SATURATION_Z) / SATURATION_Z;
  return {
    ...reading,
    usable: true,
    band: strongest,
    z,
    opacity: OPACITY_FLOOR + (1 - OPACITY_FLOOR) * strength,
    glow: strength,
    sign: z > 0 ? "▲" : z < 0 ? "▼" : "",
    reason: null,
    measured: strongest,
  };
}

export function artifactSteps(events) {
  const { windows, session } = events;
  return windows.flatMap((window, index) => {
    if (!window.artifact_flag) {
      return [];
    }
    const endS = windows[index + 1]?.start_s ?? session.duration_s;
    return [{ startS: window.start_s, endS }];
  });
}

function plural(count, noun, many = `${noun}s`) {
  return `${count} ${count === 1 ? noun : many}`;
}

function isReadableReport(report, sessionId, profile) {
  return (
    report?.session_id === sessionId &&
    report.profile === profile &&
    Array.isArray(report.violations) &&
    report.violations.every((violation) => typeof violation === "object" && violation !== null) &&
    Object.keys(COUNT_LABELS).every((key) => Number.isInteger(report.checked?.[key])) &&
    ((report.verdict === "pass" && report.violations.length === 0) ||
      (report.verdict === "fail" && report.violations.length > 0))
  );
}

function describeViolation({ kind, chapter_id: chapter, field, detail }) {
  const place = chapter ? `, ${chapter} ${field}` : "";
  return `${kind}${place}: ${detail}`;
}

function checkSummary(passed, total, mismatches) {
  if (!passed) {
    return `${plural(total, "reference")} checked · ${plural(mismatches, "mismatch", "mismatches")}`;
  }
  return total === 0 ? "No numeric claims to verify" : `${plural(total, "reference")} verified · 0 mismatches`;
}

export function groundingBadge(report, sessionId, profile) {
  if (!isReadableReport(report, sessionId, profile)) {
    return {
      status: "unverified",
      label: "Not verified",
      subtitle: null,
      summary: null,
      counts: [],
      violations: [],
      note: "No fact-check report could be read for this session and profile.",
    };
  }
  const counts = Object.entries(COUNT_LABELS).map(([key, label]) => ({
    label,
    value: report.checked[key],
  }));
  const total = counts.reduce((sum, count) => sum + count.value, 0);
  const passed = report.verdict === "pass";
  const mismatches = report.violations.length;
  return {
    status: report.verdict,
    label: passed ? "✓ Verified against data" : `✕ Failed · ${plural(mismatches, "violation")}`,
    subtitle: CHECK_SUBTITLE,
    summary: checkSummary(passed, total, mismatches),
    counts: counts.filter((count) => count.value > 0),
    violations: report.violations.map(describeViolation),
    note: CHECK_LIMIT,
  };
}
