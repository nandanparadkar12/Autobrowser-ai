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
# 1. LEAF TEXTS (fakt disnara text)  ->  list[str]
# ============================================================

def extract_leaf_texts(page) -> list[str]:

    return page.locator("body").evaluate("""
    () => {
        const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT);
        const result = [];

        while (walker.nextNode()) {
            const el = walker.currentNode;
            const style = getComputedStyle(el);
            const rect = el.getBoundingClientRect();

            if (style.display === "none" || style.visibility === "hidden" ||
                style.opacity === "0" || rect.width <= 0 || rect.height <= 0) {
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
# 2. BUTTONS / LINKS / INPUT FIELDS  ->  list[dict]
# ============================================================

SCAN_JS = """
() => {
  const q = 'a[href], button, input:not([type=hidden]), textarea, select, ' +
    '[contenteditable="true"], [role=button], [role=link], [role=textbox], ' +
    '[role=combobox], [role=searchbox], [role=menuitem], [role=tab]';
  const fieldQ = 'input:not([type=button]):not([type=submit]):not([type=checkbox]):not([type=radio]), ' +
    'textarea, [contenteditable="true"], [role=textbox], [role=combobox], [role=searchbox]';
  const out = [];
  window.__agentN = window.__agentN || 0;

  for (const el of document.querySelectorAll(q)) {
    if (!el.getClientRects().length || getComputedStyle(el).visibility === 'hidden') continue;

    const field = el.matches(fieldQ);
    const ph = el.getAttribute('placeholder') || el.getAttribute('data-placeholder') ||
      el.querySelector('[data-placeholder]')?.getAttribute('data-placeholder');
    let name = (el.getAttribute('aria-label') || el.labels?.[0]?.innerText || ph ||
      el.getAttribute('title') || (field ? el.getAttribute('name') : el.innerText || el.value) || '')
      .trim().slice(0, 80);
    // nav nasla tari input field sodu naka
    if (!name && field) name = el.id || 'unnamed input';
    if (!name) continue;

    if (!el.dataset.agentId) el.dataset.agentId = ++window.__agentN;
    out.push({type: field ? 'input' : 'button',
              role: el.getAttribute('role') || (field ? 'textbox' : el.tagName === 'A' ? 'link' : 'button'),
              text: field ? null : name, aria_label: name, placeholder: ph || null,
              title: null, name: null,
              selector: `[data-agent-id="${el.dataset.agentId}"]`});
  }
  return out;
}
"""


def scan_page(page) -> list[dict]:
    items, last = [], -1
    for _ in range(10):                  # elements sthir hoiparyant thamba
        items = page.evaluate(SCAN_JS)
        if items and len(items) == last:
            break
        last = len(items)
        page.wait_for_timeout(700)
    return items


# ============================================================
# 3. PLANNER SATHI HINTS  ->  list[str]
# ============================================================

def extract_page_hints(page) -> list[str]:
    items = scan_page(page)
    lines = [f"{e['aria_label']} ({'text field' if e['type'] == 'input' else e['role']})"
             for e in items]
    names = {e["aria_label"] for e in items}
    texts = [t for t in extract_leaf_texts(page) if t not in names]
    print(f"NEW SCAN: {len(items)} elements", flush=True)
    return list(dict.fromkeys(lines)) + texts


def extract_visible_texts(page) -> list[str]:
    """Juna naav: baaki code na badalta navin scan vaprto."""
    return extract_page_hints(page)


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