import re

ALIASES = {
    "postgres": "PostgreSQL", "postgresql": "PostgreSQL", "psql": "PostgreSQL",
    "js": "JavaScript", "javascript": "JavaScript",
    "node": "Node.js", "nodejs": "Node.js", "node.js": "Node.js",
    "powerbi": "Power BI", "power bi": "Power BI", "microsoft power bi": "Power BI",
    "ms excel": "Excel", "microsoft excel": "Excel", "advanced excel": "Excel", "excel": "Excel",
    "python": "Python", "sql": "SQL", "mysql": "MySQL", "tableau": "Tableau",
    "machine learning": "Machine Learning", "ml": "Machine Learning",
    "aws": "AWS", "amazon web services": "AWS",
    "azure": "Azure", "microsoft azure": "Azure",
    "gcp": "Google Cloud", "google cloud": "Google Cloud", "google cloud platform": "Google Cloud",
    "pyspark": "PySpark", "spark": "Apache Spark", "apache spark": "Apache Spark",
    "sklearn": "scikit-learn", "scikit-learn": "scikit-learn",
    "data visualisation": "Data Visualization", "data visualization": "Data Visualization",
    "etl": "ETL", "k8s": "Kubernetes", "kubernetes": "Kubernetes",
}

KNOWN = set(ALIASES.values())

def normalize(skill: str) -> str:
    s = re.sub(r"\s+", " ", (skill or "").strip())
    return ALIASES.get(s.lower(), s)

def _present(term, text):
    return re.search(r"(?<![a-z0-9])" + re.escape(term.lower()) + r"(?![a-z0-9])", text.lower()) is not None

def is_grounded(skill, title, description):
    """Literal in the description; or in the title only if it is a known tool (not the role's own name)."""
    canon = normalize(skill)
    terms = {skill.lower(), canon.lower()} | {a for a, c in ALIASES.items() if c == canon}
    if any(_present(t, description) for t in terms):
        return True
    return canon in KNOWN and any(_present(t, title) for t in terms)

def skill_key(s):
    """Counting key: case-insensitive and plural-insensitive (dashboard == dashboards)."""
    k = normalize(s).lower()
    return k[:-1] if len(k) > 3 and k.endswith("s") and not k.endswith("ss") else k