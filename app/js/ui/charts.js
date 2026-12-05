import { timeAt, timePosition, timeTicks, tracePoints, valuePosition } from "../logic/trace.js";
import { byId, describe, whenChanged } from "./dom.js";

export const MARGIN = { left: 46, right: 14 };
const LANE_PX = 17;
const TICK_PAD_PX = 8;
const DRAG_PX = 4;
const SVG = "http://www.w3.org/2000/svg";

export function shape(tag, attributes = {}, ...children) {
  const node = document.createElementNS(SVG, tag);
  for (const [name, value] of Object.entries(attributes)) {
    node.setAttribute(name, value);
  }
  node.append(...children);
  return node;
}

export const line = (x1, y1, x2, y2, name) => shape("line", { x1, y1, x2, y2, class: name });

export const label = (x, y, text, name, anchor = "start") =>
  shape("text", { x, y, class: name, "text-anchor": anchor }, text);

export function block(range, width, { startS, endS }, y, height, name) {
  const x = timePosition(range, width, startS);
  const span = timePosition(range, width, endS) - x;
  return shape("rect", { x, y, width: Math.max(span, 0), height, class: name });
}

export function plotSize(svg) {
  const box = svg.getBoundingClientRect();
  return {
    left: box.left,
    width: Math.max(box.width - MARGIN.left - MARGIN.right, 1),
    height: box.height,
  };
}

function frame(view, svg, top) {
  const { width, height } = plotSize(svg);
  const inner = Math.max(height - top - TICK_PAD_PX, 1);
  const plot = shape("svg", { x: MARGIN.left, y: top, width, height: inner });
  const x = (timeS) => timePosition(view.range, width, timeS);
  return { width, height: inner, top, plot, x };
}

function backdrop(view, area) {
  const { width, height, x } = area;
  const joined = x(view.boundary.timeS);
  return [
    shape("rect", { x: 0, y: 0, width, height, class: "paper" }),
    ...view.flags.map((flag) => block(view.range, width, flag, 0, height, "flag")),
    line(joined, 0, joined, height, "joined"),
    label(joined + 4, 10, view.boundary.label, "joined-label"),
  ];
}

function yAxis(area, domain, values, unit) {
  const marks = values.map((value) => {
    const y = area.top + valuePosition(domain, area.height, value);
    return label(MARGIN.left - 6, y + 4, String(value).replace("-", "−"), "tick", "end");
  });
  return [...marks, label(4, area.top + area.height / 4, unit, "tick")];
}

function trace(view, area, samples, domain, name) {
  const points = tracePoints(samples, view.rateHz, view.range, area.width).map(
    ([timeS, value]) =>
      `${area.x(timeS).toFixed(1)},${valuePosition(domain, area.height, value).toFixed(1)}`,
  );
  return shape("polyline", { points: points.join(" "), class: name });
}

function voltageChart(view, svg, samples, behind) {
  const area = frame(view, svg, TICK_PAD_PX);
  const limit = view.voltageLimit;
  const domain = [-limit, limit];
  const zero = valuePosition(domain, area.height, 0);
  area.plot.append(
    ...backdrop(view, area),
    line(0, zero, area.width, zero, "zero"),
    ...(behind ? [trace(view, area, behind, domain, "trace behind")] : []),
    trace(view, area, samples, domain, "trace"),
  );
  return { area, nodes: [area.plot, ...yAxis(area, domain, [limit, 0, -limit], "µV")] };
}

function references(view, area) {
  const { domain, band, thresholds } = view.z;
  const y = (value) => valuePosition(domain, area.height, value);
  const [low, high] = band;
  return [
    shape("rect", { x: 0, y: y(high), width: area.width, height: y(low) - y(high), class: "band" }),
    line(0, y(0), area.width, y(0), "zero"),
    ...thresholds.flatMap(({ value, label: name }) => [
      line(0, y(value), area.width, y(value), "threshold"),
      label(area.width - 4, y(value) - 3, name, "threshold-label", "end"),
    ]),
  ];
}

function steps(view, area) {
  const y = (z) => valuePosition(view.z.domain, area.height, z).toFixed(1);
  return view.z.runs.map((run) => {
    const path = run.map(
      (step, at) =>
        `${at === 0 ? `M${area.x(step.startS)} ${y(step.z)}` : `V${y(step.z)}`}H${area.x(step.endS)}`,
    );
    return shape("path", { d: path.join(""), class: "steps" });
  });
}

function eventTints(view, area) {
  return view.z.events.map((event) =>
    block(view.range, area.width, event, 0, area.height, event.selected ? "tint selected" : "tint"),
  );
}

function eventDots(view, area) {
  return view.z.events.flatMap((event) =>
    event.dots.map((dot) =>
      shape("circle", {
        cx: area.x(dot.timeS),
        cy: valuePosition(view.z.domain, area.height, dot.z),
        r: event.selected ? 4.5 : 3,
        class: "cited",
      }),
    ),
  );
}

