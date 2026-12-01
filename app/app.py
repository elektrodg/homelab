"""Deadlines: kleine webapp om schooldeadlines per vak bij te houden.
De gebruiker komt van Authelia (header Remote-User); de database is enkel bereikbaar op het interne netwerk."""
import os
import time
from datetime import date

import psycopg
from flask import Flask, redirect, render_template_string, request

app = Flask(__name__)
DSN = "host={h} dbname={n} user={u} password={p}".format(
    h=os.environ.get("DB_HOST", "postgres"), n=os.environ["DB_NAME"],
    u=os.environ["DB_USER"], p=os.environ["DB_PASSWORD"])


def db():
    return psycopg.connect(DSN, autocommit=True)


def init():
    for _ in range(30):
        try:
            with db() as c:
                c.execute("""CREATE TABLE IF NOT EXISTS deadlines (
                    id SERIAL PRIMARY KEY, vak TEXT NOT NULL, titel TEXT NOT NULL,
                    deadline DATE NOT NULL, klaar BOOLEAN NOT NULL DEFAULT FALSE,
                    eigenaar TEXT NOT NULL DEFAULT '')""")
            return
        except psycopg.OperationalError:
            time.sleep(2)
    raise SystemExit("database niet bereikbaar")


init()

PAGE = """<!doctype html><html lang="nl"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Deadlines</title>
<style>body{font:16px/1.5 system-ui,sans-serif;max-width:46rem;margin:2rem auto;padding:0 1rem}
form.add{display:grid;grid-template-columns:1fr 2fr 9rem auto;gap:.5rem;margin:1rem 0}
li{display:flex;gap:.75rem;align-items:center;padding:.4rem 0;border-bottom:1px solid #8884}
li.klaar span{text-decoration:line-through;opacity:.55}.late{color:#c0392b}ul{list-style:none;padding:0}
li form{margin:0}li span{flex:1}@media(max-width:600px){form.add{grid-template-columns:1fr}}</style>
<h1>Deadlines</h1><p>Ingelogd als {{ user or 'onbekend' }}.</p>
<form class="add" method="post" action="/add">
<input name="vak" placeholder="Vak" required maxlength="60"><input name="titel" placeholder="Opdracht" required maxlength="120">
<input name="deadline" type="date" required><button>Toevoegen</button></form>
{% if not items %}<p>Nog geen deadlines. Voeg je eerste opdracht toe.</p>{% endif %}
<ul>{% for i in items %}<li class="{{ 'klaar' if i[4] }}">
<span><b>{{ i[1] }}</b> {{ i[2] }} <small class="{{ 'late' if i[3] < today and not i[4] }}">{{ i[3] }}</small></span>
<form method="post" action="/done/{{ i[0] }}"><button>{{ 'Heropen' if i[4] else 'Klaar' }}</button></form>
<form method="post" action="/delete/{{ i[0] }}"><button>Verwijder</button></form></li>{% endfor %}</ul></html>"""


def user():
    return request.headers.get("Remote-User", "")


@app.get("/")
def index():
    with db() as c:
        items = c.execute("SELECT id, vak, titel, deadline, klaar FROM deadlines ORDER BY klaar, deadline").fetchall()
    return render_template_string(PAGE, items=items, user=user(), today=date.today())


@app.post("/add")
def add():
    with db() as c:
        c.execute("INSERT INTO deadlines (vak, titel, deadline, eigenaar) VALUES (%s, %s, %s, %s)",
                  (request.form["vak"][:60], request.form["titel"][:120], request.form["deadline"], user()))
    return redirect("/", 303)


@app.post("/done/<int:i>")
def done(i):
    with db() as c:
        c.execute("UPDATE deadlines SET klaar = NOT klaar WHERE id = %s", (i,))
    return redirect("/", 303)


@app.post("/delete/<int:i>")
def delete(i):
    with db() as c:
        c.execute("DELETE FROM deadlines WHERE id = %s", (i,))
    return redirect("/", 303)


@app.get("/health")
def health():
    with db() as c:
        c.execute("SELECT 1")
    return "ok"
