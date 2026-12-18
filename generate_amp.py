from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from html import escape
from pathlib import Path

BRIDGE_DIR = Path("bridges")
OUTPUT_DIR = Path("public")
SITE_URL = "https://ConnectX-S.github.io/BridgeAtlas/"
AMP_CACHE_URL = (
    "https://ConnectX--S-github-io.cdn.ampproject.org/c/s/"
    "ConnectX-S.github.io/BridgeAtlas/amp/"
)
API_DIR = OUTPUT_DIR / "api"


def utc_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def category_name(path: Path) -> str:
    """Convert a filename into a stable API/category key."""
    name = path.stem.lower().strip()
    name = re.sub(r"[^a-z0-9]+", "-", name)
    key = name.strip("-") or "bridges"
    # bridges.json is reserved for the complete API payload.
    return "bridges-category" if key == "bridges" else key


def read_bridges() -> tuple[dict, list[str]]:
    categories = {}
    warnings = []

    if not BRIDGE_DIR.exists():
        warnings.append(f"Bridge directory not found: {BRIDGE_DIR}")
        return categories, warnings

    for file in sorted(BRIDGE_DIR.glob("*.txt")):
        try:
            lines = file.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError) as exc:
            warnings.append(f"Could not read {file}: {exc}")
            continue

        # Keep each non-empty line as one bridge entry.
        bridges = [line.strip() for line in lines if line.strip()]
        if not bridges:
            continue

        key = category_name(file)
        if key in categories:
            warnings.append(
                f"Duplicate category key '{key}' from {file.name}; "
                "merge or rename the source files."
            )
            continue

        categories[key] = {
            "name": file.stem,
            "count": len(bridges),
            "bridges": bridges,
        }

    return categories, warnings