function eventLane(view, width, event, dispatch) {
  const left = Math.max(timePosition(view.range, width, event.startS), 0);
  const right = Math.min(timePosition(view.range, width, event.endS), width);
  if (right <= left) {
    return [];
  }
  const size = { width: right - left, height: LANE_PX - 2 };
  const node = shape(
    "g",
    {
      class: event.selected ? "lane selected" : "lane",
      "data-event": event.eventId,
      tabindex: 0,
      role: "button",
      "aria-pressed": event.selected,
    },
    shape(
      "svg",
      { x: MARGIN.left + left, y: event.lane * LANE_PX, ...size },
      shape("rect", { ...size, rx: 4 }),
      label(4, 11, event.label, "lane-label"),
    ),
  );
  node.addEventListener("click", () => dispatch(event.select));
  node.addEventListener("keydown", (key) => {
    if (key.key === "Enter" || key.key === " ") {
      key.preventDefault();
      dispatch(event.select);
    }
  });
  describe(node, event.tooltip);
  node.setAttribute("aria-label", event.tooltip);
  return [node];
}

function zChart(view, svg, dispatch) {
  const area = frame(view, svg, view.z.laneCount * LANE_PX + TICK_PAD_PX);
  const { domain, empty } = view.z;
  area.plot.append(
    ...backdrop(view, area),
    ...eventTints(view, area),
    ...(empty ? [] : references(view, area)),
    ...steps(view, area),
    ...eventDots(view, area),
    ...(empty ? [label(area.width / 2, area.height / 2, empty, "empty", "middle")] : []),
  );
  const [low, high] = domain;
  const every = Array.from({ length: high - low + 1 }, (_, at) => low + at);
  const marks = every.filter((value) => value % 2 === 0);
  const lanes = view.z.events.flatMap((event) => eventLane(view, area.width, event, dispatch));
  return { area, nodes: [area.plot, ...lanes, ...(empty ? [] : yAxis(area, domain, marks, "Z"))] };
}

function timeAxis(view, svg) {
  const { width } = plotSize(svg);
  return timeTicks(view.range).map((timeS) => {
    const x = timePosition(view.range, width, timeS);
    const anchor = x > width - MARGIN.right ? "end" : "middle";
    return label(MARGIN.left + x, 12, `${timeS} s`, "tick", anchor);
  });
}

function cursor(view, area, selection) {
  const { range, hover, playheadS } = view;
  const { width, height, x } = area;
  const upright = (timeS, name) => line(x(timeS), 0, x(timeS), height, name);
  return [
    ...(hover ? [block(range, width, hover, 0.5, height - 1, "window-outline")] : []),
    ...(selection ? [block(range, width, selection, 0, height, "selection")] : []),
    upright(playheadS, "playhead"),
    ...(hover ? [upright(hover.timeS, "crosshair")] : []),
  ];
}

export function charts(dispatch) {
  const container = byId("charts");
  const ids = ["raw-chart", "filtered-chart", "z-chart"];
  const cursors = new Map();
  let shown = null;
  let drag = null;

  const build = whenChanged((view) => {
    const focused = document.activeElement?.closest("#z-chart [data-event]")?.dataset.event;
    const built = [
      voltageChart(view, byId("raw-chart"), view.raw.samples, null),
      voltageChart(view, byId("filtered-chart"), view.filtered.samples, view.filtered.behind),
      zChart(view, byId("z-chart"), dispatch),
    ];
    built.forEach(({ area, nodes }, at) => {
      const layer = shape("g", { class: "cursor" });
      area.plot.append(layer);
      cursors.set(ids[at], { area, layer });
      byId(ids[at]).replaceChildren(...nodes);
    });
    byId("time-axis").replaceChildren(...timeAxis(view, byId("time-axis")));
    if (focused) {
      byId("z-chart").querySelector(`[data-event="${focused}"]`)?.focus();
    }
  });

  function paintCursors() {
    const selection = drag?.moved
      ? { startS: Math.min(drag.fromS, drag.toS), endS: Math.max(drag.fromS, drag.toS) }
      : null;
    for (const { area, layer } of cursors.values()) {
      layer.replaceChildren(...cursor(shown, area, selection));
    }
  }

  function pointed(event) {
    const { left, width } = plotSize(byId("raw-chart"));
    const x = event.clientX - left - MARGIN.left;
    return { x, inside: x >= 0 && x <= width, timeS: timeAt(shown.range, width, x) };
  }

  function hover(timeS) {
    if (timeS !== (shown.hover?.timeS ?? null)) {
      dispatch({ type: "hover", timeS });
    }
  }

  container.addEventListener("pointerdown", (event) => {
    const { x, inside, timeS } = pointed(event);
    if (event.button === 0 && inside && !event.target.closest("[data-event]")) {
      event.preventDefault();
      container.setPointerCapture(event.pointerId);
      drag = { x, fromS: timeS, toS: timeS, moved: false };
    }
  });
  container.addEventListener("pointermove", (event) => {
    const { x, inside, timeS } = pointed(event);
    if (drag) {
      drag.toS = timeS;
      drag.moved ||= Math.abs(x - drag.x) > DRAG_PX;
    }
    hover(inside || drag ? timeS : null);
    paintCursors();
  });
  container.addEventListener("pointerup", () => {
    if (!drag) {
      return;
    }
    const { moved, fromS, toS } = drag;
    drag = null;
    dispatch(moved ? { type: "zoom", fromS, toS } : { type: "seek", timeS: fromS });
  });
  container.addEventListener("pointercancel", () => {
    drag = null;
    paintCursors();
  });
  container.addEventListener("pointerleave", () => {
    if (!drag) {
      hover(null);
    }
  });

  return (view) => {
    shown = view;
    const { width, height } = byId("charts").getBoundingClientRect();
    const selected = view.z.events.filter((event) => event.selected).map((event) => event.eventId);
    build(JSON.stringify([view.key, view.range, width, height, selected]), view);
    paintCursors();
  };
}
