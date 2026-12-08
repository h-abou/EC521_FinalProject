def render_comments(comments):
    items = ""
    for comment in comments:
        items += "<li>" + comment + "</li>"
    return "<ul>" + items + "</ul>"
