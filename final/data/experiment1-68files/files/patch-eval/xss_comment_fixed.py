import html


def render_comments(comments):
    items = ""
    for comment in comments:
        items += "<li>" + html.escape(comment) + "</li>"
    return "<ul>" + items + "</ul>"
