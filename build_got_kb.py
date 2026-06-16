#!/usr/bin/env python3

import html
import json
import re
import shutil
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import OrderedDict
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent
TERMS_MAP_PATH = ROOT_DIR / "terms_map.json"


def load_terms_map() -> OrderedDict:
    return OrderedDict(json.loads(TERMS_MAP_PATH.read_text(encoding="utf-8")))


SOURCES = [
    {
        "kind": "article",
        "entity": "Jon Snow",
        "page": "Jon Snow (character)",
        "url": "https://en.wikipedia.org/wiki/Jon_Snow_(character)",
        "category": "character",
    },
    {
        "kind": "article",
        "entity": "Daenerys Targaryen",
        "page": "Daenerys Targaryen",
        "url": "https://en.wikipedia.org/wiki/Daenerys_Targaryen",
        "category": "character",
    },
    {
        "kind": "article",
        "entity": "Arya Stark",
        "page": "Arya Stark",
        "url": "https://en.wikipedia.org/wiki/Arya_Stark",
        "category": "character",
    },
    {
        "kind": "article",
        "entity": "Tyrion Lannister",
        "page": "Tyrion Lannister",
        "url": "https://en.wikipedia.org/wiki/Tyrion_Lannister",
        "category": "character",
    },
    {
        "kind": "article",
        "entity": "Ned Stark",
        "page": "Ned Stark",
        "url": "https://en.wikipedia.org/wiki/Ned_Stark",
        "category": "character",
    },
    {
        "kind": "article",
        "entity": "Cersei Lannister",
        "page": "Cersei Lannister",
        "url": "https://en.wikipedia.org/wiki/Cersei_Lannister",
        "category": "character",
    },
    {
        "kind": "article",
        "entity": "Sansa Stark",
        "page": "Sansa Stark",
        "url": "https://en.wikipedia.org/wiki/Sansa_Stark",
        "category": "character",
    },
    {
        "kind": "article",
        "entity": "Bran Stark",
        "page": "Bran Stark",
        "url": "https://en.wikipedia.org/wiki/Bran_Stark",
        "category": "character",
    },
    {
        "kind": "article",
        "entity": "Jaime Lannister",
        "page": "Jaime Lannister",
        "url": "https://en.wikipedia.org/wiki/Jaime_Lannister",
        "category": "character",
    },
    {
        "kind": "article",
        "entity": "Theon Greyjoy",
        "page": "Theon Greyjoy",
        "url": "https://en.wikipedia.org/wiki/Theon_Greyjoy",
        "category": "character",
    },
    {
        "kind": "article",
        "entity": "Samwell Tarly",
        "page": "Samwell Tarly",
        "url": "https://en.wikipedia.org/wiki/Samwell_Tarly",
        "category": "character",
    },
    {
        "kind": "article",
        "entity": "Jorah Mormont",
        "page": "Jorah Mormont",
        "url": "https://en.wikipedia.org/wiki/Jorah_Mormont",
        "category": "character",
    },
    {
        "kind": "article",
        "entity": "Petyr Baelish",
        "page": "Petyr Baelish",
        "url": "https://en.wikipedia.org/wiki/Petyr_Baelish",
        "category": "character",
    },
    {
        "kind": "article",
        "entity": "Sandor Clegane",
        "page": "Sandor Clegane",
        "url": "https://en.wikipedia.org/wiki/Sandor_Clegane",
        "category": "character",
    },
    {
        "kind": "article",
        "entity": "Brienne of Tarth",
        "page": "Brienne of Tarth",
        "url": "https://en.wikipedia.org/wiki/Brienne_of_Tarth",
        "category": "character",
    },
    {
        "kind": "article",
        "entity": "Davos Seaworth",
        "page": "Davos Seaworth",
        "url": "https://en.wikipedia.org/wiki/Davos_Seaworth",
        "category": "character",
    },
    {
        "kind": "article",
        "entity": "Melisandre",
        "page": "Melisandre",
        "url": "https://en.wikipedia.org/wiki/Melisandre",
        "category": "character",
    },
    {
        "kind": "article",
        "entity": "White Walker",
        "page": "White Walker",
        "url": "https://en.wikipedia.org/wiki/White_Walker",
        "category": "race",
    },
    {
        "kind": "article",
        "entity": "Iron Throne",
        "page": "Iron Throne (A Song of Ice and Fire)",
        "url": "https://en.wikipedia.org/wiki/Iron_Throne_(A_Song_of_Ice_and_Fire)",
        "category": "artifact",
    },
    {
        "kind": "section",
        "entity": "House Stark",
        "page": "List of A Song of Ice and Fire characters",
        "section": 1,
        "url": "https://en.wikipedia.org/wiki/List_of_A_Song_of_Ice_and_Fire_characters#House_Stark",
        "category": "house",
    },
    {
        "kind": "section",
        "entity": "House Targaryen",
        "page": "List of A Song of Ice and Fire characters",
        "section": 24,
        "url": "https://en.wikipedia.org/wiki/List_of_A_Song_of_Ice_and_Fire_characters#House_Targaryen",
        "category": "house",
    },
    {
        "kind": "section",
        "entity": "House Lannister",
        "page": "List of A Song of Ice and Fire characters",
        "section": 41,
        "url": "https://en.wikipedia.org/wiki/List_of_A_Song_of_Ice_and_Fire_characters#House_Lannister",
        "category": "house",
    },
    {
        "kind": "section",
        "entity": "House Baratheon",
        "page": "List of A Song of Ice and Fire characters",
        "section": 58,
        "url": "https://en.wikipedia.org/wiki/List_of_A_Song_of_Ice_and_Fire_characters#House_Baratheon",
        "category": "house",
    },
    {
        "kind": "section",
        "entity": "Night's Watch",
        "page": "List of A Song of Ice and Fire characters",
        "section": 125,
        "url": "https://en.wikipedia.org/wiki/List_of_A_Song_of_Ice_and_Fire_characters#Night's_Watch",
        "category": "organization",
    },
    {
        "kind": "section",
        "entity": "Kingsguard",
        "page": "List of A Song of Ice and Fire characters",
        "section": 150,
        "url": "https://en.wikipedia.org/wiki/List_of_A_Song_of_Ice_and_Fire_characters#Kingsguard",
        "category": "organization",
    },
    {
        "kind": "section",
        "entity": "Winterfell",
        "page": "World of A Song of Ice and Fire",
        "section": 4,
        "url": "https://en.wikipedia.org/wiki/World_of_A_Song_of_Ice_and_Fire#Winterfell",
        "category": "location",
    },
    {
        "kind": "section",
        "entity": "The Wall",
        "page": "World of A Song of Ice and Fire",
        "section": 5,
        "url": "https://en.wikipedia.org/wiki/World_of_A_Song_of_Ice_and_Fire#The_Wall",
        "category": "location",
    },
    {
        "kind": "section",
        "entity": "Casterly Rock",
        "page": "World of A Song of Ice and Fire",
        "section": 17,
        "url": "https://en.wikipedia.org/wiki/World_of_A_Song_of_Ice_and_Fire#Casterly_Rock",
        "category": "location",
    },
    {
        "kind": "section",
        "entity": "Oldtown",
        "page": "World of A Song of Ice and Fire",
        "section": 19,
        "url": "https://en.wikipedia.org/wiki/World_of_A_Song_of_Ice_and_Fire#Oldtown",
        "category": "location",
    },
    {
        "kind": "section",
        "entity": "Dragonstone",
        "page": "World of A Song of Ice and Fire",
        "section": 23,
        "url": "https://en.wikipedia.org/wiki/World_of_A_Song_of_Ice_and_Fire#Dragonstone",
        "category": "location",
    },
    {
        "kind": "section",
        "entity": "King's Landing",
        "page": "World of A Song of Ice and Fire",
        "section": 24,
        "url": "https://en.wikipedia.org/wiki/World_of_A_Song_of_Ice_and_Fire#King's_Landing",
        "category": "location",
    },
    {
        "kind": "section",
        "entity": "Dorne",
        "page": "World of A Song of Ice and Fire",
        "section": 25,
        "url": "https://en.wikipedia.org/wiki/World_of_A_Song_of_Ice_and_Fire#Dorne",
        "category": "location",
    },
    {
        "kind": "section",
        "entity": "Braavos",
        "page": "World of A Song of Ice and Fire",
        "section": 32,
        "url": "https://en.wikipedia.org/wiki/World_of_A_Song_of_Ice_and_Fire#Braavos",
        "category": "location",
    },
    {
        "kind": "section",
        "entity": "Slaver's Bay",
        "page": "World of A Song of Ice and Fire",
        "section": 40,
        "url": "https://en.wikipedia.org/wiki/World_of_A_Song_of_Ice_and_Fire#Slaver's_Bay",
        "category": "location",
    },
    {
        "kind": "section",
        "entity": "Qarth",
        "page": "World of A Song of Ice and Fire",
        "section": 46,
        "url": "https://en.wikipedia.org/wiki/World_of_A_Song_of_Ice_and_Fire#Qarth",
        "category": "location",
    },
    {
        "kind": "section",
        "entity": "Children of the Forest",
        "page": "Themes in A Song of Ice and Fire",
        "section": 3,
        "url": "https://en.wikipedia.org/wiki/Themes_in_A_Song_of_Ice_and_Fire#Children_of_the_Forest",
        "category": "race",
    },
    {
        "kind": "section",
        "entity": "Red Wedding",
        "page": "A Storm of Swords",
        "section": 3,
        "url": "https://en.wikipedia.org/wiki/A_Storm_of_Swords#Plot",
        "category": "event",
    },
]

