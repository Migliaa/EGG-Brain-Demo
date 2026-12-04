import { byId, create, setText, whenChanged } from "./dom.js";

function paintReport(badge) {
  const counts = badge.counts.flatMap(({ label, value }) => [
    create("dt", {}, label),
    create("dd", {}, String(value)),
  ]);
  const violations = badge.violations.map((violation) => create("li", {}, violation));
  byId("grounding").replaceChildren(
    create("h2", {}, "Automated Fact-Check"),
    ...(badge.subtitle ? [create("p", {}, badge.subtitle)] : []),
    ...(badge.summary ? [create("p", { class: "summary" }, badge.summary)] : []),
    ...(counts.length ? [create("dl", {}, ...counts)] : []),
    ...(violations.length ? [create("ul", {}, ...violations)] : []),
    create("p", {}, badge.note),
  );
}

export function topbar() {
  const report = whenChanged(paintReport);
  return (badge) => {
    setText(byId("badge"), badge.label);
    byId("badge").dataset.status = badge.status;
    report(JSON.stringify(badge), badge);
  };
}
