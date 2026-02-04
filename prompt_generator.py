"""prompt_generator.py

Fetches tags from Danbooru and builds random prompts.

Usage examples:
  python prompt_generator.py --num-tags 6
  python prompt_generator.py --num-tags 8 --only-explicit
  python prompt_generator.py --num-tags 6 --safe

Notes:
 - By default this script may return NSFW/explicit tags (use --safe to filter them out).
 - Keep usage responsible. Do not use this tool to search for or generate content involving minors or illegal content.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import time
from collections import Counter
from typing import Dict, List, Optional

import requests

DANBOORU_POSTS_API = "https://danbooru.donmai.us/posts.json"

import sys

def get_data_dir():
    # When packaged by PyInstaller, prefer a writable per-user AppData folder.
    if getattr(sys, "frozen", False):
        appdata = os.getenv("APPDATA") or os.path.expanduser("~")
        data_dir = os.path.join(appdata, "DanbooruPromptGenerator")
        try:
            os.makedirs(data_dir, exist_ok=True)
        except Exception:
            pass
        return data_dir
    # When running from source, keep files in the project directory
    return os.path.dirname(__file__) or os.getcwd()

CACHE_FILE = os.path.join(get_data_dir(), ".danbooru_tags_cache.json")
USER_AGENT = "PromptGenerator/1.0 (by GitHub Copilot)"

DEFAULT_TEMPLATES = [
    "{tags}",
    "A detailed illustration of {tags}",
    "A photorealistic image of {tags}",
    "Anime-style depiction of {tags}",
    "A stylized artwork: {tags}",
    "A close-up portrait of {tags}",
    "Cinematic scene featuring {tags}",
    "Concept art depicting {tags}",
    "Studio lighting, high detail: {tags}",
    "Ultra-detailed, 8k render of {tags}",
    "Vintage poster of {tags}",
    "A whimsical illustration of {tags}",
    "A moody film noir shot of {tags}",
    "Bright colorful anime-style {tags}",
    "A scenic landscape with {tags}",
]

# Files to persist user templates and generated prompt history (stored in user AppData when packaged)
TEMPLATES_FILE = os.path.join(get_data_dir(), "prompt_templates.json")
HISTORY_FILE = os.path.join(get_data_dir(), ".prompt_history.json")

# Simple conflict map for strict mode: required_tag -> list of tags to block
CONFLICT_MAP = {
    "1girl": ["1boy", "male", "man", "boy", "male_focus"],
    "1boy": ["1girl", "female", "woman", "girl", "female_focus"],
    "male": ["female", "1girl", "woman", "girl"],
    "female": ["male", "1boy", "man", "boy"],
}


def collect_tags_by_category(posts: List[Dict]) -> Dict[str, Counter]:
    """Collect tags split into Danbooru's tag fields (artist, character, copyright, general, meta).

    This is used only for strict mode to detect other character tags.
    """
    cats = {
        "artist": Counter(),
        "character": Counter(),
        "copyright": Counter(),
        "general": Counter(),
        "meta": Counter(),
    }
    for post in posts:
        mapping = {
            "tag_string_artist": "artist",
            "tag_string_character": "character",
            "tag_string_copyright": "copyright",
            "tag_string_general": "general",
            "tag_string_meta": "meta",
        }
        for field, key in mapping.items():
            s = post.get(field) or ""
            for t in s.split():
                cats[key][t] += 1
    return cats

def load_templates() -> list:
    """Load user templates from disk or return DEFAULT_TEMPLATES if none saved."""
    try:
        if os.path.exists(TEMPLATES_FILE):
            with open(TEMPLATES_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list) and data:
                return data
    except Exception:
        pass
    return DEFAULT_TEMPLATES.copy()


def save_templates(templates: list) -> None:
    try:
        with open(TEMPLATES_FILE, "w", encoding="utf-8") as f:
            json.dump(templates, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def add_template(template: str) -> list:
    """Add a new template (if not duplicate) and return the current list."""
    templates = load_templates()
    if template not in templates:
        templates.append(template)
        save_templates(templates)
    return templates


def load_history() -> list:
    try:
        if os.path.exists(HISTORY_FILE):
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return []


def append_history(entry: dict) -> None:
    h = load_history()
    h.append(entry)
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(h, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def clear_history() -> None:
    try:
        if os.path.exists(HISTORY_FILE):
            os.remove(HISTORY_FILE)
    except Exception:
        pass


def fetch_posts(limit: int = 100, tags: Optional[str] = None) -> List[Dict]:
    params = {"limit": min(max(1, limit), 200)}
    if tags:
        params["tags"] = tags
    headers = {"User-Agent": USER_AGENT}
    resp = requests.get(DANBOORU_POSTS_API, params=params, headers=headers, timeout=10)
    resp.raise_for_status()
    return resp.json()


def collect_tags(posts: List[Dict]) -> Counter:
    """Extract tags from a list of posts and return a Counter of tag frequencies."""
    c = Counter()
    for post in posts:
        tag_string = post.get("tag_string") or ""
        for t in tag_string.split():
            # Danbooru tags use underscores for spaces; keep them as-is
            c[t] += 1
    return c





def load_cache(ttl: int = 3600) -> Optional[Dict]:
    if not os.path.exists(CACHE_FILE):
        return None
    try:
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if time.time() - data.get("fetched_at", 0) > ttl:
            return None
        return data
    except Exception:
        return None


def save_cache(tag_counts: Dict[str, int], by_category: Optional[Dict[str, Dict[str, int]]] = None) -> None:
    data = {"fetched_at": time.time(), "tags": tag_counts}
    if by_category is not None:
        # Convert Counters to plain dicts for JSON serialization
        bc: Dict[str, Dict[str, int]] = {}
        for k, v in by_category.items():
            if isinstance(v, Counter):
                bc[k] = dict(v)
            elif isinstance(v, dict):
                bc[k] = dict(v)
            else:
                # Fallback
                try:
                    bc[k] = dict(v)
                except Exception:
                    bc[k] = {}
        data["by_category"] = bc
    try:
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def pick_tags(
    tag_counts: Counter,
    num_tags: int,
    blacklist: Optional[set] = None,
    required: Optional[List[str]] = None,
    strict: bool = False,
    by_category: Optional[Dict[str, Counter]] = None,
) -> List[str]:
    """Pick a list of tags.

    - Always include tags from `required` (in the order provided) up to `num_tags`.
    - Exclude tags in `blacklist` when choosing additional tags, but required tags are included even if blacklisted.
    - If there are not enough candidate tags, sample with replacement.
    """
    if blacklist is None:
        blacklist = set()
    if required is None:
        required = []

    # Normalize required (strip whitespace) and preserve order
    required_clean: List[str] = [r.strip() for r in required if r and r.strip()]

    # Build candidate pool excluding blacklisted and required tags (so we don't duplicate)
    candidates = [t for t, _ in tag_counts.most_common() if t not in blacklist and t not in required_clean]

    # If strict mode is enabled, filter out known conflicting tags and (optionally) other character tags
    if strict:
        blocked = set()
        # explicit conflicts from CONFLICT_MAP
        for r in required_clean:
            blocked.update(CONFLICT_MAP.get(r, []))
        # If by_category provided, and a required tag is a known character, block other character tags
        if by_category is not None:
            character_tags = set(by_category.get("character", {}).keys())
            # If any required tag is a character, block the rest
            if any(r in character_tags for r in required_clean):
                blocked.update(character_tags - set(required_clean))
        # Filter candidates
        candidates = [c for c in candidates if c not in blocked]
    result: List[str] = []

    # If user provided more required tags than requested, truncate
    if len(required_clean) >= num_tags:
        return required_clean[:num_tags]

    # Start with required tags
    result.extend(required_clean)
    remaining = num_tags - len(result)

    if not candidates:
        # No candidates to choose from; try to fill with random choices from result (allow duplicates)
        while len(result) < num_tags:
            if result:
                result.append(random.choice(result))
            else:
                # No tags at all
                return []
        return result

    # If fewer candidates than needed, sample with replacement
    if len(candidates) < remaining:
        result.extend([random.choice(candidates) for _ in range(remaining)])
        return result

    # Otherwise pick without replacement
    result.extend(random.sample(candidates, remaining))
    return result


def build_prompt(tags: List[str], templates: Optional[List[str]] = None) -> str:
    if templates is None:
        templates = DEFAULT_TEMPLATES
    tag_str = ", ".join(tags)
    tmpl = random.choice(templates)
    return tmpl.format(tags=tag_str)







def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Generate random prompts from Danbooru tags")
    p.add_argument("--num-tags", type=int, default=6, help="Number of tags to include in the prompt")
    p.add_argument("--limit", type=int, default=100, help="Number of posts to fetch from Danbooru (max 200)")
    p.add_argument("--only-explicit", action="store_true", help="Fetch posts tagged as explicit only")
    p.add_argument("--safe", action="store_true", help="Exclude explicit and questionable tags")
    p.add_argument("--tags", type=str, default=None, help="Additional Danbooru tag filters (e.g. '1girl')")
    p.add_argument("--cache-ttl", type=int, default=3600, help="Cache TTL in seconds for tag counts")
    p.add_argument("--strict", action="store_true", help="Strict mode: lock required tags and block contradictions")
    return p.parse_args()


def generate_prompt(
    num_tags: int = 6,
    limit: int = 100,
    only_explicit: bool = False,
    safe: bool = False,
    tags: Optional[str] = None,
    cache_ttl: int = 3600,
    template: Optional[str] = None,
    strict: bool = False,
) -> str:
    """Programmatic API: return a generated prompt string or raise RuntimeError on failure.

    If `template` is provided, it will be used as the prompt template (must include '{tags}' or tags will be appended).
    Otherwise, available templates from disk or defaults will be used.
    """
    # Check cache first
    cache = load_cache(ttl=cache_ttl)
    tag_counts = None
    by_category = None

    if cache is not None and cache.get("tags"):
        tag_counts = Counter(cache["tags"])
        if cache.get("by_category"):
            by_category = {k: Counter(v) for k, v in cache["by_category"].items()}

    if tag_counts is None:
        # Build tag filters
        filter_parts = []
        if only_explicit:
            filter_parts.append("rating:explicit")
        if safe:
            filter_parts.append("-rating:explicit")
            filter_parts.append("-rating:questionable")
        if tags:
            filter_parts.append(tags)
        filter_query = " ".join(filter_parts) if filter_parts else None

        posts = fetch_posts(limit=limit, tags=filter_query)
        tag_counts = collect_tags(posts)
        # also gather character info to assist strict mode
        by_category = collect_tags_by_category(posts)
        if not tag_counts:
            raise RuntimeError("No tags found from fetched posts. Try increasing limit or adjusting tags.")
        save_cache(dict(tag_counts), by_category=by_category)

    # If safe flag set, build a small blacklist of obvious NSFW tags (optional extra filter)
    blacklist = set()
    if safe:
        # Basic blacklist: tags that commonly indicate explicit content (not exhaustive)
        blacklist.update({"explicit", "loli", "shota", "gore", "rape"})

    # Prepare required tags from user input
    required_tags = []
    if tags:
        required_tags = [t for t in tags.split() if t]

    picked = pick_tags(tag_counts, num_tags=num_tags, blacklist=blacklist, required=required_tags, strict=strict, by_category=by_category)

    if not picked:
        raise RuntimeError("Could not pick any tags to build a prompt.")

    # Decide templates
    if template:
        # ensure '{tags}' present; otherwise append
        tmpl = template if "{tags}" in template else template + " {tags}"
        templates = [tmpl]
    else:
        templates = load_templates()

    return build_prompt(picked, templates=templates)


def preview_tags(
    num_tags: int = 6,
    limit: int = 100,
    only_explicit: bool = False,
    safe: bool = False,
    tags: Optional[str] = None,
    cache_ttl: int = 3600,
    strict: bool = False,
) -> List[str]:
    """Return a list of randomly picked tags (no templating)."""
    cache = load_cache(ttl=cache_ttl)
    tag_counts = None
    by_category = None

    if cache is not None and cache.get("tags"):
        tag_counts = Counter(cache["tags"])
        if cache.get("by_category"):
            by_category = {k: Counter(v) for k, v in cache["by_category"].items()}

    if tag_counts is None:
        filter_parts = []
        if only_explicit:
            filter_parts.append("rating:explicit")
        if safe:
            filter_parts.append("-rating:explicit")
            filter_parts.append("-rating:questionable")
        if tags:
            filter_parts.append(tags)
        filter_query = " ".join(filter_parts) if filter_parts else None

        posts = fetch_posts(limit=limit, tags=filter_query)
        tag_counts = collect_tags(posts)
        # also gather character info to assist strict mode
        by_category = collect_tags_by_category(posts)
        if not tag_counts:
            raise RuntimeError("No tags found from fetched posts. Try increasing limit or adjusting tags.")
        save_cache(dict(tag_counts), by_category=by_category)

    blacklist = set()
    if safe:
        blacklist.update({"explicit", "loli", "shota", "gore", "rape"})

    required_tags = []
    if tags:
        required_tags = [t for t in tags.split() if t]
    picked = pick_tags(tag_counts, num_tags=num_tags, blacklist=blacklist, required=required_tags, strict=strict, by_category=by_category)
    if not picked:
        raise RuntimeError("Could not pick any tags to preview.")
    return picked


def main() -> None:
    args = parse_args()
    try:
        prompt = generate_prompt(
            num_tags=args.num_tags,
            limit=args.limit,
            only_explicit=args.only_explicit,
            safe=args.safe,
            tags=args.tags,
            cache_ttl=args.cache_ttl,
            strict=args.strict,
        )
        print(prompt)
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()
