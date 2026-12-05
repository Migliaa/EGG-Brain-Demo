import {
  fullRange,
  movedRange,
  pannedRange,
  rangeBetween,
  rangeHolding,
  scaledRange,
} from "./trace.js";

export const DURATION_S = 120;
export const SPEEDS = [1, 2, 4, 8];

export function initialState(reducedMotion) {
  return {
    sessionId: "Subject08",
    profile: "coach",
    timeS: 55,
    playing: !reducedMotion,
    speed: 4,
    selectedEventId: null,
    view: "story",
    channel: "Fz",
    metric: "workload",
    range: fullRange(DURATION_S),
    hoverS: null,
  };
}

function moveTo(state, timeS, changes) {
  const clamped = Math.min(Math.max(timeS, 0), DURATION_S);
  return { ...state, timeS: clamped, selectedEventId: null, ...changes };
}

function play(state) {
  const from = state.timeS >= DURATION_S ? 0 : state.timeS;
  return moveTo(state, from, { playing: true });
}

function advance(state, elapsedS) {
  if (!state.playing) {
    return state;
  }
  const timeS = Math.min(state.timeS + elapsedS * state.speed, DURATION_S);
  return { ...state, timeS, playing: timeS < DURATION_S };
}

function show(state, view) {
  const entering = view === "pipeline";
  return {
    ...state,
    view,
    hoverS: null,
    playing: entering ? false : state.playing,
    range: entering ? rangeHolding(state.range, state.timeS, DURATION_S) : state.range,
  };
}

function select(state, { timeS, eventId }) {
  const moved = moveTo(state, timeS, { playing: false, selectedEventId: eventId });
  return { ...moved, range: rangeHolding(state.range, moved.timeS, DURATION_S) };
}

const withRange = (state, range) => ({ ...state, range, hoverS: null });

export function reduce(state, action) {
  switch (action.type) {
    case "tick":
      return advance(state, action.elapsedS);
    case "play":
      return play(state);
    case "toggle":
      return state.playing ? { ...state, playing: false } : play(state);
    case "restart":
      return moveTo(state, 0);
    case "seek":
      return moveTo(state, action.timeS, { playing: false });
    case "select":
      return select(state, action);
    case "speed":
      return { ...state, speed: action.speed };
    case "profile":
      return { ...state, profile: action.profile };
    case "session":
      return { ...state, sessionId: action.sessionId, selectedEventId: null, hoverS: null };
    case "view":
      return show(state, action.view);
    case "channel":
      return { ...state, channel: action.channel };
    case "metric":
      return { ...state, metric: action.metric };
    case "zoom":
      return withRange(state, rangeBetween(action.fromS, action.toS, DURATION_S));
    case "zoomBy":
      return withRange(state, scaledRange(state.range, action.factor, DURATION_S));
    case "pan":
      return withRange(state, pannedRange(state.range, action.fraction, DURATION_S));
    case "scroll":
      return withRange(state, movedRange(state.range, action.startS, DURATION_S));
    case "resetZoom":
      return withRange(state, fullRange(DURATION_S));
    case "hover":
      return { ...state, hoverS: action.timeS };
    default:
      throw new Error(`unknown action: ${action.type}`);
  }
}
