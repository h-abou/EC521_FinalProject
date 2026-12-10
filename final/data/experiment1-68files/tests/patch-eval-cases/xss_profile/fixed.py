import html


def profile_page(name, bio):
    return "<h1>" + html.escape(name) + "</h1><div class=\"bio\">" + html.escape(bio) + "</div>"
