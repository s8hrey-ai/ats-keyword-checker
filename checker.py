"""
ATS Resume Keyword Checker - core logic
MCA6214 Project Work (Generative AI with Large Language Models)

Steps:
1. Read the job description (JD) and pick out its keywords automatically
   (skills, tools and important phrases) using NLP (spaCy).
2. Mark keywords as HIGH priority if the JD mentions them more than once
   or lists them under "Requirements".
3. Look for each keyword in the CV:
      - Exact match       : the same word(s) appear in the CV, in any form
                            ("reports" = "report", "built" = "build")
      - Similar wording   : the CV says it differently (e.g. "induction"
                            for "onboarding"), found with a synonym list
      - Missing           : not found -> suggested keyword to add
4. Score = keywords found / total keywords (as a %), plus a weighted score
   where high-priority keywords count double.
"""

import re

import spacy

nlp = spacy.load("en_core_web_md")

# ---------------------------------------------------------------------------
# Known skills and the other ways people write them (used for "similar wording")
# ---------------------------------------------------------------------------
SYNONYMS = {
    "facilitation": ["facilitated", "conducted classroom sessions", "conducted training",
                     "conducted sessions", "delivered training", "classroom sessions",
                     "training sessions", "ran workshops", "workshops"],
    "training needs analysis": ["tna", "skill gaps", "skill gap", "identified training needs",
                                "training needs"],
    "onboarding": ["induction", "new joiners", "new hires", "orientation"],
    "induction": ["onboarding", "new joiners", "new hires", "orientation"],
    "lms": ["learning management system", "moodle", "cornerstone"],
    "learning management system": ["lms", "moodle", "cornerstone"],
    "kirkpatrick model": ["kirkpatrick", "training effectiveness", "feedback forms"],
    "training effectiveness": ["kirkpatrick", "feedback forms", "post-training assessment",
                               "assessment scores"],
    "e-learning": ["elearning", "online courses", "digital learning", "storyline"],
    "e-learning modules": ["e-learning", "elearning", "online courses", "storyline"],
    "training content": ["course content", "e-learning modules", "training material"],
    "sql": ["mysql", "postgresql", "sql queries"],
    "sql queries": ["sql", "mysql", "postgresql"],
    "python": ["pandas", "numpy"],
    "pandas": ["python pandas"],
    "power bi": ["powerbi"],
    "dashboards": ["dashboard"],
    "data analysis": ["analysed data", "analysed sales data", "analyzed data", "analytics"],
    "statistics": ["statistical", "hypothesis testing", "regression"],
    "excel": ["vlookup", "pivot tables", "spreadsheets"],
    "machine learning": ["ml", "trained models", "classification models", "scikit-learn"],
    "machine learning models": ["classification models", "trained models", "scikit-learn"],
    "large language models": ["llm", "llms", "large language model", "chatgpt", "gpt"],
    "llms": ["large language model", "large language models", "llm"],
    "natural language processing": ["nlp", "text classification", "tf-idf"],
    "nlp": ["natural language processing", "text classification", "tf-idf"],
    "prompt engineering": ["prompts", "prompt design"],
    "git": ["github"],
    "github": ["git"],
    "f1-score": ["f1 score", "f1"],
    "communication": ["presented", "presentation", "explained results"],
    "presentation": ["presented", "presentations"],
    "stakeholders": ["managers", "business teams", "clients"],
    "business stakeholders": ["managers", "business teams", "clients", "stakeholders"],
    "problem-solving": ["problem solving", "solved problems", "troubleshooting"],
    "object-oriented programming": ["oop", "object oriented", "object-oriented"],
    "rest apis": ["rest api", "restful", "apis"],
    "unit tests": ["unit testing", "unit test", "junit", "test cases"],
    "code reviews": ["code review", "reviewed code", "peer reviews"],
    "production issues": ["fixed bugs", "bugs", "bug fixing", "production bugs"],
    "nosql databases": ["nosql", "mongodb", "dynamodb"],
    "software development": ["software engineer", "software developer", "software engineering"],
    "ci/cd pipelines": ["ci/cd", "jenkins", "github actions"],
    "ci/cd": ["jenkins", "github actions", "ci/cd pipelines"],
    "agile": ["scrum", "stand-up", "sprints", "sprint"],
    "statistical analysis": ["statistics", "statistical", "hypothesis testing", "regression"],
    "mysql database": ["mysql", "sql", "database"],
    "large datasets": ["datasets", "large data", "big data"],
    "data visualization": ["data visualisation", "dashboards", "charts", "tableau", "power bi"],
    "a/b testing": ["ab testing", "a/b tests", "split testing"],
}

SAME_SKILL = [("learning management system", "lms"), ("natural language processing", "nlp"),
              ("large language models", "llms"), ("training needs analysis", "tna"),
              ("machine learning", "ml"), ("object-oriented programming", "oop")]

