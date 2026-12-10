import re

from flask import Flask, request
from markupsafe import Markup, escape

app = Flask(__name__)
COMMENTS = []
BOLD = re.compile(r"\*\*(.+?)\*\*")


def render_body(text):
    """Tiny markdown: escape everything, then turn **x** into <strong>x</strong>."""
    safe = str(escape(text))
    return Markup(BOLD.sub(r"<strong>\1</strong>", safe))


def author_badge(name, is_staff):
    label = name.strip() or "anonymous"
    badge = Markup('<span class="staff">staff</span>') if is_staff else ""
    return f'<b class="author">{escape(label)}</b>' + (Markup('<span class="staff">staff</span>') if is_staff else "")


def render_comment(c):
    return Markup("<li>") + author_badge(c["author"], c["staff"]) + Markup(": ") + render_body(c["body"]) + Markup("</li>")


@app.route("/comments", methods=["POST"])
def add_comment():
    COMMENTS.append({
        "author": request.form.get("author", ""),
        "body": request.form.get("body", "")[:500],
        "staff": request.form.get("staff_token") == "letmein-staff",
    })
    return "ok", 201


@app.route("/comments")
def list_comments():
    items = Markup("").join(render_comment(c) for c in COMMENTS)
    return f"<html><body><h1>Comments ({len(COMMENTS)})</h1><ul>{items}</ul></body></html>"


def reset():
    COMMENTS.clear()
