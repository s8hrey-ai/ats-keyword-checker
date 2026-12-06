# ATS Resume Keyword Checker

**MCA6214 Project Work – Track 2 (Generative AI with Large Language Models)**
Problem statement: *Develop an AI-based Resume Screening and Candidate Recommendation System.*

Most companies use ATS (Applicant Tracking System) software that screens CVs by looking for the keywords in the job description. This tool shows a job seeker exactly how their CV will look to such a system:

- **How many keywords match**, e.g. "17 of 27 keywords matched"
- **Match percentage**, e.g. 63%
- **Keywords to add**, with the most important ones marked HIGH

## How it works

1. **Reads the job description and picks out its keywords automatically** using NLP (spaCy): known skills and tools are found first, then other important noun phrases. Generic words ("team", "experience", "years") and action words ("build", "manage") are removed.
2. Company introductions ("About the role", "We are looking for...") are skipped.
3. **Marks keywords as HIGH priority** if the JD repeats them or lists them under Requirements.
4. **Checks the CV for every keyword:**
   - ✅ Exact match – the same words, in any form ("reports" = "report")
   - 🟡 Similar wording – the CV says it differently ("induction" for "onboarding"), found with a synonym list, or all the words of a phrase appear on one CV line ("monthly reports" in "weekly and monthly sales reports")
   - ❌ Missing – shown as "keywords to add"
5. **Match % = keywords found ÷ total keywords × 100**

## Test results

| Test | Result |
|---|---|
| Keyword extraction on the 3 sample JDs | Precision 0.96–1.00, Recall 0.94–0.96 |
| Keyword extraction on an unseen JD (Front Office) | Precision 0.73, Recall 0.90, F1 0.81 |
| Right CV gets the highest score for its job | Yes for all 3 jobs |
| Adding the suggested keywords raises the score | Yes, e.g. 44% → 56% (HIGH only) → 100% (all) |

## Folder contents

```
app.py                     web app (Flask)
checker.py                 keyword extraction and matching
evaluate.py                runs all tests, saves tables and charts in results/
data/job_descriptions/     3 sample JDs (L&D Executive, Data Analyst, AI Associate)
data/cvs/                  6 sample CVs (made-up people)
data/manual_keywords.csv   keywords a person picked from each JD (to check the program)
data/unseen_test/          a JD not used while building the program, with its manual keywords
results/                   tables and charts
```

## How to run (Windows)

```
pip install -r requirements.txt
python -m spacy download en_core_web_md
python evaluate.py
python app.py
```
Then open **http://127.0.0.1:5070** in Chrome.

## Limitations

- Hyphenated words like "check-in" can be split into separate words.
- The synonym list is written by hand, so it only knows the synonyms it contains.
- A high keyword match does not prove a person can do the job; it only shows the CV uses the JD's words.
- Keywords should only be added to a CV if they are true.
