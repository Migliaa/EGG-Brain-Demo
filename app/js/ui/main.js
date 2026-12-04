import { SESSION_IDS, loadSession } from "../logic/session.js";
import { initialState, reduce } from "../logic/state.js";
import { viewModel } from "../logic/view.js";
import { brain } from "./brain.js";
import { byId, installTooltips, setText, toggleGroup } from "./dom.js";
import { inspector } from "./inspector.js";
import { timeline } from "./timeline.js";
import { topbar } from "./topbar.js";

const LONGEST_FRAME_S = 0.25;

async function readJson(path) {
  const response = await fetch(path);
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`);
  }
  return response.json();
}

function paintStatus(failure) {
  const status = byId("status");
  status.hidden = failure === null;
  status.classList.toggle("failure", failure !== null);
  for (const id of ["map", "timeline", "inspector"]) {
    byId(id).hidden = failure !== null;
  }
  if (failure) {
    setText(status, `This session could not be loaded: ${failure.file} (${failure.message}).`);
  }
}

async function start() {
  const loaded = await Promise.all(SESSION_IDS.map((id) => loadSession(id, readJson)));
  const sessions = Object.fromEntries(loaded.map((session) => [session.id, session]));
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let state = initialState(reducedMotion);
  let previousFrame = null;

  const refreshTooltip = installTooltips(byId("tooltip"));
  const paintProfiles = toggleGroup(byId("profiles"), (profile) =>
    dispatch({ type: "profile", profile }),
  );
  const paintSessions = toggleGroup(byId("sessions"), (sessionId) =>
    dispatch({ type: "session", sessionId }),
  );
  const paintTopbar = topbar();
  const paintBrain = brain();
  const paintTimeline = timeline(dispatch);
  const paintInspector = inspector(dispatch);

  function paint() {
    const view = viewModel(sessions, state);
    document.body.classList.toggle("researcher", state.profile === "researcher");
    paintTopbar(view.badge);
    paintProfiles(view.profiles);
    paintSessions(view.sessions);
    paintStatus(view.failure);
    if (!view.failure) {
      paintBrain(view.map, view.moment);
      paintTimeline(view);
      paintInspector(view.inspector);
    }
    refreshTooltip();
  }

  function dispatch(action) {
    state = reduce(state, action);
    paint();
  }

  function frame(now) {
    if (previousFrame !== null && state.playing) {
      const elapsedS = Math.min((now - previousFrame) / 1000, LONGEST_FRAME_S);
      dispatch({ type: "tick", elapsedS });
    }
    previousFrame = now;
    window.requestAnimationFrame(frame);
  }

  paint();
  window.requestAnimationFrame(frame);
}

start();
