"""
evaluate.py - tests the ATS Resume Keyword Checker and saves tables and charts in 'results'.

Test 1: Keyword extraction - are the keywords the program picks out of each JD the same ones
        a person would pick? (compared with data/manual_keywords.csv)
Test 2: Match scores - every sample CV checked against every JD. The right person for a job
        should get the highest score for that job.
Test 3: Before and after - add the suggested keywords to a CV and check the score again.
"""

import glob
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from checker import extract_keywords, check_cv

BASE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(BASE, "results")
os.makedirs(RESULTS, exist_ok=True)


def load(folder):
    items = {}
    for path in sorted(glob.glob(os.path.join(BASE, "data", folder, "*.txt"))):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        if folder == "job_descriptions":
            name = text.splitlines()[0].replace("Job Title:", "").strip()
        else:
            name = os.path.basename(path)[:-4].replace("_", " ")
        items[name] = text
    return items


def line(title):
    print("\n" + "=" * 80 + "\n" + title + "\n" + "=" * 80)


def test1_extraction(jds):
    line("TEST 1: Keyword extraction compared with a manual keyword list")
    manual = pd.read_csv(os.path.join(BASE, "data", "manual_keywords.csv"))
    rows = []
    for job, text in jds.items():
        auto = {k["keyword"] for k in extract_keywords(text)}
        human = set(manual[manual["job"] == job]["keyword"])
        both = auto & human
        precision = len(both) / len(auto) if auto else 0
        recall = len(both) / len(human) if human else 0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
        rows.append({"Job": job, "Keywords found by program": len(auto),
                     "Keywords in manual list": len(human), "Same in both": len(both),
                     "Precision": round(precision, 2), "Recall": round(recall, 2),
                     "F1-score": round(f1, 2),
                     "Extra (program only)": ", ".join(sorted(auto - human)) or "-",
                     "Missed (manual only)": ", ".join(sorted(human - auto)) or "-"})
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(RESULTS, "test1_keyword_extraction.csv"), index=False)
    print(df[["Job", "Keywords found by program", "Keywords in manual list", "Same in both",
              "Precision", "Recall", "F1-score"]].to_string(index=False))
    for r in rows:
        print(f"\n{r['Job']}\n  Extra: {r['Extra (program only)']}\n  Missed: {r['Missed (manual only)']}")
    return df


def test1b_unseen():
    line("TEST 1b: Keyword extraction on a JD the program never saw while it was being built")
    with open(os.path.join(BASE, "data", "unseen_test", "Front_Office_Executive_JD.txt"),
              encoding="utf-8") as f:
        text = f.read()
    human = set(pd.read_csv(os.path.join(BASE, "data", "unseen_test",
                                         "manual_keywords_front_office.csv"))["keyword"])
    auto = {k["keyword"] for k in extract_keywords(text)}
    both = auto & human
    precision, recall = len(both) / len(auto), len(both) / len(human)
    f1 = 2 * precision * recall / (precision + recall)
    df = pd.DataFrame([{"Job": "Front Office Executive (unseen)",
                        "Keywords found by program": len(auto),
                        "Keywords in manual list": len(human), "Same in both": len(both),
                        "Precision": round(precision, 2), "Recall": round(recall, 2),
                        "F1-score": round(f1, 2),
                        "Extra (program only)": ", ".join(sorted(auto - human)),
                        "Missed (manual only)": ", ".join(sorted(human - auto))}])
    df.to_csv(os.path.join(RESULTS, "test1b_unseen_jd.csv"), index=False)
    print(df[["Job", "Keywords found by program", "Keywords in manual list", "Same in both",
              "Precision", "Recall", "F1-score"]].to_string(index=False))
    print(f"  Extra: {df.iloc[0]['Extra (program only)']}\n  Missed: {df.iloc[0]['Missed (manual only)']}")
    return df


def test2_scores(jds, cvs):
    line("TEST 2: Match % for every CV against every job description")
    table = {}
    for job, jd in jds.items():
        table[job] = {name: check_cv(jd, cv)["match_percent"] for name, cv in cvs.items()}
    df = pd.DataFrame(table)
    df.index.name = "CV"
    df.to_csv(os.path.join(RESULTS, "test2_match_scores.csv"))
    print(df.to_string())

    fig, ax = plt.subplots(figsize=(8, 5))
    im = ax.imshow(df.values, cmap="Greens", vmin=0, vmax=100)
    ax.set_xticks(range(len(df.columns)))
    ax.set_xticklabels(df.columns, fontsize=9)
    ax.set_yticks(range(len(df.index)))
    ax.set_yticklabels(df.index, fontsize=9)
    for i in range(len(df.index)):
        for j in range(len(df.columns)):
            v = df.values[i, j]
            ax.text(j, i, f"{v:.0f}%", ha="center", va="center",
                    color="white" if v > 55 else "black", fontsize=10)
    ax.set_title("Keyword match % - each CV against each job description")
    fig.colorbar(im, ax=ax, label="Match %")
    plt.tight_layout()
    plt.savefig(os.path.join(RESULTS, "chart_match_scores.png"), dpi=150)
    plt.close()
    return df


def test3_before_after(jds, cvs):
    line("TEST 3: Before and after adding the suggested keywords")
    cases = [("Arvind Nair", "Learning and Development Executive"),
             ("Deepak Joshi", "Data Analyst"),
             ("Kavya Rao", "AI Associate")]
    rows = []
    for name, job in cases:
        before = check_cv(jds[job], cvs[name])
        high_missing = [k["keyword"] for k in before["missing"] if k["priority"] == "High"]
        all_missing = [k["keyword"] for k in before["missing"]]
        after_high = check_cv(jds[job], cvs[name] + "\nKey skills: " + ", ".join(high_missing))
        after_all = check_cv(jds[job], cvs[name] + "\nKey skills: " + ", ".join(all_missing))
        rows.append({"CV": name, "Job": job,
                     "Before %": before["match_percent"],
                     "After adding HIGH keywords %": after_high["match_percent"],
                     "After adding all keywords %": after_all["match_percent"],
                     "HIGH keywords suggested": ", ".join(high_missing) or "-"})
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(RESULTS, "test3_before_after.csv"), index=False)
    print(df.to_string(index=False))

    fig, ax = plt.subplots(figsize=(8, 4.5))
    x = range(len(df))
    w = 0.27
    bars = [("Before %", "#fc8181"), ("After adding HIGH keywords %", "#f6ad55"),
            ("After adding all keywords %", "#48bb78")]
    for i, (col, colour) in enumerate(bars):
        pos = [p + (i - 1) * w for p in x]
        ax.bar(pos, df[col], w, label=col.replace(" %", ""), color=colour)
        for p, v in zip(pos, df[col]):
            ax.text(p, v + 1.5, f"{v:.0f}%", ha="center", fontsize=8)
    ax.set_xticks(list(x))
    ax.set_xticklabels([f"{c}\n({j})" for c, j in zip(df["CV"], df["Job"])], fontsize=8)
    ax.set_ylim(0, 110)
    ax.set_ylabel("Match %")
    ax.set_title("Match % before and after adding the suggested keywords")
    ax.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(RESULTS, "chart_before_after.png"), dpi=150)
    plt.close()
    return df


def main():
    jds = load("job_descriptions")
    cvs = load("cvs")
    test1_extraction(jds)
    test1b_unseen()
    test2_scores(jds, cvs)
    test3_before_after(jds, cvs)
    print("\nAll tables and charts are saved in the 'results' folder.")


if __name__ == "__main__":
    main()
