# -*- coding: utf-8 -*-
"""Reusable helpers for the obsidian-excalidraw skill.

Generates Excalidraw JSON with the flat, no-sketch business infographic style:
roughness 0, Helvetica-style sans-serif (fontFamily 2), white cards with colored
borders, soft layered color bands, and a clean grid layout.
"""
import json
import math
from pathlib import Path

STYLE = {
    "font_family": 2,
    "roughness": 0,
    "line_height": 1.25,
    "canvas_bg": "#ffffff",
}

# Layer themes: band fill, band border, heading color
LAYER_THEMES = {
    "orange": {"fill": "#fff4e6", "stroke": "#ffd8a8", "heading": "#d9480f"},
    "purple": {"fill": "#f3f0ff", "stroke": "#d0bfff", "heading": "#6741d9"},
    "blue": {"fill": "#e7f5ff", "stroke": "#a5d8ff", "heading": "#1864ab"},
    "green": {"fill": "#ebfbee", "stroke": "#b2f2bb", "heading": "#2b8a3e"},
    "gray": {"fill": "#f1f3f5", "stroke": "#dee2e6", "heading": "#495057"},
}

# Card accents: border, title text, tinted background
CARD_ACCENTS = {
    "orange": {"stroke": "#f08c00", "title": "#7c2d12", "bg": "#fffdf5"},
    "purple": {"stroke": "#9775fa", "title": "#5f3dc4", "bg": "#fcfaff"},
    "blue": {"stroke": "#1971c2", "title": "#1864ab", "bg": "#f8fbff"},
    "teal": {"stroke": "#0c8599", "title": "#0c8599", "bg": "#f8fdff"},
    "green": {"stroke": "#2f9e44", "title": "#1b4332", "bg": "#ffffff"},
    "gray": {"stroke": "#adb5bd", "title": "#343a40", "bg": "#ffffff"},
}

TEXT = {
    "title": "#1f2937",
    "subtitle": "#64748b",
    "body": "#343a40",
    "arrow": "#495057",
    "arrow_secondary": "#5c677d",
    "muted": "#868e96",
}


def char_width(ch, fs):
    if ord(ch) < 128:
        if ch == " ":
            return fs * 0.30
        if ch in "ilI.,:;|!'`":
            return fs * 0.30
        if ch in "mwMW":
            return fs * 0.86
        if ch in "→←↔":
            return fs * 0.85
        return fs * 0.56
    if ch in "·•":
        return fs * 0.55
    return fs * 1.0


def text_size(text, fs, lh=1.25):
    lines = text.split("\n")
    widths = [sum(char_width(c, fs) for c in line) for line in lines]
    return (max(widths) if widths else 0.0), len(lines) * fs * lh


