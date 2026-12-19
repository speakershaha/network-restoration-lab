"""Regenerate the tracked result figure without graphics packages."""
from argparse import ArgumentParser
from pathlib import Path

from cases import SEED, example
from lab import summarize

TARGET = Path(__file__).with_name("comparison.svg")


def render():
    net = example()
    data = summarize()
    ink, slate, teal, amber = "#112e42", "#486477", "#00776c", "#ac4b21"
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 438" width="960" height="438"'
        ' role="img" aria-labelledby="title desc">',
        '<title id="title">Single cable faults in a synthetic broadcast network</title>',
        '<desc id="desc">Two cheaper local detours share a relay. Their union costs '
        f'{net.cost(net.union())}, while full protection needs only {net.cost(net.optimum())}. '
        'Right panel compares equal-service plans on protectable graphs.</desc>',
        '<rect width="960" height="438" rx="16" fill="#f5f8fa"/>',
        '<g font-family="Arial, Helvetica, sans-serif">',
    ]

    def label(x, y, text, size=16, color=ink, weight=400, anchor="start"):
        out.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
                   f'font-weight="{weight}" text-anchor="{anchor}">{text}</text>')

    def line(a, b, color, width=2, dash=""):
        style = f' stroke-dasharray="{dash}"' if dash else ""
        out.append(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" '
                   f'stroke="{color}" stroke-width="{width}"{style}/>')

    label(28, 35, "A cheaper way to protect two broadcast links", 24, ink, 700)
    label(28, 62, "Fixed station radii   /   One cable failure at a time   /   Synthetic graphs", 16, slate)
    line((478, 85), (478, 386), "#c7d6de")
    label(28, 107, "Shared relay example", 19, ink, 700)
    label(28, 131, "Link labels show spare cost. R is silent.", 15, slate)
    pts = [(65, 274), (237, 274), (409, 274), (237, 164)]
    for a, b, _ in net.tree:
        line(pts[a], pts[b], ink, 5)
    selected = net.optimum()
    for i, (a, b, w) in enumerate(net.spares):
        color = teal if i in selected else amber
        if i == 3:
            out.append(f'<path d="M65 274 Q237 374 409 274" stroke="{color}" '
                       'stroke-width="2" stroke-dasharray="6 5" fill="none"/>')
        else:
            line(pts[a], pts[b], color, 5 if i in selected else 2,
                 "" if i in selected else "6 5")
        x, y = [(130, 207), (251, 224), (334, 207), (237, 345)][i]
        label(x, y, w, 17, color, 700, "middle")
    for i, (x, y) in enumerate(pts):
        out.append(f'<circle cx="{x}" cy="{y}" r="17" fill="{teal if i==3 else ink}"/>')
        label(x, y+6, "ABCR"[i], 16, "white", 700, "middle")
    label(65, 307, "source", 14, slate, 400, "middle")
    label(28, 377, f"Local union  {net.cost(net.union())}     /     Joint optimum  {net.cost(selected)}",
          18, teal, 700)
    label(506, 107, "Extra cost for full protection", 19, ink, 700)
    label(506, 131, f"Only {data['feasible']} of {data['cases']} graphs admit full protection.", 15, slate)
    for i, (title, key) in enumerate([("Local union", "union"), ("Reverse delete", "prune"),
                                      ("Joint optimum", "optimum")]):
        y = 166+55*i
        color = [slate, "#406a93", teal][i]
        label(506, y, title, 16, ink, 600)
        label(924, y, data[key], 18, color, 700, "end")
        width = 418*data[key]/data["union"]
        out.append(f'<rect x="506" y="{y+9}" width="{width:.2f}" height="12" rx="5" fill="{color}"/>')
    label(506, 338, "Full coverage after a single cut", 16, slate)
    label(506, 368, f"One link  {data['direct']}/{data['cuts']}    Multi-hop  {data['restored']}/{data['cuts']}",
          18, ink, 700)
    line((28, 391), (932, 391), "#c7d6de")
    label(28, 418, f"Seed {SEED}    •    {data['already']} cuts needed no repair    •    "
          f"{data['cuts']-data['restored']} cuts could not be repaired with fixed radii", 15, slate)
    out.append("</g></svg>")
    return "\n".join(out)+"\n"


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = render()
    if args.check:
        if not TARGET.is_file() or TARGET.read_text(encoding="utf-8") != result:
            raise SystemExit("stale comparison.svg: run python -B figure.py")
        print("comparison.svg matches live results")
    else:
        TARGET.write_text(result, encoding="utf-8", newline="\n")