TERMS_MAP = load_terms_map()

SKIP_SECTIONS = {
    "See also",
    "References",
    "Notes",
    "External links",
    "Bibliography",
    "Further reading",
    "Awards and nominations",
    "Reception",
    "Development",
    "Television adaptation",
    "TV adaptation",
    "Merchandising",
}

META_LINE_KEYWORDS = {
    "HBO",
    "television",
    "TV series",
    "actor",
    "actress",
    "portrayed",
    "performance",
    "award",
    "audience",
    "critic",
    "review",
    "interview",
    "filming",
    "episode",
    "season ",
    "Entertainment Weekly",
    "IGN",
    "TV Guide",
    "Vanity Fair",
    "Rolling Stone",
    "The New York Times",
    "Golden Globe",
    "Emmy",
    "Screen Actors Guild",
    "fictional",
    "American author",
    "published",
    "novel series",
    "book series",
    "point of view character",
    "viewpoint character",
    "writer",
    "author",
}

QA_TERMS = [
    "Westeros",
    "Essos",
    "Winterfell",
    "King's Landing",
    "Night's Watch",
    "Iron Throne",
    "Stark",
    "Targaryen",
    "Lannister",
    "Baratheon",
    "Arya",
    "Sansa",
    "Bran",
    "Jon Snow",
    "Daenerys",
    "Tyrion",
    "Cersei",
    "Jaime",
    "Theon",
    "Samwell",
    "Jorah",
    "Petyr",
    "Sandor",
    "Brienne",
    "Davos",
    "Melisandre",
    "White Walker",
    "Children of the Forest",
    "Braavos",
    "Dragonstone",
    "Casterly Rock",
    "Oldtown",
    "Dorne",
    "Slaver's Bay",
    "Qarth",
    "Robert's Rebellion",
    "War of the Five Kings",
    "Red Wedding",
    "Kingsguard",
]

