export const byId = (id) => document.getElementById(id);

export function create(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    node.setAttribute(name, value);
  }
  node.append(...children);
  return node;
}

export function setText(node, text) {
  if (node.textContent !== text) {
    node.textContent = text;
  }
}

export function describe(node, text) {
  node.dataset.tooltip = text;
  node.setAttribute(node instanceof SVGElement ? "aria-label" : "aria-description", text);
}

export function whenChanged(paint) {
  let painted = null;
  return (key, ...input) => {
    if (key !== painted) {
      painted = key;
      paint(...input);
    }
  };
}

export function toggleGroup(container, onChoose) {
  const buttons = new Map();
  return (choices) => {
    for (const choice of choices) {
      if (!buttons.has(choice.id)) {
        const button = create("button", { type: "button" }, choice.label);
        button.addEventListener("click", () => onChoose(choice.id));
        if (choice.tooltip) {
          describe(button, choice.tooltip);
        }
        buttons.set(choice.id, button);
        container.append(button);
      }
      const button = buttons.get(choice.id);
      button.setAttribute("aria-pressed", String(choice.selected));
      button.classList.toggle("failed", choice.failed === true);
    }
  };
}

const GAP = 12;

export function installTooltips(tooltip) {
  let target = null;

  function place(x, below, above) {
    const { width, height } = tooltip.getBoundingClientRect();
    const left = Math.min(Math.max(x - width / 2, GAP), window.innerWidth - width - GAP);
    const top = below + height + GAP > window.innerHeight ? above - height - GAP : below + GAP;
    tooltip.style.left = `${left}px`;
    tooltip.style.top = `${top}px`;
  }

  function hide() {
    target = null;
    tooltip.hidden = true;
  }

  function show(node, pointer) {
    target = node;
    tooltip.textContent = node.dataset.tooltip;
    tooltip.hidden = false;
    if (pointer) {
      place(pointer.clientX, pointer.clientY + GAP, pointer.clientY);
    } else {
      const box = node.getBoundingClientRect();
      place(box.left + box.width / 2, box.bottom, box.top);
    }
  }

  document.addEventListener("pointerover", (event) => {
    const node = event.target.closest("[data-tooltip]");
    if (node) {
      show(node, event);
    } else {
      hide();
    }
  });
  document.addEventListener("focusin", (event) => {
    const node = event.target.closest("[data-tooltip]");
    if (node?.matches(":focus-visible")) {
      show(node);
    }
  });
  document.addEventListener("focusout", hide);
  document.documentElement.addEventListener("pointerleave", hide);
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      hide();
    }
  });

  return () => {
    if (target && !target.isConnected) {
      hide();
    } else if (target) {
      setText(tooltip, target.dataset.tooltip);
    }
  };
}
