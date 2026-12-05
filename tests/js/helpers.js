import { readFile } from "node:fs/promises";

import { PROFILES, REGION_IDS, SESSION_IDS, loadSession } from "../../app/js/logic/session.js";
import { initialState, reduce } from "../../app/js/logic/state.js";
import { viewModel } from "../../app/js/logic/view.js";

export const APP_URL = new URL("../../app/", import.meta.url);

export async function readJsonFromDisk(path) {
  return JSON.parse(await readFile(new URL(path, APP_URL), "utf8"));
}

export async function committedSessions(readJson = readJsonFromDisk) {
  const loaded = await Promise.all(SESSION_IDS.map((id) => loadSession(id, readJson)));
  return Object.fromEntries(loaded.map((session) => [session.id, session]));
}

export function syntheticSession() {
  const starts = Array.from({ length: 23 }, (_, index) => index * 5);
  const perRegion = (make) => Object.fromEntries(REGION_IDS.map((region) => [region, make()]));
  const story = (profile) => ({
    session_id: "Subject08",
    profile,
    notices: [
      { kind: "spliced_session", text: "Two recordings are joined." },
      { kind: "non_clinical", text: "Not a medical assessment." },
    ],
    chapters: [
      { chapter_id: "ch-01", title: "Rest", narrative: "Quiet.", start_s: 0, end_s: 120, evidence_refs: [] },
    ],
  });
  return {
    ok: true,
    id: "Subject08",
    preview: {
      ok: true,
      sampling_rate_hz: 50,
      channels: Object.fromEntries(
        ["Fz", "Pz"].map((channel) => [
          channel,
          { raw: Array(6000).fill(0), filtered: Array(6000).fill(0) },
        ]),
      ),
    },
    metrics: {
      session: { sampling_rate_hz: 500 },
      processing: {
        filter_design: "zero-phase FIR",
        bandpass_hz: [1, 40],
        notch_hz: 50,
        bands_hz: { theta: [4, 8], alpha: [8, 13], beta: [13, 30] },
        artifact_threshold_uv: 150,
      },
      windows: starts.map((start) => ({
        start_s: start,
        end_s: start + 10,
        artifact_flag: false,
        artifact_channels: [],
        regions: perRegion(() => ({ theta: 3, alpha: 2, beta: 1 })),
      })),
    },
    events: {
      session: { duration_s: 120, boundary_s: 60 },
      detection: { z_threshold: 2, min_consecutive_windows: 2 },
      quality: { status: "ok", clean_rest_windows: 11, rest_windows: 11, clean_task_windows: 11, task_windows: 11 },
      baseline_stats: {
        workload: { status: "ok" },
        engagement: { status: "ok" },
        regions: perRegion(() => ({ theta: { status: "ok" }, alpha: { status: "ok" }, beta: { status: "ok" } })),
      },
      windows: starts.map((start) => ({
        start_s: start,
        end_s: start + 10,
        artifact_flag: false,
        workload_z: 0,
        engagement_z: 0,
        regions: perRegion(() => ({ theta_z: 1, alpha_z: 1, beta_z: 1 })),
      })),
      events: [],
    },
    stories: Object.fromEntries(PROFILES.map((profile) => [profile, story(profile)])),
    reports: Object.fromEntries(PROFILES.map((profile) => [profile, null])),
  };
}

export function flagWindow(session, index) {
  session.metrics.windows[index].artifact_flag = true;
  session.metrics.windows[index].artifact_channels = ["Fp1"];
  Object.assign(session.events.windows[index], {
    artifact_flag: true,
    workload_z: null,
    engagement_z: null,
  });
  for (const scores of Object.values(session.events.windows[index].regions)) {
    Object.assign(scores, { theta_z: null, alpha_z: null, beta_z: null });
  }
}

export function stateAt(timeS, changes = {}) {
  return { ...initialState(false), timeS, playing: false, ...changes };
}

export function viewAt(sessions, timeS, changes = {}) {
  return viewModel(sessions, stateAt(timeS, changes));
}

export function play(state, ...actions) {
  return actions.reduce(reduce, state);
}

export function regionOf(view, id) {
  return view.map.regions.find((region) => region.id === id);
}
