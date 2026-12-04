import { byId, create, describe, setText, toggleGroup, whenChanged } from "./dom.js";

const LANE_PX = 12;
const SCRUB_STEP_S = 5;
const SCRUB_KEYS = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1 };

const percent = (seconds, durationS) => `${(100 * seconds) / durationS}%`;

function span(node, startS, endS, durationS) {
  node.style.left = percent(startS, durationS);
  node.style.width = percent(endS - startS, durationS);
  return node;
}

function eventLine(event, durationS, dispatch) {
  const button = create("button", { type: "button", "data-event": event.eventId });
  button.style.top = `${event.lane * LANE_PX}px`;
  button.addEventListener("click", () => dispatch(event.select));
  describe(button, `${event.text}. ${event.tooltip}`);
  button.setAttribute("aria-label", event.text);
  return span(button, event.startS, event.endS, durationS);
}

export function timeline(dispatch) {
  const scrub = byId("scrub");
  let timeS = 0;
  byId("play").addEventListener("click", () => dispatch({ type: "toggle" }));
  byId("restart").addEventListener("click", () => dispatch({ type: "restart" }));
  scrub.addEventListener("input", () => dispatch({ type: "seek", timeS: Number(scrub.value) }));
  scrub.addEventListener("keydown", (event) => {
    const direction = SCRUB_KEYS[event.key];
    if (direction) {
      event.preventDefault();
      dispatch({ type: "seek", timeS: timeS + direction * SCRUB_STEP_S });
    }
  });
  const speeds = toggleGroup(byId("speeds"), (speed) => dispatch({ type: "speed", speed }));
  const build = whenChanged((content, durationS) => {
    byId("hatches").replaceChildren(
      ...content.hatches.map(({ startS, endS }) =>
        span(create("div", { class: "hatched" }), startS, endS, durationS),
      ),
    );
    byId("hatch-key").hidden = content.hatches.length === 0;
    byId("boundary").style.left = percent(content.boundaryS, durationS);
    const empty = content.empty ? [create("p", {}, content.empty)] : [];
    byId("events").replaceChildren(
      ...empty,
      ...content.events.map((event) => eventLine(event, durationS, dispatch)),
    );
  });

  return (view) => {
    timeS = view.timeS;
    setText(byId("play"), view.playing ? "Pause" : "Play");
    setText(byId("clock"), view.clock);
    setText(byId("duration"), view.durationClock);
    speeds(view.speeds.map((id) => ({ id, label: `${id}x`, selected: id === view.speed })));
    scrub.max = String(view.durationS);
    scrub.value = String(view.timeS);
    scrub.setAttribute("aria-valuetext", view.clock);
    byId("progress").style.width = percent(view.timeS, view.durationS);
    build(view.timeline.key, view.timeline, view.durationS);
    for (const event of view.timeline.events) {
      const button = byId("events").querySelector(`[data-event="${event.eventId}"]`);
      button.classList.toggle("active", event.active);
      button.classList.toggle("selected", event.selected);
      button.setAttribute("aria-pressed", String(event.selected));
    }
  };
}
