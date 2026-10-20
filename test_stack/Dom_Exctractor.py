# ============================================================
# DOM / VISIBLE TEXT TOOLS
# test_stack/Dom_Exctractor.py
# ============================================================


def wait_for_page(page):
    """Page load hoyparyant thamba (dynamic pages sathi extra wait)."""
    try:
        page.wait_for_load_state("domcontentloaded", timeout=10000)
    except Exception as e:
        print("Load state wait:", repr(e), flush=True)

    page.wait_for_timeout(2000)


# ============================================================
# 1. VISIBLE TEXTS  ->  list[str]
# ============================================================

def extract_visible_texts(page) -> list[str]:

    return page.locator("body").evaluate("""
    () => {

        const walker = document.createTreeWalker(
            document.body,
            NodeFilter.SHOW_ELEMENT
        );

        const result = [];

        while (walker.nextNode()) {

            const el = walker.currentNode;

            const style = getComputedStyle(el);
            const rect = el.getBoundingClientRect();

            if (
                style.display === "none" ||
                style.visibility === "hidden" ||
                style.opacity === "0" ||
                rect.width <= 0 ||
                rect.height <= 0
            ) {
                continue;
            }

            const text = el.innerText?.trim();

            // fakt leaf elements
            if (text && el.children.length === 0) {
                result.push(text);
            }
        }

        return [...new Set(result)];
    }
    """)


# ============================================================
# 2. INPUT TEXT  ->  DOM ELEMENT (dict)  kinva None
# ============================================================

def find_dom_element_by_text(page, target_text: str):

    return page.evaluate("""
    (targetText) => {

        const walker = document.createTreeWalker(
            document.body,
            NodeFilter.SHOW_ELEMENT
        );

        while (walker.nextNode()) {

            const el = walker.currentNode;

            const style = getComputedStyle(el);
            const rect = el.getBoundingClientRect();

            if (
                style.display === "none" ||
                style.visibility === "hidden" ||
                style.opacity === "0" ||
                rect.width === 0 ||
                rect.height === 0
            ) {
                continue;
            }

            if (el.innerText?.trim() !== targetText) {
                continue;
            }

            // Interactive parent shodha
            let target = el;
            let current = el;

            while (current && current !== document.body) {

                const tag = current.tagName.toLowerCase();
                const role = current.getAttribute("role");

                if (
                    tag === "button" ||
                    tag === "a" ||
                    tag === "input" ||
                    tag === "textarea" ||
                    tag === "select" ||
                    ["button", "link", "menuitem", "tab",
                     "checkbox", "radio"].includes(role)
                ) {
                    target = current;
                    break;
                }

                current = current.parentElement;
            }

            const tag = target.tagName.toLowerCase();
            const role = target.getAttribute("role");

            let selector = tag;

            if (target.id) {
                selector = `#${CSS.escape(target.id)}`;
            }
            else if (role) {
                selector = `${tag}[role="${role}"]`;
            }

            return {
                type: tag,
                name:
                    target.getAttribute("aria-label") ||
                    target.getAttribute("title") ||
                    target.innerText?.trim() ||
                    null,
                role: role,
                text: target.innerText?.trim() || null,
                aria_label: target.getAttribute("aria-label"),
                placeholder: target.getAttribute("placeholder"),
                title: target.getAttribute("title"),
                selector: selector
            };
        }

        return null;
    }
    """, target_text)