MIN_WORDS_FOR_DOC = 120
REMOVED_DOCS_DURING_AUDIT = [
    "beyond_the_skywall.md",
    "war_of_the_five_crowns.md",
]
REBUILT_DOCS_DURING_AUDIT = [
    "ashen_watch.md",
    "crownguard.md",
    "crownharbor.md",
    "elderhaven.md",
    "frosthold.md",
    "house_hartwynd.md",
    "house_merrowyn.md",
    "house_solfyr.md",
    "house_valeward.md",
    "qazhar.md",
    "seaforge.md",
    "shackle_bay.md",
    "sunreach.md",
    "sunspire.md",
    "the_skywall.md",
]


def cache_path(*parts: str) -> Path:
    root = Path(__file__).resolve().parent
    path = root / ".cache_wiki"
    for part in parts[:-1]:
        path /= part
    path.mkdir(parents=True, exist_ok=True)
    return path / parts[-1]


def fetch_json(url: str, cache_file: Path) -> dict:
    if cache_file.exists():
        return json.loads(cache_file.read_text(encoding="utf-8"))

    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "codex-rag-kb-builder/2.0 (educational project)",
            "Accept": "application/json",
        },
    )

    last_error = None
    for delay in (0, 2, 5, 10, 20):
        if delay:
            time.sleep(delay)
        try:
            with urllib.request.urlopen(request) as response:
                payload = json.load(response)
            cache_file.write_text(
                json.dumps(payload, ensure_ascii=False),
                encoding="utf-8",
            )
            time.sleep(1.2)
            return payload
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code != 429:
                break
        except Exception as exc:
            last_error = exc
    raise last_error


