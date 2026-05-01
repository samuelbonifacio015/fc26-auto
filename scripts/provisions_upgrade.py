#!/usr/bin/env python3
"""
provisions_upgrade.py
FC26 Provisions Upgrade SBC — selects 3 players rated 85-87.

Requirements:
    pip install playwright
    playwright install chromium

Usage:
    python provisions_upgrade.py
    (browser opens; log in if needed; script runs the SBC flow)
"""

from playwright.sync_api import sync_playwright, Page

UT_URL = "https://www.ea.com/ea-sports-fc/ultimate-team/web-app/"
TARGET_COUNT = 3
PROFILE_DIR = "./browser-profile"   # reuse login session between runs


# ── JavaScript helpers ────────────────────────────────────────────────────────

# Find all <li> elements that contain a player card rated 85, 86, or 87.
# Returns [{liIndex, rating}].
_JS_FIND_CANDIDATES = """
() => {
    const TARGET = new Set(['85', '86', '87']);
    const results = [];
    const allLis = document.querySelectorAll('li');

    allLis.forEach((li, idx) => {
        const walker = document.createTreeWalker(li, NodeFilter.SHOW_TEXT);
        let node;
        while ((node = walker.nextNode())) {
            const text = node.textContent.trim();
            if (!TARGET.has(text)) continue;
            // Must be a leaf element (the dedicated rating div contains only the number)
            if (node.parentElement && node.parentElement.childElementCount === 0) {
                results.push({ liIndex: idx, rating: parseInt(text, 10) });
                break;
            }
        }
    });
    return results;
}
"""

# Click the first child of <li> at the given index.
_JS_CLICK_LI = """
(liIndex) => {
    const li = document.querySelectorAll('li')[liIndex];
    if (!li) return false;
    (li.firstElementChild || li).click();
    return true;
}
"""

# Deselect a card from the position-slot bar at the top by matching rating text.
# Only scans the first 25 <li> elements (those are position slots).
_JS_DESELECT_SLOT = """
(rating) => {
    const ratingStr = String(rating);
    const allLis = document.querySelectorAll('li');
    for (let i = 0; i < Math.min(25, allLis.length); i++) {
        const li = allLis[i];
        const walker = document.createTreeWalker(li, NodeFilter.SHOW_TEXT);
        let node;
        while ((node = walker.nextNode())) {
            if (node.textContent.trim() === ratingStr) {
                (li.firstElementChild || li).click();
                return true;
            }
        }
    }
    return false;
}
"""


# ── Main flow ─────────────────────────────────────────────────────────────────

def main():
    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=PROFILE_DIR,
            headless=False,
            slow_mo=200,
            viewport={"width": 1366, "height": 768},
        )
        page = context.new_page()
        page.goto(UT_URL)
        page.wait_for_timeout(4000)

        navigate_to_add_multiple(page)
        select_players(page)

        # Confirm selection → returns to SBC builder view
        page.keyboard.press("s")
        page.wait_for_timeout(2000)

        print("\n[✓] 3 players added. Submit the SBC squad from the builder view.")
        input("Press Enter to close browser...")
        context.close()


def navigate_to_add_multiple(page: Page):
    """SBC → Favourites → Provisions Upgrade → Add Multiple Players."""
    page.locator("nav").get_by_text("SBC").click()
    page.wait_for_timeout(1500)

    page.get_by_role("button", name="Favourites").click()
    page.wait_for_timeout(1000)

    page.get_by_text("Provisions Upgrade").click()
    page.wait_for_timeout(1500)

    page.get_by_text("Add Multiple Players").click()
    page.wait_for_timeout(2000)


def _ineligible_visible(page: Page) -> bool:
    try:
        return page.locator("text=Ineligible Squad").is_visible(timeout=900)
    except Exception:
        return False


def select_players(page: Page):
    """
    Select exactly TARGET_COUNT players rated 85-87.
    Skips Loan/Concept cards automatically (Ineligible Squad dialog).
    """
    selected = 0
    skipped: set[int] = set()

    while selected < TARGET_COUNT:
        candidates: list[dict] = page.evaluate(_JS_FIND_CANDIDATES)
        candidates = [c for c in candidates if c["liIndex"] not in skipped]

        if not candidates:
            print(f"[!] No more 85-87 candidates. Selected {selected}/{TARGET_COUNT}.")
            break

        target = candidates[0]
        idx = target["liIndex"]
        rating = target["rating"]

        print(f"[>] Trying rating {rating} (li #{idx})...")
        page.evaluate(_JS_CLICK_LI, idx)
        page.wait_for_timeout(800)

        if _ineligible_visible(page):
            print(f"    Loan/Concept — skipping")
            page.get_by_role("button", name="Ok").click()
            page.wait_for_timeout(500)
            page.evaluate(_JS_DESELECT_SLOT, rating)
            page.wait_for_timeout(500)
            skipped.add(idx)
        else:
            selected += 1
            skipped.add(idx)
            print(f"    [+] {selected}/{TARGET_COUNT} selected (rating {rating})")


if __name__ == "__main__":
    main()
