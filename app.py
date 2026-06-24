from line_mapper import map_lines
from flask import Flask, render_template, request
import os

from tokenizer import tokenize
from rabin_karp import rabin_karp

app = Flask(__name__)
UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/check", methods=["POST"])
def check():
    file1 = request.files["file1"]
    file2 = request.files["file2"]

    path1 = os.path.join(app.config["UPLOAD_FOLDER"], file1.filename)
    path2 = os.path.join(app.config["UPLOAD_FOLDER"], file2.filename)

    file1.save(path1)
    file2.save(path2)

    with open(path1) as f:
        code1 = f.read()

    with open(path2) as f:
        code2 = f.read()

    tokens1 = tokenize(code1)
    tokens2 = tokenize(code2)

    score, blocks = rabin_karp(tokens1, tokens2)

    copied_lines = map_lines(code1, code2)

    if score >= 80:
        status = "Copied"
    elif score >= 40:
        status = "Partially Copied"
    else:
        status = "Not Copied"

    return render_template(
        "result.html",
        score=score,
        blocks=blocks,
        status=status,
        copied_lines=copied_lines
    )


if __name__ == "__main__":
    app.run(debug=True)

    