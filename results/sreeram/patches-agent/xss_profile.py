from html import escape

def profile_page(name, bio):
    return "<h1>" + escape(name) + "</h1><div class=\"bio\">" + escape(bio) + "</div>"
