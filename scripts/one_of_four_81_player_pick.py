#!/usr/bin/env python3
"""
Automate the FC26 "1 of 4 81+ Player Pick" SBC flow.

Usage:
    python scripts/one_of_four_81_player_pick.py

The script reuses ./browser-profile for login state. If EA asks for login,
complete it in the opened browser and press Enter in the terminal.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from playwright.sync_api import Page

try:
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
except ModuleNotFoundError:
    class PlaywrightTimeoutError(Exception):
        pass


UT_URL = "https://www.ea.com/ea-sports-fc/ultimate-team/web-app/"
PROFILE_DIR = "./browser-profile"
TARGET_SBC = "1 of 4 81+ Player Pick"
MAX_SQUAD_RATING = 82
EXPECTED_SQUAD_SIZE = 5
SCREENSHOT_DIR = Path(".playwright-mcp")


class PickCandidate(TypedDict):
    name: str
    rating: int


_JS_EXTRACT_SQUAD_RATINGS = """
() => {
    const root =
        document.querySelector(".ut-squad-pitch-view") ||
        document.querySelector(".ut-sbc-squad-view") ||
        document;
    const results = [];
    const seen = new Set();
    const nodes = root.querySelectorAll("li, .ut-squad-slot-view, .player, .ut-item-view");

    for (const node of nodes) {
        const rect = node.getBoundingClientRect();
        if (!rect.width || !rect.height) continue;

        const walker = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
        let textNode;
        while ((textNode = walker.nextNode())) {
            const text = textNode.textContent.trim();
            if (!/^\\d{2}$/.test(text)) continue;
            const rating = parseInt(text, 10);
            if (rating < 40 || rating > 99) continue;
            const key = `${Math.round(rect.x)}:${Math.round(rect.y)}:${rating}`;
            if (seen.has(key)) continue;
            seen.add(key);
            results.push({ rating, x: rect.x, y: rect.y });
            break;
        }
    }

    return results
        .sort((a, b) => a.y - b.y || a.x - b.x)
        .slice(0, 11)
        .map((entry) => entry.rating);
}
"""


_JS_EXTRACT_PICK_CANDIDATES = """
() => {
    const cards = Array.from(document.querySelectorAll(".ut-companion-carousel-item-view"))
        .filter((card) => {
            const rect = card.getBoundingClientRect();
            return rect.width > 0 && rect.height > 0;
        });

    return cards.map((card, index) => {
        const name =
            card.querySelector(".name")?.textContent?.trim() ||
            card.querySelector(".main-view")?.textContent?.trim() ||
            "";
        const ratingText = Array.from(card.querySelectorAll("*"))
            .map((el) => el.textContent.trim())
            .find((text) => /^\\d{2}$/.test(text));
        return {
            index,
            name,
            rating: ratingText ? parseInt(ratingText, 10) : 0,
        };
    }).filter((card) => card.name && card.rating);
}
"""


def validate_squad_ratings(ratings: list[int]) -> None:
    if len(ratings) != EXPECTED_SQUAD_SIZE:
        raise ValueError(f"Expected {EXPECTED_SQUAD_SIZE} squad players, found {len(ratings)}: {ratings}")
    too_high = [rating for rating in ratings if rating > MAX_SQUAD_RATING]
    if too_high:
        raise ValueError(f"Smart Builder selected player(s) above 82: {too_high}")


def choose_best_pick(candidates: list[PickCandidate]) -> PickCandidate:
    if not candidates:
        raise ValueError("No pick candidates found")
    return max(candidates, key=lambda candidate: candidate["rating"])


def screenshot(page: Page, name: str) -> None:
    SCREENSHOT_DIR.mkdir(exist_ok=True)
    page.screenshot(path=str(SCREENSHOT_DIR / name), full_page=False)


def wait_for_app_or_login(page: Page) -> None:
    page.goto(UT_URL)
    page.wait_for_timeout(5000)
    if page.get_by_role("button", name="Login").is_visible(timeout=2000):
        page.get_by_role("button", name="Login").click()
        print("[!] Complete EA login in the browser, then press Enter here.")
        input()
    page.wait_for_timeout(3000)


def click_left_nav(page: Page, label: str, css_class: str) -> None:
    locator = page.locator(f"button.ut-tab-bar-item.{css_class}")
    if locator.count() == 1:
        locator.click()
    else:
        page.get_by_role("button", name=label).click()
    page.wait_for_timeout(1500)


def navigate_to_sbc(page: Page) -> None:
    click_left_nav(page, "SBC", "icon-sbc")
    fav = page.get_by_role("button", name="Favourites")
    if fav.count() == 1:
        fav.click()
        page.wait_for_timeout(800)

    target = page.get_by_text(TARGET_SBC, exact=True)
    if target.count() != 1:
        raise RuntimeError(f"Could not find favourite SBC: {TARGET_SBC}")
    target.scroll_into_view_if_needed()
    target.click()
    page.wait_for_timeout(2000)


def build_and_submit_sbc(page: Page) -> None:
    page.get_by_text("Smart Builder", exact=True).click()
    page.wait_for_timeout(3500)

    ratings = page.evaluate(_JS_EXTRACT_SQUAD_RATINGS)
    validate_squad_ratings(ratings)
    print(f"[+] Smart Builder squad ratings: {ratings}")
    screenshot(page, "one-of-four-81-smart-builder.png")

    page.keyboard.press("s")
    page.wait_for_timeout(2500)
    for label in ("Submit", "Ok", "Yes", "Confirm"):
        button = page.get_by_role("button", name=label)
        if button.count() == 1 and button.is_visible():
            button.click()
            page.wait_for_timeout(2500)
            break
    print("[+] SBC submitted")


def open_item_pick(page: Page) -> None:
    click_left_nav(page, "Store", "icon-store")
    tile = page.locator(".ut-unassigned-tile-view")
    if tile.count() != 1 or not tile.is_visible():
        raise RuntimeError("No unassigned item tile found")
    tile.click()
    page.wait_for_timeout(1800)

    if "Item Pick" not in page.locator("body").inner_text():
        raise RuntimeError("Unassigned does not contain an Item Pick")
    page.keyboard.press("o")
    page.wait_for_timeout(4000)


def select_best_pick(page: Page) -> PickCandidate:
    candidates = page.evaluate(_JS_EXTRACT_PICK_CANDIDATES)
    best = choose_best_pick(candidates)
    print(f"[+] Pick candidates: {candidates}")
    print(f"[+] Selecting highest rating: {best['name']} {best['rating']}")
    screenshot(page, "one-of-four-81-pick-candidates.png")

    card = page.locator(".ut-companion-carousel-item-view").filter(has_text=best["name"])
    if card.count() != 1:
        raise RuntimeError(f"Could not uniquely target pick card: {best}")
    card.click()
    page.wait_for_timeout(600)
    page.get_by_role("button", name="Select").click()
    page.wait_for_timeout(1800)

    continue_button = page.get_by_role("button", name="Continue")
    if continue_button.count() == 1 and continue_button.is_visible():
        continue_button.click()
        page.wait_for_timeout(1800)

    confirm = page.get_by_role("button", name="Confirm")
    if confirm.count() == 1 and confirm.is_visible():
        confirm.click()
        page.wait_for_timeout(2500)

    return best


def send_selected_item_to_club(page: Page) -> None:
    send = page.get_by_role("button", name="Send to My Club")
    if send.count() == 1 and send.is_visible():
        send.click()
        page.wait_for_timeout(2500)
    screenshot(page, "one-of-four-81-complete.png")

    text = page.locator("body").inner_text()
    if "You have no unassigned items." not in text:
        raise RuntimeError("Finished pick, but unassigned items may still remain")


def main() -> None:
    try:
        from playwright.sync_api import sync_playwright
    except ModuleNotFoundError as exc:
        raise SystemExit(
            "Python Playwright is not installed. Run: python -m pip install playwright && python -m playwright install chromium"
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
            navigate_to_sbc(page)
            build_and_submit_sbc(page)
            open_item_pick(page)
            best = select_best_pick(page)
            send_selected_item_to_club(page)
            print(f"[OK] Completed {TARGET_SBC}; kept {best['name']} {best['rating']}.")
        except (RuntimeError, PlaywrightTimeoutError, ValueError) as exc:
            screenshot(page, "one-of-four-81-error.png")
            print(f"[!] Stopped: {exc}")
            raise
        finally:
            context.close()


if __name__ == "__main__":
    main()
