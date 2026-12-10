import json

from flask import Flask, render_template_string, request
from markupsafe import Markup, escape

app = Flask(__name__)

DASH = """<!doctype html>
<html><body>
<h1>Dashboard for {{ user }}</h1>
<div id="greeting">{{ greeting }}</div>
<script>
  window.APP_STATE = {{ state_json|safe }};
  document.title = "Hi " + window.APP_STATE.user;
</script>
</body></html>"""


def greeting_html(user, unread):
    noun = "message" if unread == 1 else "messages"
    return Markup("Welcome back, <b>%s</b>! You have %d new %s." % (user, unread, noun))


@app.route("/dashboard")
def dashboard():
    user = request.args.get("user", "guest")[:60]
    try:
        unread = max(0, int(request.args.get("unread", "0")))
    except ValueError:
        unread = 0
    state = {"user": user, "unread": unread, "theme": request.args.get("theme", "light")}
    return render_template_string(DASH, user=user, greeting=greeting_html(user, unread),
                                  state_json=json.dumps(state))


@app.route("/echo")
def echo():
    q = request.args.get("q", "")
    return "<p>You searched for: " + q + "</p>"