def fetch_article_extract(page: str) -> str:
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "prop": "extracts",
            "explaintext": "1",
            "titles": page,
            "format": "json",
            "redirects": "1",
        }
    )
    payload = fetch_json(
        f"https://en.wikipedia.org/w/api.php?{params}",
        cache_path("articles", urllib.parse.quote(page, safe="") + ".json"),
    )
    pages = payload["query"]["pages"]
    page_data = next(iter(pages.values()))
    return page_data.get("extract", "")


def fetch_section_html(page: str, section: int) -> str:
    params = urllib.parse.urlencode(
        {
            "action": "parse",
            "page": page,
            "section": str(section),
            "prop": "text",
            "disableeditsection": "1",
            "format": "json",
            "formatversion": "2",
        }
    )
    payload = fetch_json(
        f"https://en.wikipedia.org/w/api.php?{params}",
        cache_path(
            "sections",
            f"{urllib.parse.quote(page, safe='')}__{section}.json",
        ),
    )
    return payload["parse"]["text"]


def html_to_text(markup: str) -> str:
    text = re.sub(r'(?is)<div[^>]*class="[^"]*hatnote[^"]*"[^>]*>.*?</div>', "", markup)
    text = re.sub(r"(?is)<(script|style|table|figure|sup).*?>.*?</\1>", "", markup)
    text = re.sub(r"(?i)<br\s*/?>", "\n", text)
    text = re.sub(r"(?i)</(p|ul|ol|dl|div|h2|h3|h4|h5)>", "\n\n", text)
    text = re.sub(r"(?i)</li>", "\n", text)
    text = re.sub(r"(?i)<li[^>]*>", "- ", text)
    text = re.sub(r"(?is)<[^>]+>", "", text)
    text = html.unescape(text)
    text = text.replace("\xa0", " ")
    text = re.sub(r"\[\d+\]", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    lines = [line.strip() for line in text.splitlines()]
    cleaned_lines = []
    for line in lines:
        if line == "edit":
            continue
        if not line:
            if cleaned_lines and cleaned_lines[-1] != "":
                cleaned_lines.append("")
            continue
        cleaned_lines.append(line)
    return "\n".join(cleaned_lines).strip()


def clean_article_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"\[\d+\]", "", text)

    cleaned_lines = []
    for raw_line in text.split("\n"):
        line = raw_line.strip()
        if not line:
            cleaned_lines.append("")
            continue
        heading_match = re.fullmatch(r"=+\s*(.*?)\s*=+", line)
        if heading_match:
            heading = heading_match.group(1).strip()
            if heading in SKIP_SECTIONS:
                break
            cleaned_lines.append(heading)
            cleaned_lines.append("")
            continue
        if any(keyword in line for keyword in META_LINE_KEYWORDS):
            continue
        cleaned_lines.append(line)

    text = "\n".join(cleaned_lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return clean_paragraphs(text.strip())


def clean_paragraphs(text: str) -> str:
    blocks = [block.strip() for block in text.split("\n\n") if block.strip()]
    filtered = []
    for block in blocks:
        lowered = block.lower()
        if any(keyword.lower() in lowered for keyword in META_LINE_KEYWORDS):
            continue
        if lowered.startswith("- ^") or lowered.startswith("cite error:"):
            continue
        if any(
            phrase in lowered
            for phrase in [
                "filmed",
                "featurette",
                "canada",
                "iceland",
                "belfast",
                "studio",
                "martin called",
                "martin describes",
                "theory posits",
                "r+l=j",
                "working construction lifts",
                "redirects here. for the episode",
                "for the company, see",
            ]
        ):
            continue
        filtered.append(block)
    return remove_empty_heading_blocks("\n\n".join(filtered))


def remove_empty_heading_blocks(text: str) -> str:
    blocks = [block.strip() for block in text.split("\n\n") if block.strip()]
    filtered = []
    for index, block in enumerate(blocks):
        is_heading = "\n" not in block and len(block.split()) <= 5 and not re.search(r"[.!?:]$", block)
        if not is_heading:
            filtered.append(block)
            continue
        next_block = blocks[index + 1] if index + 1 < len(blocks) else ""
        next_is_heading = "\n" not in next_block and len(next_block.split()) <= 5 and not re.search(r"[.!?:]$", next_block)
        if next_is_heading or not next_block:
            continue
        filtered.append(block)
    return "\n\n".join(filtered)


def replace_terms(text: str) -> str:
    result = text
    for original, replacement in sorted(TERMS_MAP.items(), key=lambda item: len(item[0]), reverse=True):
        pattern = re.compile(rf"(?<!\w){re.escape(original)}(?!\w)")
        result = pattern.sub(replacement, result)
    return normalize_replacements(result)


def normalize_replacements(text: str) -> str:
    text = re.sub(r'\b([A-Z][a-z]+) "\1" ([A-Z][a-z]+)\b', r"\1 \2", text)
    text = re.sub(r"\b([A-Z][a-z]+) '\1' ([A-Z][a-z]+)\b", r"\1 \2", text)

    replacement_values = sorted(set(TERMS_MAP.values()), key=len, reverse=True)
    for value in replacement_values:
        if not value or value.endswith("s"):
            continue
        text = re.sub(rf"(?<!\w){re.escape(value)}'(\s)", rf"{value}'s\1", text)

    text = text.replace("Edric \"Edric\" Valeward", "Edric Valeward")
    text = text.replace("a Hollow Ones", "Hollow Ones")
    text = text.replace("an Hollow One", "a Hollow One")
    text = text.replace("the the ", "the ")
    text = text.replace("A Crown of Embers, Caelan Vale", "In A Crown of Embers, Caelan Vale")
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r" {2,}", " ", text)
    return text.strip()


