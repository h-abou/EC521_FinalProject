from html import escape

def greet(username):
    return "<p>Hello " + escape(username) + "</p>"