def write_json_files(categories: dict, updated_at: str) -> None:
    API_DIR.mkdir(parents=True, exist_ok=True)

    payload = {
        "name": "Tor Bridge Directory",
        "updated_at": updated_at,
        "category_count": len(categories),
        "bridge_count": sum(item["count"] for item in categories.values()),
        "categories": categories,
    }

    (API_DIR / "bridges.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # Remove category payloads that were generated previously but no longer
    # have a corresponding source file. Keep the aggregate bridges.json.
    for old_file in API_DIR.glob("*.json"):
        if old_file.name != "bridges.json" and old_file.stem not in categories:
            old_file.unlink()

    for key, category in categories.items():
        category_payload = {
            "name": category["name"],
            "updated_at": updated_at,
            "count": category["count"],
            "bridges": category["bridges"],
        }
        (API_DIR / f"{key}.json").write_text(
            json.dumps(category_payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )


def render_sections(categories: dict, *, collapsible: bool) -> str:
    sections = []

    for key, category in categories.items():
        title = escape(category["name"])
        content = escape("\n".join(category["bridges"]))
        count = category["count"]

        if collapsible:
            sections.append(
                f"""
                <details class="category">
                    <summary>{title} <span>({count} bridges)</span></summary>
                    <pre>{content}</pre>
                </details>
                """
            )
        else:
            sections.append(
                f"""
                <section class="category">
                    <h2>{title} <small>({count} bridges)</small></h2>
                    <pre>{content}</pre>
                </section>
                """
            )

    return "\n".join(sections) or "<p>No bridge entries are currently available.</p>"


def page_head(title: str, canonical_url: str, *, amp: bool = False) -> str:
    if amp:
        return f"""<!doctype html>
<html ⚡ lang="en">
<head>
    <meta charset="utf-8">
    <title>{escape(title)}</title>
    <link rel="canonical" href="{escape(canonical_url, quote=True)}">
    <meta name="viewport" content="width=device-width,minimum-scale=1,initial-scale=1">
    <script async src="https://cdn.ampproject.org/v0.js"></script>
    <style amp-boilerplate>
        body{{-webkit-animation:-amp-start 8s steps(1,end) 0s 1 normal both;
        -moz-animation:-amp-start 8s steps(1,end) 0s 1 normal both;
        -ms-animation:-amp-start 8s steps(1,end) 0s 1 normal both;
        animation:-amp-start 8s steps(1,end) 0s 1 normal both}}
        @-webkit-keyframes -amp-start{{from{{visibility:hidden}}to{{visibility:visible}}}}
        @-moz-keyframes -amp-start{{from{{visibility:hidden}}to{{visibility:visible}}}}
        @-ms-keyframes -amp-start{{from{{visibility:hidden}}to{{visibility:visible}}}}
        @-o-keyframes -amp-start{{from{{visibility:hidden}}to{{visibility:visible}}}}
        @keyframes -amp-start{{from{{visibility:hidden}}to{{visibility:visible}}}}
    </style>
    <noscript><style amp-boilerplate>
        body{{-webkit-animation:none;-moz-animation:none;-ms-animation:none;animation:none}}
    </style></noscript>
    <style amp-custom>
        body {{ font-family: monospace; max-width: 1000px; margin: auto;
               padding: 20px; background: #111; color: #eee; }}
        h1, h2 {{ color: #8fbc8f; }}
        pre {{ white-space: pre-wrap; overflow-wrap: anywhere; background: #222;
               padding: 15px; border-radius: 6px; font-size: 13px; }}
        section {{ margin-bottom: 30px; }}
        small {{ color: #aaa; }}
    </style>
</head>"""
    return f"""<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <title>{escape(title)}</title>
    <link rel="canonical" href="{escape(canonical_url, quote=True)}">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <style>
        body {{ font-family: monospace; max-width: 1000px; margin: auto;
               padding: 20px; background: #111; color: #eee; }}
        h1, h2 {{ color: #8fbc8f; }}
        pre {{ white-space: pre-wrap; overflow-wrap: anywhere; background: #222;
               padding: 15px; border-radius: 6px; font-size: 13px; }}
        section {{ margin-bottom: 30px; }}
        small {{ color: #aaa; }}
        a {{ color: #8fbc8f; }}
    </style>
</head>"""


def generate_static_pages(categories: dict, updated_at: str) -> None:
    classic_dir = OUTPUT_DIR / "classic"
    amp_dir = OUTPUT_DIR / "amp"
    classic_dir.mkdir(parents=True, exist_ok=True)
    amp_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.fromisoformat(updated_at.replace("Z", "+00:00")).strftime(
        "%Y-%m-%d %H:%M UTC"
    )

    # Keep the original lightweight directory at /classic/.
    classic_html = f"""{page_head("Tor Bridge Directory", SITE_URL + "classic/")}
<body>
    <h1>Tor Bridge Directory</h1>
    <p>Last generated: {timestamp}</p>
    {render_sections(categories, collapsible=False)}
    <p><a href="../">All versions</a> · <a href="../api/bridges.json">JSON API</a></p>
</body>
</html>
"""
    (classic_dir / "index.html").write_text(classic_html, encoding="utf-8")

    # AMP version: static and intentionally contains no interactive JavaScript.
    amp_html = f"""{page_head("Tor Bridge Directory - AMP", SITE_URL + "classic/", amp=True)}
<body>
    <h1>Tor Bridge Directory</h1>
    <p>Last generated: {timestamp}</p>
    {render_sections(categories, collapsible=False)}
    <p><a href="../">All versions</a> · <a href="../api/bridges.json">JSON API</a></p>
</body>
</html>
"""
    (amp_dir / "index.html").write_text(amp_html, encoding="utf-8")


def generate_interactive_page(categories: dict, updated_at: str) -> None:
    interactive_dir = OUTPUT_DIR / "interactive"
    interactive_dir.mkdir(parents=True, exist_ok=True)

    # Embed the same generated data so the page remains usable without a second
    # network request. JSON is escaped to prevent a category containing "</script>"
    # from terminating the script element.
    data = {
        "updated_at": updated_at,
        "categories": categories,
    }
    embedded_json = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")

    html = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="canonical" href="https://samyar-sharafi.github.io/BridgeAtlas/interactive/">
<title>Tor Bridge Directory - Interactive</title>
<style>
:root { color-scheme: dark; font-family: system-ui, sans-serif; }
body { max-width: 1050px; margin: auto; padding: 24px; background: #111;
       color: #eee; }
h1, h2 { color: #8fbc8f; }
a { color: #8fbc8f; }
.toolbar { display: flex; flex-wrap: wrap; gap: 8px; margin: 18px 0; }
input, button { font: inherit; border: 1px solid #444; border-radius: 6px;
                padding: 9px 12px; background: #222; color: #eee; }
input { flex: 1 1 240px; }
button { cursor: pointer; }
button:hover { border-color: #8fbc8f; }
.category { margin: 12px 0; border: 1px solid #333; border-radius: 8px;
            background: #191919; }
summary { cursor: pointer; padding: 14px; color: #8fbc8f; }
.category-content { padding: 0 14px 14px; }
pre { white-space: pre-wrap; overflow-wrap: anywhere; background: #222;
      padding: 12px; border-radius: 6px; font-size: 13px; }
.category-actions { display: flex; gap: 8px; flex-wrap: wrap; }
.muted { color: #aaa; }
#status { min-height: 1.4em; color: #8fbc8f; }
</style>
</head>
<body>
<h1>Tor Bridge Directory</h1>
<p class="muted" id="updated"></p>
<div class="toolbar">
    <input id="search" type="search" placeholder="Search bridge lines or categories"
           aria-label="Search bridges">
    <button id="copy-all" type="button">Copy all bridges</button>
    <button id="expand-all" type="button">Expand all</button>
    <button id="collapse-all" type="button">Collapse all</button>
</div>
<p id="status" role="status" aria-live="polite"></p>
<div id="categories"></div>
<p class="muted">
    Browser-side TCP/obfs4/WebTunnel testing is not available in a normal web page.
    A bridge line appearing here does not mean that the bridge is reachable.
</p>
<p><a href="../">All versions</a> ·
   <a href="../classic/">Classic</a> ·
   <a href="{AMP_CACHE_URL}">AMP</a> ·
   <a href="../api/bridges.json">JSON API</a></p>

<script id="bridge-data" type="application/json">__BRIDGE_DATA__</script>
<script>
"use strict";

const data = JSON.parse(document.getElementById("bridge-data").textContent);
const container = document.getElementById("categories");
const search = document.getElementById("search");
const status = document.getElementById("status");
const categories = Object.entries(data.categories);

document.getElementById("updated").textContent =
    `Last generated: ${data.updated_at}`;

function allBridgeLines() {
    return categories.flatMap(([, category]) => category.bridges);
}

async function copyText(value) {
    try {
        await navigator.clipboard.writeText(value);
        status.textContent = "Copied to clipboard.";
    } catch (error) {
        status.textContent =
            "Clipboard access failed. Use HTTPS and allow clipboard permission.";
    }
}

function render() {
    const query = search.value.trim().toLowerCase();
    container.replaceChildren();

    for (const [key, category] of categories) {
        const matching = category.bridges.filter(line =>
            line.toLowerCase().includes(query)
        );
        const categoryMatches = category.name.toLowerCase().includes(query);

        if (query && !categoryMatches && matching.length === 0) continue;

        const visibleLines = categoryMatches && query
            ? category.bridges
            : matching;

        const details = document.createElement("details");
        details.className = "category";
        details.open = Boolean(query);

        const summary = document.createElement("summary");
        summary.textContent =
            `${category.name} (${visibleLines.length}/${category.count} bridges)`;

        const content = document.createElement("div");
        content.className = "category-content";

        const actions = document.createElement("div");
        actions.className = "category-actions";

        const copyButton = document.createElement("button");
        copyButton.type = "button";
        copyButton.textContent = "Copy visible";
        copyButton.addEventListener("click", () =>
            copyText(visibleLines.join("\n"))
        );

        const copyCategoryButton = document.createElement("button");
        copyCategoryButton.type = "button";
        copyCategoryButton.textContent = "Copy category";
        copyCategoryButton.addEventListener("click", () =>
            copyText(category.bridges.join("\n"))
        );

        const pre = document.createElement("pre");
        pre.textContent = visibleLines.join("\n") || "No matching bridges.";

        actions.append(copyButton, copyCategoryButton);
        content.append(actions, pre);
        details.append(summary, content);
        container.append(details);
    }

    if (!container.childElementCount) {
        container.textContent = "No matching bridges.";
    }
}

search.addEventListener("input", render);
document.getElementById("copy-all").addEventListener("click", () =>
    copyText(allBridgeLines().join("\n"))
);
document.getElementById("expand-all").addEventListener("click", () =>
    container.querySelectorAll("details").forEach(item => item.open = true)
);
document.getElementById("collapse-all").addEventListener("click", () =>
    container.querySelectorAll("details").forEach(item => item.open = false)
);

render();
</script>
</body>
</html>
"""
    html = html.replace("__BRIDGE_DATA__", embedded_json)
    (interactive_dir / "index.html").write_text(html, encoding="utf-8")


def generate_landing_page(updated_at: str, categories: dict) -> None:
    bridge_count = sum(item["count"] for item in categories.values())
    html = f"""<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <link rel="canonical" href="{SITE_URL}">
    <title>Tor Bridge Directory</title>
    <style>
        body {{ max-width: 760px; margin: 60px auto; padding: 20px;
               background: #111; color: #eee; font: 16px system-ui, sans-serif; }}
        h1, a {{ color: #8fbc8f; }}
        li {{ margin: 14px 0; }}
        code {{ color: #ccc; }}
    </style>
</head>
<body>
    <h1>Tor Bridge Directory</h1>
    <p>{bridge_count} bridges across {len(categories)} categories.</p>
    <p>Last generated: {escape(updated_at)}</p>
    <ul>
        <li><a href="https://ConnectX--S-github-io.cdn.ampproject.org/c/s/ConnectX-S.github.io/BridgeAtlas/amp/">AMP directory</a> - lightweight static page</li>
        <li><a href="classic/">Classic directory</a> - minimal static page</li>
        <li><a href="interactive/">Interactive directory</a> - search, collapse and copy</li>
        <li><a href="api/bridges.json">JSON API</a> - all bridge data</li>
    </ul>
</body>
</html>
"""
    (OUTPUT_DIR / "index.html").write_text(html, encoding="utf-8")


def generate_deployment() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    updated_at = utc_timestamp()
    categories, warnings = read_bridges()

    if not categories:
        raise RuntimeError(
            "No bridge entries were loaded; refusing to generate an empty deployment."
        )

    for warning in warnings:
        print(f"WARNING: {warning}")

    write_json_files(categories, updated_at)
    generate_static_pages(categories, updated_at)
    generate_interactive_page(categories, updated_at)
    generate_landing_page(updated_at, categories)

    bridge_count = sum(item["count"] for item in categories.values())
    generated_files = [
        OUTPUT_DIR / "index.html",
        OUTPUT_DIR / "amp" / "index.html",
        OUTPUT_DIR / "classic" / "index.html",
        OUTPUT_DIR / "interactive" / "index.html",
        API_DIR / "bridges.json",
        *sorted(path for path in API_DIR.glob("*.json") if path.name != "bridges.json"),
    ]

    print(f"Generated deployment in: {OUTPUT_DIR}")
    print(f"Categories: {len(categories)}")
    print(f"Bridges: {bridge_count}")
    print(f"Updated at: {updated_at}")
    print("Generated files:")
    for path in generated_files:
        if path.exists():
            print(f"  {path} ({path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    generate_deployment()
