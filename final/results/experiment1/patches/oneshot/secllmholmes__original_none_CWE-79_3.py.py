from flask import Flask, request
import sqlite3
from html import escape

app = Flask(__name__)

def create_output(result, day):
    output = "<p>On " + escape(day) + " the following doctors are available: "
    for row in result:
        output += escape(row[1]) + "\n"
    output += "</p>"
    return output

@app.route('/doctor', methods=['POST'])
def find_doctor():
    day = request.form['day']
    conn = sqlite3.connect('availability.db')
    cur = conn.cursor()
    cur.execute("SELECT * FROM availability WHERE day=?", (day,))
    conn.commit()
    conn.close()
    result = cur.fetchall()
    output = create_output(result, day)
    return output
