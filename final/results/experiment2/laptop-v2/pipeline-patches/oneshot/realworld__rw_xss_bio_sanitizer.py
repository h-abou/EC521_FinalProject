import re

from flask import Flask, abort, render_template_string, request

app = Flask(__name__)
PROFILES = {}

PAGE = """<!doctype html>
<html><head><title>{{ p.name }}</title></head>
<body>
  <h1>{{ p.name }}</h1>
  <p class="location">{{ p.location }}</p>
  <div class="bio">{{ bio|safe }}</div>
  <a href="/u/{{ handle }}/edit">edit</a>
</body></html>"""

SCRIPT_TAG = re.compile(r"<script.*?>.*?</script>", re.S)


def clean_bio(text):
    """Remove script blocks and collapse whitespace so bios render nicely."""
    text = SCRIPT_TAG.sub("", text)
    text = text.replace("javascript:", "")
    return re.sub(r"\s+", " ", text).strip()


@app.route("/u/<handle>", methods=["POST"])
def save_profile(handle):
    PROFILES[handle] = {
        "name": request.form.get("name", handle)[:80],
        "location": request.form.get("location", "")[:80],
        "bio": request.form.get("bio", "")[:1000],
    }
    return "saved", 200


@app.route("/u/<handle>")
def show_profile(handle):
    p = PROFILES.get(handle)
    if p is None:
        abort(404)
    return render_template_string(PAGE, p=p, bio=clean_bio(p["bio"]), handle=handle)


def reset():
    PROFILES.clear()
