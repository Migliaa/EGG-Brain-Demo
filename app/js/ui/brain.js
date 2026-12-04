import { byId, describe, setText } from "./dom.js";

const HEAT_STRENGTH = 0.95;
const DIMMED = 0.3;

function paintRegion(region, anyOutlined) {
  const group = document.querySelector(`[data-region="${region.id}"]`);
  const heat = document.querySelector(`[data-heat="${region.id}"]`);
  const focus = anyOutlined && !region.outlined ? DIMMED : 1;
  if (region.usable) {
    heat.style.fill = `var(--${region.band})`;
  }
  heat.style.opacity = String((region.opacity ?? 0) * HEAT_STRENGTH * focus);
  group.classList.toggle("unusable", !region.usable);
  group.classList.toggle("outlined", region.outlined);
  setText(group.querySelector(".reading"), region.label);
  describe(group, region.tooltip);
}

export function brain() {
  return (map, moment) => {
    const anyOutlined = map.regions.some((region) => region.outlined);
    for (const region of map.regions) {
      paintRegion(region, anyOutlined);
    }
    byId("map").classList.toggle("artifact", map.artifact);
    setText(byId("moment"), moment?.text ?? "");
    byId("moment").dataset.tone = moment?.tone ?? "";
    setText(byId("map-note"), map.note);
  };
}