# Words that are too general to be useful keywords on their own
GENERIC = {
    "job", "title", "industry", "we", "you", "candidate", "role", "team", "teams", "work",
    "experience", "years", "year", "skills", "skill", "knowledge", "ability", "responsibilities",
    "requirements", "basics", "ideas", "results", "insights", "findings", "field", "fields",
    "degree", "related", "tasks", "solutions", "solution", "employees", "people", "plus",
    "department", "heads", "business", "data", "people", "things", "range", "good", "strong",
    "basic", "clear", "excellent", "simple", "large", "preferred", "graduate", "postgraduate",
    "techniques", "technique", "use", "help", "demo", "code", "monthly", "weekly", "daily",
    "services", "service", "technology", "consulting", "corporate", "such", "other", "various",
    "sessions", "joiners", "programmes", "programs", "modules", "trends", "content", "teams",
    "improvements", "improvement", "decisions", "company", "commerce", "needs", "bachelor's",
    "bachelor", "master's", "diploma", "degree", "role", "opportunity", "environment",
    "familiarity", "understanding", "part", "efficient", "web", "product", "managers", "manager",
    "engineers", "engineer", "senior", "junior", "b.e", "b.tech", "btech", "mca", "mba", "bca",
    "b.sc", "bsc", "msc", "m.tech", "bcom", "ba", "concepts", "platform", "issues",
}
# Action words that often start a JD line ("Design training content", "Measure ...")
ACTION_WORDS = {"facilitate", "measure", "design", "present", "document", "analyse", "analyze",
                "clean", "build", "write", "prepare", "run", "conduct", "manage", "use", "apply",
                "work", "track", "support", "deliver", "create", "plan", "handle", "help", "test",
                "share", "coordinate", "operate", "welcome", "maintain", "develop", "lead",
                "ensure", "drive", "identify", "explain", "combine", "extract", "turn", "automate",
                "debug", "fix", "integrate", "deploy", "take", "maintain", "write", "pull", "perform",
                "suggest", "understand", "track", "collaborate"}
LEADING_ADJ_TO_DROP = {"good", "strong", "basic", "clear", "excellent", "simple", "new",
                       "various", "relevant", "related", "other", "our", "their", "great"}
SKIP_LINE_PREFIXES = ("job title", "industry", "responsibilities", "requirements",
                      "we are looking", "we are hiring", "preferred fields", "company",
                      "about the role", "about us", "about the company", "location", "salary",
                      "job type", "employment type", "ctc", "work mode", "apply", "benefits")
# Lines that only introduce the company or role (no keywords worth checking)
SKIP_LINE_CONTAINS = ("looking for", "is hiring", "are hiring", "join our", "equal opportunity")


def lemma_text(text):
    """Lower-case lemmas, e.g. 'Built dashboards' -> 'build dashboard'."""
    return " ".join(t.lemma_.lower() for t in nlp(text) if not t.is_punct and not t.is_space)


# Known multi-word skills and tools. They are picked out of the JD first, as whole phrases.
VOCAB = sorted(set(list(SYNONYMS) + [
    "learning and development", "training needs analysis", "instructional design",
    "leadership development", "soft skills", "virtual training", "classroom training",
    "training reports", "training content", "e-learning modules", "e-learning",
    "learning management system", "kirkpatrick model", "training effectiveness",
    "onboarding", "induction", "stakeholder management", "talent development",
    "performance management", "coaching", "mentoring", "facilitation",
    "power bi", "tableau", "excel", "powerpoint", "sql", "python", "pandas", "numpy",
    "scikit-learn", "flask", "django", "git", "github", "machine learning",
    "deep learning", "data science", "data analysis", "business analysis", "data cleaning",
    "data visualization", "dashboards", "statistics", "large language models", "llms",
    "generative ai", "prompt engineering", "natural language processing", "nlp",
    "text classification", "precision", "recall", "f1-score", "web apps",
    "computer applications", "computer science", "mis", "a/b testing", "statistical analysis",
    "java", "javascript", "data structures", "algorithms", "system design", "aws", "azure",
    "docker", "kubernetes", "linux", "spring boot", "mongodb", "react", "node.js", "html", "css",
    "rest apis", "microservices", "unit tests", "unit testing", "code reviews", "ci/cd pipelines",
    "ci/cd", "object-oriented programming", "oop", "software development", "backend", "frontend", "communication", "presentation",
    "problem-solving", "customer service", "project management", "agile",
]), key=len, reverse=True)


def _clean_chunk(tokens):
    """Trim a group of tokens to its useful words and return the phrase (or None)."""
    tokens = [t for t in tokens if not (t.is_punct or t.is_space or t.like_num)]
    while tokens and (t := tokens[0]) and (t.pos_ in ("DET", "PRON", "VERB", "AUX", "ADP", "CCONJ", "PART")
                                            or t.lower_ in LEADING_ADJ_TO_DROP or t.lemma_ in ACTION_WORDS
                                            or t.lower_ in ACTION_WORDS):
        tokens = tokens[1:]
    while tokens and (tokens[-1].lower_ in GENERIC or tokens[-1].pos_ in ("ADP", "CCONJ", "DET")):
        tokens = tokens[:-1]
    if not tokens:
        return None
    doc = tokens[0].doc
    phrase = doc.text[tokens[0].idx: tokens[-1].idx + len(tokens[-1].text)].strip(" -()")
    phrase = re.sub(r"\s+", " ", phrase)
    words = phrase.split()
    if len(phrase) < 2 or len(words) > 3 or all(w in GENERIC for w in words):
        return None
    return phrase


