
from pathlib import Path
from html import escape
from datetime import datetime, timezone

BRIDGE_DIR = Path("bridges")
OUTPUT_DIR = Path("public")
OUTPUT_FILE = OUTPUT_DIR / "index.html"

def generate_amp():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    bridge_files = sorted(BRIDGE_DIR.glob("*.txt"))

    sections = []

    for file in bridge_files:
        content = file.read_text(encoding="utf-8").strip()

        if not content:
            continue

        sections.append(f"""
        <section>
            <h2>{escape(file.stem)}</h2>
            <pre>{escape(content)}</pre>
        </section>
        """)

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y-%m-%d %H:%M UTC"
    )

    html = f"""<!doctype html>
<html ⚡ lang="en">
<head>
    <meta charset="utf-8">
    <title>Tor Bridge Directory</title>
    <link rel="canonical" href="https://samyar-sharafi.github.io/AMP-Cache-tor-bridges/">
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
    <noscript>
        <style amp-boilerplate>
            body{{-webkit-animation:none;-moz-animation:none;
            -ms-animation:none;animation:none}}
        </style>
    </noscript>

    <style amp-custom>
        body {{
            font-family: monospace;
            max-width: 1000px;
            margin: auto;
            padding: 20px;
            background: #111;
            color: #eee;
        }}

        h1, h2 {{
            color: #8fbc8f;
        }}

        pre {{
            white-space: pre-wrap;
            overflow-wrap: anywhere;
            background: #222;
            padding: 15px;
            border-radius: 6px;
            font-size: 13px;
        }}

        section {{
            margin-bottom: 30px;
        }}
    </style>
</head>

<body>
    <h1>Tor Bridge Directory</h1>
    <p>Last generated: {timestamp}</p>

    {''.join(sections)}

</body>
</html>
"""

    OUTPUT_FILE.write_text(html, encoding="utf-8")

    print(f"Generated {OUTPUT_FILE}")
    print(f"Included {len(sections)} bridge files")
    print(f"HTML size: {OUTPUT_FILE.stat().st_size:,} bytes")


if __name__ == "__main__":
    generate_amp()
