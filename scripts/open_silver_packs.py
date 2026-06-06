#!/usr/bin/env python3
"""
Open silver packs from FC26 Store and quick sell all contents.

Usage:
    py scripts/open_silver_packs.py

The script reuses ./browser-profile for login state. If EA asks for login,
complete it in the opened browser and press Enter in the terminal.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.sync_api import Page

try:
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
except ModuleNotFoundError:
    class PlaywrightTimeoutError(Exception):
        pass


UT_URL = "https://www.ea.com/ea-sports-fc/ultimate-team/web-app/"
PROFILE_DIR = "./browser-profile"
SCREENSHOT_DIR = Path(".playwright-mcp")
MAX_PACKS = 50


_JS_FIND_SILVER_PACKS = """
() => {
    const visible = (el) => {
        const rect = el.getBoundingClientRect();
        return rect.width > 0 && rect.height > 0;
    };
    const packTitle = (text) => {
        const lines = text.split("\\n").map((line) => line.trim()).filter(Boolean);
        return lines.find((line) => /silver/i.test(line) && /pack|players/i.test(line)) || "";
    };
    const packCount = (text) => {
        const lines = text.split("\\n").map((line) => line.trim()).filter(Boolean);
        const titleIndex = lines.findIndex((line) => /silver/i.test(line) && /pack|players/i.test(line));
        if (titleIndex < 0) return null;
        const count = lines[titleIndex + 1];
        return /^\\d+$/.test(count || "") ? parseInt(count, 10) : null;
    };
    const tileForOpenButton = (button) => {
        let node = button;
        for (let depth = 0; node && depth < 8; depth += 1, node = node.parentElement) {
            const text = node.innerText || "";
            if (/\\bOpen\\b/i.test(text) && /silver/i.test(text)) return node;
        }
        return null;
    };

    const buttons = Array.from(document.querySelectorAll("button"))
        .filter((button) => visible(button) && /^Open$/i.test((button.innerText || "").trim()));
    const seen = new Set();
    const packs = [];

    for (const button of buttons) {
        const tile = tileForOpenButton(button);
        if (!tile || seen.has(tile)) continue;
        seen.add(tile);
        const text = tile.innerText || "";
        const title = packTitle(text);
        if (!title) continue;
        const rect = tile.getBoundingClientRect();
        packs.push({
            title,
            count: packCount(text),
            text,
            x: rect.x,
            y: rect.y,
        });
    }

    return packs.sort((a, b) => a.y - b.y || a.x - b.x);
}
"""


_JS_CLICK_FIRST_SILVER_PACK_OPEN = """
() => {
    const visible = (el) => {
        const rect = el.getBoundingClientRect();
        return rect.width > 0 && rect.height > 0;
    };
    const tileForOpenButton = (button) => {
        let node = button;
        for (let depth = 0; node && depth < 8; depth += 1, node = node.parentElement) {
            const text = node.innerText || "";
            if (/\\bOpen\\b/i.test(text) && /silver/i.test(text)) return node;
        }
        return null;
    };
    const candidates = Array.from(document.querySelectorAll("button"))
        .filter((button) => visible(button) && /^Open$/i.test((button.innerText || "").trim()))
        .map((button) => ({ button, tile: tileForOpenButton(button) }))
        .filter((entry) => entry.tile)
        .sort((a, b) => {
            const ar = a.tile.getBoundingClientRect();
            const br = b.tile.getBoundingClientRect();
            return ar.y - br.y || ar.x - br.x;
        });

    if (!candidates.length) return null;
    const tileText = candidates[0].tile.innerText || "";
    candidates[0].button.click();
    return tileText;
}
"""


_JS_CLICK_QUICK_SELL = """
() => {
    const visible = (el) => {
        const rect = el.getBoundingClientRect();
        return rect.width > 0 && rect.height > 0;
    };
    const buttons = Array.from(document.querySelectorAll("button"))
        .filter((button) => visible(button) && /Quick Sell/i.test(button.innerText || ""))
        .sort((a, b) => {
            const ar = a.getBoundingClientRect();
            const br = b.getBoundingClientRect();
            return br.width - ar.width || ar.y - br.y;
        });
    if (!buttons.length) return null;
    const text = buttons[0].innerText || "";
    buttons[0].click();
    return text;
}
"""


_JS_CLICK_TOP_OPEN_BUTTON = """
() => {
    const visible = (el) => {
        const rect = el.getBoundingClientRect();
        return rect.width > 0 && rect.height > 0;
    };
    const buttons = Array.from(document.querySelectorAll("button"))
        .filter((button) => visible(button) && /^Open$/i.test((button.innerText || "").trim()))
        .sort((a, b) => {
            const ar = a.getBoundingClientRect();
            const br = b.getBoundingClientRect();
            return ar.y - br.y || ar.x - br.x;
        });
    if (!buttons.length) return false;
    buttons[0].click();
    return true;
}
"""


_JS_TOP_OPEN_BUTTON_CENTER = """
() => {
    const visible = (el) => {
        const rect = el.getBoundingClientRect();
        return rect.width > 0 && rect.height > 0;
    };
    const buttons = Array.from(document.querySelectorAll("button"))
        .filter((button) => visible(button) && /^Open$/i.test((button.innerText || "").trim()))
        .sort((a, b) => {
            const ar = a.getBoundingClientRect();
            const br = b.getBoundingClientRect();
            return ar.y - br.y || ar.x - br.x;
        });
    if (!buttons.length) return null;
    const rect = buttons[0].getBoundingClientRect();
    return { x: rect.x + rect.width / 2, y: rect.y + rect.height / 2 };
}
"""


def is_silver_pack_title(title: str) -> bool:
    return "silver" in title.casefold()


def parse_pack_count(tile_text: str) -> int | None:
    lines = [line.strip() for line in tile_text.splitlines() if line.strip()]
    title_index = next(
        (index for index, line in enumerate(lines) if is_silver_pack_title(line) and ("pack" in line.casefold() or "players" in line.casefold())),
        -1,
    )
    if title_index < 0 or title_index + 1 >= len(lines):
        return None
    line = lines[title_index + 1]
    return int(line) if line.isdigit() else None


def screenshot(page: "Page", name: str) -> None:
    SCREENSHOT_DIR.mkdir(exist_ok=True)
    page.screenshot(path=str(SCREENSHOT_DIR / name), full_page=False)


def wait_for_app_or_login(page: "Page") -> None:
    page.goto(UT_URL)
    page.wait_for_timeout(5000)
    if page.get_by_role("button", name="Login").is_visible(timeout=2000):
        page.get_by_role("button", name="Login").click()
        print("[!] Complete EA login in the browser. Waiting for the Web App to load...")

    for _ in range(90):
        body = page.locator("body").inner_text(timeout=3000)
        if "Home" in body and "Store" in body and "Login" not in body:
            page.wait_for_timeout(3000)
            return
        page.wait_for_timeout(3000)

    raise RuntimeError("Timed out waiting for EA login / Web App home screen")


def click_left_nav(page: "Page", label: str, css_class: str) -> None:
    locator = page.locator(f"button.ut-tab-bar-item.{css_class}")
    if locator.count() == 1:
        locator.click()
    else:
        page.get_by_role("button", name=label).click()
    page.wait_for_timeout(1500)


def navigate_to_packs(page: "Page") -> None:
    click_left_nav(page, "Store", "icon-store")
    packs_tile = page.locator(".packs-tile")
    if packs_tile.count() == 1 and packs_tile.is_visible():
        packs_tile.click()
    else:
        page.get_by_text("Packs", exact=True).click()
    page.wait_for_timeout(2500)


def open_first_silver_pack(page: "Page") -> str | None:
    packs = page.evaluate(_JS_FIND_SILVER_PACKS)
    if not packs:
        return None
    print(f"[+] Next silver pack: {packs[0]['title']} ({packs[0].get('count') or '?'} left)")
    opened_text = page.evaluate(_JS_CLICK_FIRST_SILVER_PACK_OPEN)
    page.wait_for_timeout(2500)

    if page.locator("button").filter(has_text="Quick Sell").count() == 0:
        center = page.evaluate(_JS_TOP_OPEN_BUTTON_CENTER)
        if center:
            page.mouse.click(center["x"], center["y"])
            page.wait_for_timeout(6500)
    else:
        page.wait_for_timeout(4000)
    return opened_text


def quick_sell_opened_pack(page: "Page") -> str:
    quick_sell_text = page.evaluate(_JS_CLICK_QUICK_SELL)
    if not quick_sell_text:
        raise RuntimeError("Could not find a visible Quick Sell button")
    page.wait_for_timeout(1200)
    page.keyboard.press("Digit1")
    page.wait_for_timeout(4000)
    return quick_sell_text


def open_and_quick_sell_silver_packs(page: "Page") -> int:
    opened = 0
    while opened < MAX_PACKS:
        opened_text = open_first_silver_pack(page)
        if not opened_text:
            print("[+] No more visible silver packs.")
            return opened

        screenshot(page, f"silver-pack-opened-{opened + 1:02d}.png")
        quick_sell_text = quick_sell_opened_pack(page)
        opened += 1
        print(f"[+] Pack {opened}: {quick_sell_text.replace(chr(10), ' ')}")

        navigate_to_packs(page)

    raise RuntimeError(f"Stopped after MAX_PACKS={MAX_PACKS}; check whether packs are looping")


def main() -> None:
    try:
        from playwright.sync_api import sync_playwright
    except ModuleNotFoundError as exc:
        raise SystemExit(
            "Python Playwright is not installed. Run: py -m pip install playwright && py -m playwright install chromium"
        ) from exc

    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=PROFILE_DIR,
            headless=False,
            slow_mo=75,
            viewport={"width": 1366, "height": 768},
        )
        page = context.pages[0] if context.pages else context.new_page()
        try:
            wait_for_app_or_login(page)
            navigate_to_packs(page)
            opened = open_and_quick_sell_silver_packs(page)
            print(f"[OK] Opened and quick sold {opened} silver pack(s).")
        except (RuntimeError, PlaywrightTimeoutError) as exc:
            screenshot(page, "open-silver-packs-error.png")
            print(f"[!] Stopped: {exc}")
            raise
        finally:
            context.close()


if __name__ == "__main__":
    main()
