import html


def greet(username):
    return "<p>Hello " + html.escape(username) + "</p>"
