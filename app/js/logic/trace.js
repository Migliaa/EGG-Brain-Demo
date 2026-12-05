export const MIN_SPAN_S = 5;
const MAX_TICKS = 13;
const TICK_STEPS_S = [1, 2, 5, 10, 20];

export const fullRange = (durationS) => ({ startS: 0, endS: durationS });

const spanOf = (range) => range.endS - range.startS;
const allowedSpan = (spanS, durationS) => Math.min(Math.max(spanS, MIN_SPAN_S), durationS);

function placed(startS, spanS, durationS) {
  const span = allowedSpan(spanS, durationS);
  const start = Math.min(Math.max(startS, 0), durationS - span);
  return { startS: start, endS: start + span };
}

function centered(middleS, spanS, durationS) {
  return placed(middleS - allowedSpan(spanS, durationS) / 2, spanS, durationS);
}

export function rangeBetween(fromS, toS, durationS) {
  return centered((fromS + toS) / 2, Math.abs(toS - fromS), durationS);
}

export function scaledRange(range, factor, durationS) {
  return centered((range.startS + range.endS) / 2, spanOf(range) * factor, durationS);
}

export function movedRange(range, startS, durationS) {
  return placed(startS, spanOf(range), durationS);
}

export function pannedRange(range, fraction, durationS) {
  return movedRange(range, range.startS + fraction * spanOf(range), durationS);
}

export function rangeHolding(range, timeS, durationS) {
  const holds = timeS >= range.startS && timeS <= range.endS;
  return holds ? range : centered(timeS, spanOf(range), durationS);
}

export function timePosition(range, width, timeS) {
  return ((timeS - range.startS) / spanOf(range)) * width;
}

export function timeAt(range, width, x) {
  const share = Math.min(Math.max(x / width, 0), 1);
  return range.startS + share * spanOf(range);
}

export function valuePosition([low, high], height, value) {
  return ((high - value) / (high - low)) * height;
}

export function tracePoints(samples, rateHz, range, width) {
  const first = Math.max(Math.ceil(range.startS * rateHz), 0);
  const last = Math.min(Math.floor(range.endS * rateHz), samples.length - 1);
  const columns = new Map();
  for (let index = first; index <= last; index += 1) {
    const x = timePosition(range, width, index / rateHz);
    const column = Math.min(Math.floor(x), Math.ceil(width) - 1);
    const held = columns.get(column) ?? { low: index, high: index };
    held.low = samples[index] < samples[held.low] ? index : held.low;
    held.high = samples[index] > samples[held.high] ? index : held.high;
    columns.set(column, held);
  }
  return [...columns.values()].flatMap(({ low, high }) => {
    const ordered = low === high ? [low] : [Math.min(low, high), Math.max(low, high)];
    return ordered.map((index) => [index / rateHz, samples[index]]);
  });
}

export function timeTicks(range) {
  const step =
    TICK_STEPS_S.find((candidate) => spanOf(range) / candidate < MAX_TICKS) ?? TICK_STEPS_S.at(-1);
  const first = Math.ceil(range.startS / step) * step;
  const count = Math.floor((range.endS - first) / step) + 1;
  return Array.from({ length: count }, (_, index) => first + index * step);
}

export function withLanes(events) {
  const laneEnds = [];
  const placedEvents = [...events]
    .sort((first, second) => first.startS - second.startS)
    .map((event) => {
      const free = laneEnds.findIndex((end) => end <= event.startS);
      const lane = free === -1 ? laneEnds.length : free;
      laneEnds[lane] = event.endS;
      return { ...event, lane };
    });
  return { events: placedEvents, laneCount: laneEnds.length };
}