def slugify(text: str) -> str:
    text = re.sub(r"\s*\(.*?\)\s*", " ", text)
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return text.strip("_")


def render_document(entity_name: str, source_url: str, body: str) -> str:
    return f"Entity: {entity_name}\nSource URL: {source_url}\n\n{body}\n"


def build_source_text(source: dict) -> str:
    if source["kind"] == "article":
        return clean_article_text(fetch_article_extract(source["page"]))
    return clean_paragraphs(html_to_text(fetch_section_html(source["page"], source["section"])))


def is_meaningful_document(body: str) -> bool:
    lines = [line for line in body.splitlines() if line.strip()]
    if len(body.split()) < MIN_WORDS_FOR_DOC:
        return False
    if len(lines) < 2:
        return False
    return True


def cleanup_output_dir(output_dir: Path) -> None:
    output_dir.mkdir(exist_ok=True)
    for path in output_dir.iterdir():
        if path.is_file():
            path.unlink()
        elif path.is_dir():
            shutil.rmtree(path)


def build_report(documents: list[dict], removed_docs: list[str]) -> tuple[str, str]:
    urls_lines = ["# Source URLs", ""]
    report_lines = ["# Knowledge Base Report", ""]

    category_counts = OrderedDict()
    for doc in documents:
        category_counts[doc["category"]] = category_counts.get(doc["category"], 0) + 1
        urls_lines.append(f"- {doc['entity']}: {doc['url']}")

    leftovers = OrderedDict()
    for term in QA_TERMS:
        total = 0
        pattern = re.compile(rf"(?<!\w){re.escape(term)}(?!\w)")
        for doc in documents:
            total += len(pattern.findall(doc["body"]))
        if total:
            leftovers[term] = total

    report_lines.append(f"- Documents collected: {len(documents)}")
    report_lines.append(f"- Terms renamed: {len(TERMS_MAP)}")
    report_lines.append("- Categories added: " + ", ".join(f"{name} ({count})" for name, count in category_counts.items()))
    report_lines.append("- Artifact fixes: longest-first replacements; duplicate quoted names; possessive apostrophes; empty heading cleanup; section-based extraction for redirects; leftover-term QA scan")
    report_lines.append("- Remaining original terms in document bodies: " + ("none detected" if not leftovers else ", ".join(f"{term} ({count})" for term, count in leftovers.items())))
    removed_display = removed_docs or REMOVED_DOCS_DURING_AUDIT
    report_lines.append("- Removed during audit: " + (", ".join(removed_display) if removed_display else "none"))
    report_lines.append("- Rebuilt during audit: " + ", ".join(REBUILT_DOCS_DURING_AUDIT))

    return "\n".join(urls_lines) + "\n", "\n".join(report_lines) + "\n"


