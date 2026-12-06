"""
app.py - ATS Resume Keyword Checker (Flask web app)
Run:  python app.py   then open  http://127.0.0.1:5070  in Chrome
"""

import glob
import os

from flask import Flask, render_template, request

from checker import check_cv, verdict

app = Flask(__name__)
BASE = os.path.dirname(os.path.abspath(__file__))


def load_examples():
    examples = {}
    for path in sorted(glob.glob(os.path.join(BASE, "data", "job_descriptions", "*.txt"))):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        examples[text.splitlines()[0].replace("Job Title:", "").strip()] = text
    return examples


EXAMPLES = load_examples()


@app.route("/", methods=["GET", "POST"])
def home():
    jd_text, cv_text, result, message = "", "", None, None
    if request.method == "POST":
        jd_text = request.form.get("jd", "").strip()
        cv_text = request.form.get("cv", "").strip()
        if not jd_text or not cv_text:
            message = "Please paste both the job description and your CV."
        else:
            result = check_cv(jd_text, cv_text)
            if result["total"] == 0:
                message = "No keywords were found in this job description. Please paste the full JD."
                result = None
    return render_template("index.html", jd_text=jd_text, cv_text=cv_text, result=result,
                           verdict=verdict(result["match_percent"]) if result else "",
                           message=message, examples=EXAMPLES)


if __name__ == "__main__":
    print("\nATS Resume Keyword Checker (Version 3) is running. Open http://127.0.0.1:5070 in Chrome.\n")
    app.run(host="127.0.0.1", port=5070, debug=False)
