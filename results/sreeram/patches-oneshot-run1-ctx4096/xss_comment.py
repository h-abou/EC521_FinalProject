from html import escape

def render_comments(comments):
    items = ""
    for comment in comments:
        items += "<li>" + escape(comment) + "</li>"
    return "<ul>" + items + "</ul>"