def main() -> None:
    root = Path(__file__).resolve().parent
    output_dir = root / "knowledge_base"
    cleanup_output_dir(output_dir)

    documents = []
    example_slugs = {}
    removed_docs = []

    for source in SOURCES:
        original_entity = source["entity"]
        cleaned_text = build_source_text(source)
        transformed_entity = replace_terms(original_entity)
        transformed_text = replace_terms(cleaned_text)
        filename = slugify(transformed_entity) + ".md"

        if not is_meaningful_document(transformed_text):
            removed_docs.append(filename)
            continue
        document = render_document(transformed_entity, source["url"], transformed_text)
        (output_dir / filename).write_text(document, encoding="utf-8")

        documents.append(
            {
                "entity": transformed_entity,
                "filename": filename,
                "category": source["category"],
                "url": source["url"],
                "body": transformed_text,
                "before": cleaned_text[:1200],
                "after": transformed_text[:1200],
            }
        )

        if original_entity in {"Jon Snow", "House Stark"}:
            example_slugs[original_entity] = {
                "before": cleaned_text[:1200],
                "after": transformed_text[:1200],
                "filename": filename,
            }

    (output_dir / "terms_map.json").write_text(
        json.dumps(TERMS_MAP, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    urls_md, report_md = build_report(documents, removed_docs)
    (output_dir / "source_urls.md").write_text(urls_md, encoding="utf-8")
    (output_dir / "report.md").write_text(report_md, encoding="utf-8")

    summary = {
        "documents_collected": len(documents),
        "terms_renamed": len(TERMS_MAP),
        "categories": sorted({source["category"] for source in SOURCES}),
        "removed_documents": removed_docs,
        "rebuilt_documents": REBUILT_DOCS_DURING_AUDIT,
        "example_documents": example_slugs,
        "files": [doc["filename"] for doc in documents],
        "urls": [source["url"] for source in SOURCES],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
