from flask import Flask, jsonify, render_template, request

from .tariffs import load_tariffs

app = Flask(__name__)
tariffs = {"shipping": 4.9}


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.put("/tariffs")
def put_tariffs():
    tariffs.update(load_tariffs(request.get_data(as_text=True)))
    return jsonify(tariffs)


@app.post("/invoices")
def invoice():
    lines = [(name, int(count), tariffs[name]) for name, count in request.get_json().items() if name in tariffs]
    return render_template("invoice.html", lines=lines, total=sum(count * price for _, count, price in lines))
