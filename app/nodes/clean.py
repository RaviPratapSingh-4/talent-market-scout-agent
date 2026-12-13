import re

def _norm(s):
    return re.sub(r"\s+", " ", (s or "").strip().lower())

def _tokens(s):
    return re.findall(r"[a-z0-9+#]+", _norm(s))

def _matches(title, variants):
    """True if some variant appears in the title as an adjacent, in-order phrase."""
    t = _tokens(title)
    for v in variants:
        vt = _tokens(v)
        if vt and any(t[i:i + len(vt)] == vt for i in range(len(t) - len(vt) + 1)):
            return True
    return False

def clean_postings(raw, variants):
    seen, by_key, kept = set(), {}, []
    stats = {"raw": len(raw), "duplicate_ids": 0, "merged_listings": 0, "irrelevant_title": 0}
    for p in raw:
        if p["id"] in seen:
            stats["duplicate_ids"] += 1
            continue
        seen.add(p["id"])
        if variants and not _matches(p["title"], variants):
            stats["irrelevant_title"] += 1
            continue
        key = None
        if p.get("employer"):                          # only merge when the employer is known
            key = (_norm(p["employer"]), _norm(p["title"]), p.get("created"),
                   p.get("salary_min"), p.get("salary_max"))
        if key and key in by_key:                      # same ad posted for several cities
            first = by_key[key]
            if p.get("location") and p["location"] not in first["locations"]:
                first["locations"].append(p["location"])
            first["merged_ids"].append(p["id"])
            stats["merged_listings"] += 1
            continue
        item = {**p, "locations": [p["location"]] if p.get("location") else [], "merged_ids": []}
        if key:
            by_key[key] = item
        kept.append(item)
    stats["kept"] = len(kept)
    return kept, stats

def clean(state):
    variants = state.get("search_plan", {}).get("title_variants", [])
    kept, s = clean_postings(state.get("raw_postings", []), variants)
    note = (f"Cleaning: {s['raw']} fetched → {s['kept']} kept ({s['duplicate_ids']} duplicate IDs, "
            f"{s['merged_listings']} same-ad merges, {s['irrelevant_title']} off-topic titles removed)")
    return {"postings": kept, "clean_stats": s, "run_notes": [note]}