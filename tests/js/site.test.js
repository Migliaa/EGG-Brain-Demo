import assert from "node:assert/strict";
import { readFile, readdir } from "node:fs/promises";
import { test } from "node:test";

import { APP_URL } from "./helpers.js";

const REMOTE = /(?:\b(?:https?|wss?):|["'(=]\s*)\/\/[^\s"')<>]+/g;
const NAMESPACES = ["http://www.w3.org/2000/svg"];

function remoteAddresses(text) {
  const found = text.match(REMOTE) ?? [];
  return found.filter((address) => !NAMESPACES.some((name) => address.endsWith(name)));
}

test("test_site_loads_nothing_from_other_hosts", async () => {
  for (const sample of ['src="https://cdn.test/a.js"', "url(//fonts.test/a.woff2)", "fetch('http://a.test')"]) {
    assert.equal(remoteAddresses(sample).length, 1, sample);
  }
  const names = await readdir(APP_URL, { recursive: true });
  const pages = names.filter((name) => /\.(html|css|js|json|svg)$/.test(name));
  assert.ok(pages.length >= 8);
  const urls = [...pages.map((name) => new URL(name.replaceAll("\\", "/"), APP_URL)), new URL("../index.html", APP_URL)];
  for (const url of urls) {
    assert.deepEqual(remoteAddresses(await readFile(url, "utf8")), [], url.pathname);
  }
  const page = await readFile(new URL("index.html", APP_URL), "utf8");
  assert.match(page, /http-equiv="Content-Security-Policy" content="default-src 'self'/);
});
