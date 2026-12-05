import { timeAt, timePosition } from "../logic/trace.js";
import { MARGIN, block, charts, line, plotSize, shape } from "./charts.js";
import { byId, create, setText, toggleGroup } from "./dom.js";

const ZOOM_IN = { type: "zoomBy", factor: 0.5 };
const ZOOM_OUT = { type: "zoomBy", factor: 2 };
const EARLIER = { type: "pan", fraction: -0.25 };
const LATER = { type: "pan", fraction: 0.25 };
const KEYS = {
  "+": ZOOM_IN,
  "=": ZOOM_IN,
  "-": ZOOM_OUT,
  "−": ZOOM_OUT,
  ArrowLeft: EARLIER,
  ArrowRight: LATER,
};
const BUTTONS = {
  "zoom-in": ZOOM_IN,
  "zoom-out": ZOOM_OUT,
  "pan-back": EARLIER,
  "pan-forward": LATER,
  "zoom-reset": { type: "resetZoom" },
};

function installZoomControls(dispatch) {
  for (const [id, action] of Object.entries(BUTTONS)) {
    byId(id).addEventListener("click", () => dispatch(action));
  }
  document.addEventListener("keydown", (event) => {
    const action = KEYS[event.key];
    if (action && !byId("pipeline").hidden && !event.ctrlKey && !event.metaKey && !event.altKey) {
      event.preventDefault();
      dispatch(action);
    }
  });
}

function paintZoom(zoom) {
  setText(byId("zoom-label"), zoom.label);
  byId("zoom-in").disabled = !zoom.canZoomIn;
  for (const id of ["zoom-out", "pan-back", "pan-forward", "zoom-reset"]) {
    byId(id).disabled = !zoom.canZoomOut;
  }
}

function overviewStrip(dispatch) {
  const strip = byId("overview");
  let shown = null;
  let grip = null;

  function pointedTime(event) {
    const { left, width } = plotSize(strip);
    return timeAt(shown.overview.range, width, event.clientX - left - MARGIN.left);
  }

  function scroll(event) {
    dispatch({ type: "scroll", startS: pointedTime(event) - grip });
  }

  strip.addEventListener("pointerdown", (event) => {
    if (event.button !== 0) {
      return;
    }
    event.preventDefault();
    strip.setPointerCapture(event.pointerId);
    const { startS, endS } = shown.overview.visible;
    const timeS = pointedTime(event);
    grip = timeS >= startS && timeS <= endS ? timeS - startS : (endS - startS) / 2;
    scroll(event);
  });
  strip.addEventListener("pointermove", (event) => {
    if (grip !== null) {
      scroll(event);
    }
  });
  for (const type of ["pointerup", "pointercancel"]) {
    strip.addEventListener(type, () => {
      grip = null;
    });
  }

  return (view) => {
    shown = view;
    const { width, height } = plotSize(strip);
    const { range, visible } = view.overview;
    const upright = (timeS, name) => {
      const x = timePosition(range, width, timeS);
      return line(x, 0, x, height, name);
    };
    const plot = shape(
      "svg",
      { x: MARGIN.left, y: 0, width, height },
      shape("rect", { x: 0, y: 0, width, height, class: "paper" }),
      ...view.flags.map((flag) => block(range, width, flag, 0, height, "flag")),
      ...view.z.events.map((event) =>
        block(range, width, event, 4 + event.lane * 6, 4, "overview-event"),
      ),
      upright(view.boundary.timeS, "joined"),
      upright(view.playheadS, "playhead"),
      block(range, width, visible, 1, height - 2, "visible"),
    );
    strip.replaceChildren(plot);
  };
}

function paintReadout(readout) {
  const pairs = [
    ["t", readout.time],
    ["raw", readout.raw],
    ["filtered", readout.filtered],
    ["window", readout.window],
    [readout.metric, readout.score],
  ];
  const parts = pairs.map(([name, value]) =>
    create("span", {}, create("small", {}, name), ` ${value}`),
  );
  const artifact = readout.artifact ? [create("span", { class: "flagged" }, readout.artifact)] : [];
  byId("readout").replaceChildren(...parts, ...artifact);
}

function paintCaptions(view) {
  for (const [id, chart] of [
    ["raw", view.raw],
    ["filtered", view.filtered],
    ["z", view.z],
  ]) {
    setText(byId(`${id}-title`), chart.title);
    setText(byId(`${id}-note`), chart.note);
  }
  setText(byId("z-events"), view.z.noEvents ?? "");
}

export function pipeline(dispatch) {
  const choose = (id, type, field) =>
    toggleGroup(byId(id), (value) => dispatch({ type, [field]: value }));
  const paintSessions = choose("pipeline-sessions", "session", "sessionId");
  const paintChannels = choose("channels", "channel", "channel");
  const paintMetrics = choose("metrics", "metric", "metric");
  installZoomControls(dispatch);
  const paintCharts = charts(dispatch);
  const paintOverview = overviewStrip(dispatch);

  return (view) => {
    paintSessions(view.sessions);
    paintChannels(view.channels);
    paintMetrics(view.metrics);
    paintZoom(view.zoom);
    const { failure } = view.pipeline;
    byId("pipeline-status").hidden = failure === null;
    byId("traces").hidden = failure !== null;
    if (failure) {
      setText(
        byId("pipeline-status"),
        `The Inspector cannot show this session: ${failure.file} (${failure.message}).`,
      );
      return;
    }
    paintCaptions(view.pipeline);
    paintReadout(view.pipeline.readout);
    paintCharts(view.pipeline);
    paintOverview(view.pipeline);
  };
}
