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
      return moveTo(state, action.timeS, { playing: false, selectedEventId: action.eventId });
    case "speed":
      return { ...state, speed: action.speed };
    case "profile":
      return { ...state, profile: action.profile };
    case "session":
      return { ...state, sessionId: action.sessionId, selectedEventId: null };
    default:
      throw new Error(`unknown action: ${action.type}`);
  }
}