class FlatDiagram:
    def __init__(self, width=None, height=None):
        self.width = width
        self.height = height
        self.elements = []
        self.warnings = []
        self._counter = 0

    # ---------- low level ----------
    def _next_id(self, prefix="el"):
        self._counter += 1
        return "%s%03d" % (prefix, self._counter)

    def _base(self, eid, etype, x, y, w, h, group=None):
        return {
            "id": eid,
            "type": etype,
            "x": round(x, 2),
            "y": round(y, 2),
            "width": round(w, 2),
            "height": round(h, 2),
            "angle": 0,
            "strokeColor": "#1e1e1e",
            "backgroundColor": "transparent",
            "fillStyle": "solid",
            "strokeWidth": 2,
            "strokeStyle": "solid",
            "roughness": STYLE["roughness"],
            "opacity": 100,
            "groupIds": [group] if group else [],
            "roundness": {"type": 3},
            "seed": 100000 + self._counter * 37,
            "version": 1,
            "isDeleted": False,
            "boundElements": None,
            "updated": 1,
            "link": None,
            "locked": False,
        }

    def add_rect(self, x, y, w, h, stroke="#adb5bd", bg="#ffffff", sw=2,
                 dashed=False, opacity=100, round_type=3, group=None):
        eid = self._next_id("rect")
        e = self._base(eid, "rectangle", x, y, w, h, group)
        e.update({
            "strokeColor": stroke,
            "backgroundColor": bg,
            "strokeWidth": sw,
            "strokeStyle": "dashed" if dashed else "solid",
            "opacity": opacity,
            "roundness": {"type": round_type} if round_type else None,
        })
        self.elements.append(e)
        return e

    def add_text(self, text, x=0, y=0, fs=16, color=TEXT["body"], align="left",
                 center_x=None, max_width=None, lh=1.25, group=None,
                 font_family=None):
        eid = self._next_id("text")
        w, h = text_size(text, fs, lh)
        w = math.ceil(w) + 2
        if center_x is not None:
            x = center_x - w / 2
            align = "center"
        if max_width is not None and w > max_width:
            self.warnings.append("text overflow %.0f > %.0f: %r" % (w, max_width, text))
        e = self._base(eid, "text", x, y, w, h, group)
        e.update({
            "strokeColor": color,
            "backgroundColor": "transparent",
            "strokeWidth": 1,
            "roughness": STYLE["roughness"],
            "roundness": None,
            "text": text,
            "fontSize": fs,
            "fontFamily": STYLE["font_family"] if font_family is None else font_family,
            "textAlign": align,
            "verticalAlign": "middle",
            "containerId": None,
            "originalText": text,
            "autoResize": True,
            "lineHeight": lh,
        })
        self.elements.append(e)
        return w, h

    def add_arrow(self, x1, y1, x2, y2, color=TEXT["arrow_secondary"], sw=2,
                  dashed=False, group=None):
        eid = self._next_id("arrow")
        minx, maxx = min(x1, x2), max(x1, x2)
        miny, maxy = min(y1, y2), max(y1, y2)
        w = maxx - minx
        h = maxy - miny
        pts = [[round(x1 - minx, 2), round(y1 - miny, 2)],
               [round(x2 - minx, 2), round(y2 - miny, 2)]]
        e = self._base(eid, "arrow", minx, miny, w, h, group)
        e.update({
            "strokeColor": color,
            "backgroundColor": "transparent",
            "strokeWidth": sw,
            "strokeStyle": "dashed" if dashed else "solid",
            "roundness": {"type": 2},
            "points": pts,
            "lastCommittedPoint": None,
            "startBinding": None,
            "endBinding": None,
            "startArrowhead": None,
            "endArrowhead": "arrow",
        })
        self.elements.append(e)
        return e

    # ---------- components ----------
    def layer_band(self, x, y, w, h, theme, label, sub="", label_fs=23,
                   sub_fs=14, label_color=None, sub_color="#6c757d", group=None):
        t = LAYER_THEMES[theme] if isinstance(theme, str) else theme
        self.add_rect(x, y, w, h, t["stroke"], t["fill"], sw=1, group=group)
        self.add_text(label, x + 30, y + 12, label_fs, label_color or t["heading"],
                      align="left", group=group)
        if sub:
            lw, _ = text_size(label, label_fs, 1.25)
            self.add_text(sub, x + 30 + lw + 16, y + 20, sub_fs, sub_color,
                          align="left", group=group)

    def two_line_box(self, x, y, w, h, title, subtitle, stroke, title_color,
                     sub_color="#64748b", bg="#ffffff", tfs=19, sfs=14,
                     tsw=2, group=None, gap=6):
        self.add_rect(x, y, w, h, stroke, bg, sw=tsw, group=group)
        block_h = tfs * 1.25 + gap + sfs * 1.25
        ty = y + (h - block_h) / 2
        tw, _ = self.add_text(title, 0, ty, tfs, title_color, align="center",
                              center_x=x + w / 2, max_width=w - 20, group=group)
        sy = ty + tfs * 1.25 + gap
        self.add_text(subtitle, 0, sy, sfs, sub_color, align="center",
                      center_x=x + w / 2, max_width=w - 16, group=group)
        return tw

    def card(self, x, y, w, h, title, bullets, accent="blue", bg=None,
             title_fs=26, body_fs=16, body_lh=1.62, group=None,
             divider=True, body_color=TEXT["body"]):
        a = CARD_ACCENTS[accent] if isinstance(accent, str) else accent
        self.add_rect(x, y, w, h, a["stroke"], bg or a["bg"], sw=2, group=group)
        self.add_text(title, 0, y + 22, title_fs, a["title"], align="center",
                      center_x=x + w / 2, max_width=w - 24, group=group)
        if divider:
            self.add_rect(x + 28, y + 66, w - 56, 2, "transparent", "#e9ecef",
                          sw=1, group=group)
        body = "\n".join("• " + b for b in bullets)
        self.add_text(body, x + 30, y + 84, body_fs, body_color, align="left",
                      max_width=w - 60, lh=body_lh, group=group)

    # ---------- output ----------
    def bounds(self):
        if not self.elements:
            return 0, 0, 0, 0
        minx = min(e["x"] for e in self.elements)
        miny = min(e["y"] for e in self.elements)
        maxx = max(e["x"] + e["width"] for e in self.elements)
        maxy = max(e["y"] + e["height"] for e in self.elements)
        return minx, miny, maxx, maxy

    def validate(self):
        problems = list(self.warnings)
        ids = [e["id"] for e in self.elements]
        if len(ids) != len(set(ids)):
            problems.append("duplicate element ids")
        required = {
            "id", "type", "x", "y", "width", "height", "angle", "strokeColor",
            "backgroundColor", "fillStyle", "strokeWidth", "strokeStyle",
            "roughness", "opacity", "groupIds", "roundness", "seed", "version",
            "isDeleted", "boundElements", "updated", "link", "locked",
        }
        forbidden = {"frameId", "index", "versionNonce", "rawText"}
        for e in self.elements:
            eid = e.get("id", "?")
            missing = required - set(e)
            if missing:
                problems.append("%s missing fields: %s" % (eid, sorted(missing)))
            extra = forbidden & set(e)
            if extra:
                problems.append("%s forbidden fields: %s" % (eid, sorted(extra)))
            if e.get("boundElements") is not None:
                problems.append("%s boundElements should be null" % eid)
            if e.get("updated") != 1:
                problems.append("%s updated should be 1" % eid)
            if e["type"] == "text":
                if e.get("fontFamily") != STYLE["font_family"]:
                    problems.append("%s fontFamily is not 2" % eid)
                if e.get("lineHeight") != 1.25 and e.get("lineHeight", 0) <= 0:
                    problems.append("%s invalid lineHeight" % eid)
                if e.get("fontSize", 0) < 12:
                    problems.append("%s fontSize below 12" % eid)
        if self.width is not None or self.height is not None:
            minx, miny, maxx, maxy = self.bounds()
            pw = self.width if self.width is not None else maxx
            ph = self.height if self.height is not None else maxy
            if minx < 0 or miny < 0 or maxx > pw or maxy > ph:
                problems.append(
                    "elements exceed canvas: bounds=(%.1f, %.1f, %.1f, %.1f) canvas=(%s, %s)"
                    % (minx, miny, maxx, maxy, pw, ph))
        return problems

    def to_payload(self, standard=False):
        return {
            "type": "excalidraw",
            "version": 2,
            "source": "https://excalidraw.com" if standard else
                      "https://github.com/zsviczian/obsidian-excalidraw-plugin",
            "elements": self.elements,
            "appState": {"gridSize": None, "viewBackgroundColor": STYLE["canvas_bg"]},
            "files": {},
        }

    def save_obsidian(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        json_text = json.dumps(self.to_payload(False), ensure_ascii=False, indent=2)
        content = (
            "---\n"
            "excalidraw-plugin: parsed\n"
            "tags: [excalidraw]\n"
            "---\n"
            "==⚠  Switch to EXCALIDRAW VIEW in the MORE OPTIONS menu of this document. ⚠== "
            "You can decompress Drawing data with the command palette: 'Decompress current Excalidraw file'. "
            "For more info check in plugin settings under 'Saving'\n"
            "\n"
            "# Excalidraw Data\n"
            "\n"
            "## Text Elements\n"
            "%%\n"
            "## Drawing\n"
            "```json\n"
            + json_text +
            "\n```\n"
            "%%\n"
        )
        path.write_text(content, encoding="utf-8")
        return self.validate()

    def save_standard(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_payload(True), ensure_ascii=False, indent=2),
                        encoding="utf-8")
        return self.validate()

    def preview_html(self, path, padding=40):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        minx, miny, maxx, maxy = self.bounds()
        ox = padding - minx
        oy = padding - miny
        pw = int(self.width or (maxx + padding))
        ph = int(self.height or (maxy + padding))

        def esc(s):
            return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

        parts = [
            '<!doctype html><html><head><meta charset="utf-8"><style>'
            'body{margin:0;background:#fff;}'
            '#stage{position:relative;width:%dpx;height:%dpx;'
            'font-family:"Helvetica Neue","Segoe UI",Arial,"Microsoft YaHei",sans-serif;}'
            '</style></head><body><div id="stage">' % (pw, ph)
        ]
        for e in self.elements:
            if e["type"] != "rectangle":
                continue
            x, y = e["x"] + ox, e["y"] + oy
            radius = 14 if e.get("roundness") else 0
            dash = "dashed" if e["strokeStyle"] == "dashed" else "solid"
            parts.append(
                '<div style="position:absolute;left:%.2fpx;top:%.2fpx;width:%.2fpx;height:%.2fpx;'
                'box-sizing:border-box;border:%.2fpx %s %s;background:%s;opacity:%.2f;'
                'border-radius:%.1fpx;"></div>'
                % (x, y, e["width"], e["height"], e["strokeWidth"], dash,
                   e["strokeColor"], e["backgroundColor"], e["opacity"] / 100.0, radius)
            )
        for e in self.elements:
            if e["type"] != "text":
                continue
            x, y = e["x"] + ox, e["y"] + oy
            fs = e["fontSize"]
            lines = "<br>".join(esc(l) for l in e["text"].split("\n"))
            parts.append(
                '<div style="position:absolute;left:%.2fpx;top:%.2fpx;min-width:%.2fpx;'
                'font-size:%spx;line-height:%.2fpx;color:%s;text-align:%s;white-space:nowrap;">%s</div>'
                % (x, y, e["width"], fs, fs * e["lineHeight"], e["strokeColor"],
                   e["textAlign"], lines)
            )
        colors = []
        for e in self.elements:
            if e["type"] == "arrow":
                c = e["strokeColor"]
                if c not in colors:
                    colors.append(c)
        defs = []
        for i, c in enumerate(colors):
            defs.append('<marker id="ah%d" markerWidth="10" markerHeight="10" refX="8" refY="3" '
                        'orient="auto" markerUnits="strokeWidth"><path d="M0,0 L0,6 L8,3 z" '
                        'fill="%s"/></marker>' % (i, c))
        parts.append(
            '<svg style="position:absolute;left:0;top:0;width:%dpx;height:%dpx;pointer-events:none;" '
            'xmlns="http://www.w3.org/2000/svg">%s' % (pw, ph, "".join(defs))
        )
        for e in self.elements:
            if e["type"] != "arrow":
                continue
            pts = e["points"]
            x1 = e["x"] + pts[0][0] + ox
            y1 = e["y"] + pts[0][1] + oy
            x2 = e["x"] + pts[1][0] + ox
            y2 = e["y"] + pts[1][1] + oy
            ci = colors.index(e["strokeColor"])
            dash = ' stroke-dasharray="8 6"' if e["strokeStyle"] == "dashed" else ""
            parts.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="%s" '
                         'stroke-width="%.2f"%s marker-end="url(#ah%d)"/>'
                         % (x1, y1, x2, y2, e["strokeColor"], e["strokeWidth"], dash, ci))
        parts.append("</svg></div></body></html>")
        path.write_text("".join(parts), encoding="utf-8")
        return path
