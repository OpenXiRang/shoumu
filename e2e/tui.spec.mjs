import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { expect, test } from "@playwright/test";
import { PlaywrightAgent } from "@midscene/web/playwright";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, "..");
const CACHE_DIR = path.join(HERE, "cache");
const ORIGIN = "http://moonstack.local";

function exportBudgetHtml(outPath) {
  try {
    execFileSync("ran", ["tui", "soc-mcu", "--html", outPath], {
      cwd: ROOT,
      stdio: "inherit",
    });
  } catch {
    execFileSync("uv", ["run", "ran", "tui", "soc-mcu", "--html", outPath], {
      cwd: ROOT,
      stdio: "inherit",
    });
  }
}

test("black-box user explores ran tui budget workbench", async ({ page }) => {
  fs.mkdirSync(CACHE_DIR, { recursive: true });
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "xirang_tui_e2e_"));
  const htmlPath = path.join(tmpDir, "index.html");
  try {
    exportBudgetHtml(htmlPath);
    const htmlBody = fs.readFileSync(htmlPath);

    await page.route(`${ORIGIN}/**`, async (route) => {
      const u = new URL(route.request().url());
      if (u.pathname === "/" || u.pathname === "/index.html") {
        await route.fulfill({
          status: 200,
          contentType: "text/html; charset=utf-8",
          body: htmlBody,
        });
        return;
      }
      await route.fulfill({ status: 404, body: "Not found" });
    });

    const errors = [];
    page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
    page.on("console", (m) => {
      if (m.type() === "error") errors.push(`console.error: ${m.text()}`);
    });

    await page.goto(`${ORIGIN}/index.html`);
    await page.waitForLoadState("networkidle");

    const hasKey = Boolean(process.env.MIDSCENE_MODEL_API_KEY);
    const agent = new PlaywrightAgent(page, {
      cache: {
        id: "xirang-budget-tui",
        cacheDir: CACHE_DIR,
        strategy: hasKey ? "read-write" : "read-only",
      },
      generateReport: false,
      autoPrintReportMsg: false,
    });

    if (hasKey) {
      await agent.aiAssert(
        "The XiRang Budget workbench displays theme buttons (System, Light, Dark, Auto), a language toggle button (中文 / EN), and a table for soc-mcu listing all four targets pdkics55, pdksky130, pdkihp130, and fpgatarget with Area, Power, Fmax, and Pads columns"
      );
    } else {
      await expect(page.getByText("XiRang Budget")).toBeVisible();
      await expect(page.getByText("pdkics55")).toBeVisible();
      await expect(page.getByText("fpgatarget")).toBeVisible();
    }

    await agent.aiTap('the "Dark" button');
    await page.waitForTimeout(250);
    if (hasKey) {
      await agent.aiAssert(
        "The workbench switched to a dark background theme and the Dark button is highlighted as active"
      );
    } else {
      await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
    }

    await agent.aiTap('the "中文 / EN" button');
    await page.waitForTimeout(250);
    if (hasKey) {
      await agent.aiAssert(
        "The interface switched to Chinese showing title 息壤预算台 and table headers 目标, 面积, 功耗, 主频, 焊盘"
      );
    } else {
      await expect(page.getByText("息壤预算台")).toBeVisible();
      await expect(page.getByText("焊盘")).toBeVisible();
    }

    await agent.aiTap('the "Light" button');
    await page.waitForTimeout(250);
    if (hasKey) {
      await agent.aiAssert(
        "The workbench switched to a light background theme while keeping the Chinese title 息壤预算台 and table visible"
      );
    } else {
      await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
      await expect(page.getByText("息壤预算台")).toBeVisible();
    }

    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(250);
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth
    );
    expect(overflow).toBe(false);
    if (hasKey) {
      await agent.aiAssert(
        "On a narrow 390px mobile screen, the header controls and soc-mcu budget table remain cleanly legible with no clipped or overlapping text"
      );
    }

    // Interactive budget recalculation check: toggling instance checkbox updates pad/area row
    const beforeTxt = await page.locator("#budgetRows").innerText();
    await page.locator('input[type="checkbox"]').first().click();
    await page.waitForTimeout(150);
    const afterTxt = await page.locator("#budgetRows").innerText();
    expect(afterTxt).not.toEqual(beforeTxt);
    expect(errors).toEqual([]);
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});
