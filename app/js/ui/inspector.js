import { byId, create, describe, setText, whenChanged } from "./dom.js";

function chapterMark(chapter, dispatch) {
  const name = `Chapter ${chapter.number}, ${chapter.range}: ${chapter.title}`;
  const button = create("button", { type: "button", "data-chapter": chapter.id });
  button.addEventListener("click", () => dispatch(chapter.select));
  describe(button, name);
  button.setAttribute("aria-label", name);
  return button;
}

function pill(event, dispatch) {
  const button = create(
    "button",
    { type: "button", "data-event": event.eventId },
    create("span", {}, event.text),
    create("small", {}, event.tag),
  );
  button.addEventListener("click", () => dispatch(event.select));
  describe(button, event.tooltip);
  return create("li", {}, button);
}

function paintStory(interpretation, gap) {
  byId("story").hidden = interpretation === null;
  if (byId("story-text").textContent !== (interpretation?.narrative ?? "")) {
    byId("story").scrollTop = 0;
  }
  setText(byId("story-label"), interpretation?.label ?? "");
  setText(byId("story-title"), interpretation?.title ?? "");
  setText(byId("story-text"), interpretation?.narrative ?? "");
  setText(byId("gap"), gap ?? "");
}

function paintContext(context) {
  setText(byId("phase"), context.phase);
  setText(byId("quality"), context.detail ?? "");
  byId("quality").dataset.quality = context.quality;
  setText(byId("splice"), context.splice ?? "");
}

export function inspector(dispatch) {
  const build = whenChanged((content) => {
    byId("chapters").replaceChildren(
      ...content.chapters.map((chapter) => chapterMark(chapter, dispatch)),
    );
    byId("pills").replaceChildren(...content.evidence.pills.map((event) => pill(event, dispatch)));
    setText(byId("no-evidence"), content.evidence.empty ?? "");
    setText(byId("footnote"), content.evidence.footnote ?? "");
    setText(byId("disclaimer"), content.evidence.disclaimer ?? "");
  });
  const facts = whenChanged((rows) => {
    byId("facts").replaceChildren(
      ...rows.flatMap(({ label, value }) => [create("dt", {}, label), create("dd", {}, value)]),
    );
  });

  return (content) => {
    build(content.key, content);
    setText(byId("window"), content.windowLabel);
    paintContext(content.context);
    setText(byId("signal"), content.signal.text);
    facts(JSON.stringify(content.signal.facts), content.signal.facts);
    paintStory(content.interpretation, content.gap);
    for (const chapter of content.chapters) {
      const button = byId("chapters").querySelector(`[data-chapter="${chapter.id}"]`);
      button.setAttribute("aria-pressed", String(chapter.active));
    }
    for (const event of content.evidence.pills) {
      const button = byId("pills").querySelector(`[data-event="${event.eventId}"]`);
      button.classList.toggle("active", event.active);
      button.classList.toggle("selected", event.selected);
      button.setAttribute("aria-pressed", String(event.selected));
    }
  };
}