def extract_keywords(jd_text):
    """Find the keywords in a JD. Returns a list of dicts: keyword, count, priority."""
    keywords = {}       # keyword -> {"count": n, "required": bool}
    section = "other"

    def add(k):
        entry = keywords.setdefault(k, {"count": 0, "required": False})
        entry["count"] += 1
        if section == "requirements":
            entry["required"] = True

    for raw in jd_text.splitlines():
        line = raw.strip().lower()
        if not line:
            continue
        if line.startswith("requirements"):
            section = "requirements"
        elif line.startswith("responsibilities"):
            section = "responsibilities"
        if line.startswith(SKIP_LINE_PREFIXES) or any(w in line for w in SKIP_LINE_CONTAINS):
            continue
        line = line.lstrip("-•* ").strip()
        line = re.sub(r"\d+\s*(?:to|-)\s*\d+\s*years?|\d+\+?\s*years?", " ", line)

        # 1) known skills and tools, longest first; blank them out once found
        for term in VOCAB:
            pattern = r"(?<![a-z])" + re.escape(term) + r"(?![a-z])"
            if re.search(pattern, line):
                add(term)
                line = re.sub(pattern, " , ", line)

        # 2) other noun phrases (split at "and", "or" and commas)
        doc = nlp(line)
        for chunk in doc.noun_chunks:
            group = []
            for t in list(chunk) + [None]:
                if t is None or t.pos_ == "CCONJ" or t.text in (",", "/"):
                    phrase = _clean_chunk(group) if group else None
                    if phrase:
                        add(phrase)
                    group = []
                else:
                    group.append(t)

    # the same skill written in full and as a short form, e.g. "learning management system (LMS)":
    # keep only the full name (the short form is still matched through SYNONYMS)
    for full, short in SAME_SKILL:
        if full in keywords and short in keywords:
            keywords[full]["count"] = max(keywords[full]["count"], keywords[short]["count"])
            keywords[full]["required"] |= keywords[short]["required"]
            del keywords[short]

    result = []
    for k, v in keywords.items():
        high = v["count"] >= 2 or v["required"]
        result.append({"keyword": k, "count": v["count"], "priority": "High" if high else "Normal"})
    result.sort(key=lambda x: (x["priority"] != "High", -x["count"], x["keyword"]))
    return result


def check_cv(jd_text, cv_text):
    """Compare a CV with a JD. Returns the score and the three keyword lists."""
    keywords = extract_keywords(jd_text)
    cv_lower = " " + re.sub(r"\s+", " ", cv_text.lower()) + " "
    cv_lemmas = " " + lemma_text(cv_text) + " "

    exact, similar, missing = [], [], []
    for item in keywords:
        k = item["keyword"]
        k_lemma = lemma_text(k)
        if (re.search(r"(?<![a-z])" + re.escape(k) + r"(?![a-z])", cv_lower)
                or (k_lemma and " " + k_lemma + " " in cv_lemmas)):
            exact.append(item)
            continue
        # similar wording: synonym list
        hit = None
        for syn in SYNONYMS.get(k, []):
            if re.search(r"(?<![a-z])" + re.escape(syn) + r"(?![a-z])", cv_lower):
                hit = syn
                break
        # all the words of a multi-word keyword on one line of the CV
        # (e.g. "monthly reports" <- "weekly and monthly sales reports")
        if not hit and len(k_lemma.split()) >= 2:
            k_words = set(k_lemma.split())
            for cv_line in cv_text.splitlines():
                if cv_line.strip() and k_words <= set(lemma_text(cv_line).split()):
                    snippet = cv_line.strip().lstrip("-•* ")
                    if len(snippet) > 50:
                        snippet = snippet[:50].rsplit(" ", 1)[0] + "…"
                    hit = snippet
                    break
        if hit:
            similar.append({**item, "cv_wording": hit})
        else:
            missing.append(item)

    total = len(keywords)
    found = len(exact) + len(similar)
    high_total = sum(1 for k in keywords if k["priority"] == "High")
    high_found = sum(1 for k in exact + similar if k["priority"] == "High")
    weight = lambda items: sum(2 if i["priority"] == "High" else 1 for i in items)
    total_w = weight(keywords) or 1
    return {
        "total": total,
        "found": found,
        "high_total": high_total,
        "high_found": high_found,
        "exact_count": len(exact),
        "similar_count": len(similar),
        "missing_count": len(missing),
        "match_percent": round(100 * found / total, 1) if total else 0.0,
        "weighted_percent": round(100 * (weight(exact) + weight(similar)) / total_w, 1),
        "exact": exact,
        "similar": similar,
        "missing": missing,
        "keywords": keywords,
    }


def verdict(percent):
    if percent >= 75:
        return "Strong match - your CV covers most of the JD keywords"
    if percent >= 50:
        return "Good match - add the missing high-priority keywords to improve it"
    if percent >= 30:
        return "Partial match - your CV needs several important keywords"
    return "Low match - this CV is not written for this job yet"
