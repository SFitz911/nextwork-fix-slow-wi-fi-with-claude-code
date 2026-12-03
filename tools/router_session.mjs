// My browser session against the lab router's admin page (headless Chromium via playwright-core).
//   node router_session.mjs audit            log in, screenshot the settings, save the config export, print the settings as JSON
//   node router_session.mjs set FIELD VALUE  change one setting, save, and read the value back from the page
// The admin password is read from ~/.nw-wifi/router-password and typed into the form; it is never printed or saved.
import { chromium } from "/workspace/nextwork-portfolio/tools-node/node_modules/playwright-core/index.mjs";
import fs from "node:fs"; import os from "node:os"; import path from "node:path";

const ROUTER = "http://192.168.60.1", HERE = path.dirname(new URL(import.meta.url).pathname), ROOT = path.dirname(HERE);
const shell = fs.readdirSync(path.join(os.homedir(), ".cache/ms-playwright")).find(d => d.startsWith("chromium_headless_shell"));
const exe = path.join(os.homedir(), ".cache/ms-playwright", shell, "chrome-headless-shell-linux64/chrome-headless-shell");
const [cmd, field, value] = process.argv.slice(2);
const stamp = new Date().toISOString().slice(11, 19).replaceAll(":", "");

const browser = await chromium.launch({ executablePath: exe });
const page = await (await browser.newContext({ acceptDownloads: true })).newPage();
try {
  await page.goto(`${ROUTER}/login`);
  await page.fill("#password", fs.readFileSync(path.join(os.homedir(), ".nw-wifi/router-password"), "utf8").trim());
  await Promise.all([page.waitForURL("**/wifi"), page.click("#login")]);
  const read = async () => Object.fromEntries(await Promise.all(
    (await page.$$("td[id^=v-]")).map(async td => [(await td.getAttribute("id")).slice(2), (await td.textContent()).trim()])));
  if (cmd === "audit") {
    fs.mkdirSync(path.join(ROOT, "backups"), { recursive: true });
    await page.screenshot({ path: path.join(ROOT, `screenshots/settings-${stamp}.png`), fullPage: true });
    const [dl] = await Promise.all([page.waitForEvent("download"), page.click("#backup")]);
    const saved = path.join(ROOT, "backups", `${stamp}-${dl.suggestedFilename()}`); await dl.saveAs(saved);
    console.log(JSON.stringify({ settings: await read(), backup: path.relative(ROOT, saved) }, null, 1));
  } else if (cmd === "set") {
    const before = (await read())[field];
    await page.selectOption(`#sel-${field}`, value);
    await Promise.all([page.waitForURL("**/wifi"), page.click(`#save-${field}`)]);
    const after = (await read())[field];
    await page.screenshot({ path: path.join(ROOT, `screenshots/set-${field}-${stamp}.png`), fullPage: true });
    console.log(JSON.stringify({ field, before, requested: value, read_back: after, ok: after === value }));
    if (after !== value) process.exitCode = 1;
  } else { console.error("usage: audit | set FIELD VALUE"); process.exitCode = 2; }
} finally { await browser.close(); }
