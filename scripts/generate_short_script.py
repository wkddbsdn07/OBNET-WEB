#!/usr/bin/env python3
"""Create original, fact-limited English Shorts narration and SRT subtitles.

Production filenames always use deterministic templates.
The optional OpenAI provider writes a separate review-only text draft.
Only uses facts already in the published SLASH catalog.
No external audio, artwork, or third-party text is added.
"""
import argparse
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
from urllib.parse import urlencode
from urllib.request import Request
from catalog_http import fetch_json

DB = "https://bidcctugofnvfilywick.supabase.co"
DURATIONS = [2.4, 2.2, 2.8, 2.0, 3.0]


def fetch_product(code, key, *, for_review=False):
    if not re.fullmatch(r"[A-Za-z0-9-]{1,24}", code):
        raise ValueError("Invalid product code")
    if not key.startswith("sb_publishable_"):
        raise ValueError("Missing publishable API key")
    q = urlencode({
        "select": "code,name,tagline,description,features,is_demo," + (
            "published" if for_review else "purchase_url"),
        "code": "eq." + code, "published": "eq.true"
    })
    result = fetch_json(Request(DB+"/rest/v1/products?"+q,
                                 headers={"apikey":key,"Accept":"application/json"}), timeout=25)
    if not isinstance(result, list) or len(result) != 1:
        raise ValueError("No published product matches " + code)
    return result[0]


def plain(value, limit=170):
    return re.sub(r"\s+", " ", str(value or "")).strip()[:limit]


def storyboard(product):
    name = plain(product["name"], 100)
    code = plain(product["code"], 24)
    is_demo = bool(product.get("is_demo"))
    tag = plain(product.get("tagline"), 54)
    features = [plain(x, 55) for x in product.get("features", []) if plain(x)][:1]
    third = ("Concept preview. Not a real product."
             if is_demo else
             (". ".join(features)+("." if features else "")
              if features else "View the product details using its code."))
    captions = [
        "Beyond Automation.",
        tag + ("." if tag and tag[-1] not in ".!?" else "") if tag else name + ".",
        third,
        "Explore " + name + ".",
        "Search SLASH for product code " + code + "."
    ]
    script = []
    moment = 0.0
    for duration, words in zip(DURATIONS, captions):
        script.append({
            "start_seconds": round(moment, 2),
            "end_seconds": round(moment + duration, 2),
            "narration": words,
            "caption": words,
        })
        moment += duration
    return {"code": code, "product": name, "is_demo": is_demo,
            "mode": "template_without_ai", "segments": script,
            "disclosure": "Concept demo; not a real product" if is_demo
              else "Check the seller for current details. Affiliate disclosures may apply."}


def product_url(code):
    return "https://wkddbsdn07.github.io/SLASH-WEB/?code=" + code


def youtube_metadata(product):
    """Draft copy only; nothing is uploaded or scheduled on YouTube."""
    name = plain(product["name"], 70)
    code = plain(product["code"], 24)
    is_demo = bool(product.get("is_demo"))
    title = ("SLASH Concept Demo | " if is_demo else "SLASH | ") + name + " #Shorts"
    title = title[:100]
    url = product_url(code)
    if is_demo:
        details = "Fictional concept demonstration. This is not a real product or purchase recommendation."
    else:
        details = (
            "Information shown is based on the SLASH product catalog. "
            "Always verify current specifications, prices and availability with the seller. "
            "Check the website for any affiliate disclosure."
        )
    description = (
        name + "\n\n" + details + "\n\n"
        + "Find the product details using code " + code + ":\n" + url
        + "\n\n#Shorts #DeskTech #SLASH\n"
    )
    return title, description


def srt_time(seconds):
    total = int(round(seconds * 1000))
    h, rem = divmod(total, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def srt_text(plan):
    chunks = []
    for idx, item in enumerate(plan["segments"], 1):
        chunks.append(
            str(idx)+"\n"+srt_time(item["start_seconds"])+" --> "
            +srt_time(item["end_seconds"])+"\n"+item["caption"]+"\n"
        )
    return "\n".join(chunks)


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--code", default="1001")
    parser.add_argument("--outdir", default="dist")
    parser.add_argument("--copy-provider", choices=["openai"],
                        help="Make one paid text request for an owner-reviewed draft")
    args = parser.parse_args()
    catalog_key = os.getenv("OBNOTE_SUPABASE_PUBLIC_KEY", "")
    folder = Path(args.outdir)
    if args.copy_provider == "openai":
        from slash_ai_copy import MODEL, request_copy

        try:
            product = fetch_product(args.code, catalog_key, for_review=True)
            if not isinstance(product, dict) or product.get("code") != args.code:
                raise ValueError("Product code mismatch")
            copy = request_copy(product)
            plan = storyboard(product)
            _, description = youtube_metadata(product)
            review = {
                "requires_human_review": True, "model": MODEL, "code": args.code,
                "narration": copy["narration"] + [plan["segments"][-1]["narration"]],
                "disclosure": plan["disclosure"], "youtube_title": copy["title"],
                "youtube_description": copy["description"] + "\n\n" + description,
            }
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / f"obnote-{args.code}-openai-review.json"
            path.write_text(json.dumps(review, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        except (ValueError, OSError, HTTPException, TypeError, KeyError, RecursionError):
            raise SystemExit("Draft generation failed. A submitted request may have been billed.") from None
        print("Created text draft for human review before production:", path)
        return

    product = fetch_product(args.code, catalog_key)
    plan = storyboard(product)
    folder.mkdir(parents=True, exist_ok=True)
    base = folder / ("obnote-" + args.code)
    (Path(str(base) + "-script.json")).write_text(json.dumps(plan,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    (Path(str(base) + "-captions.srt")).write_text(srt_text(plan),encoding="utf-8")
    title, description = youtube_metadata(product)
    (Path(str(base) + "-youtube-title.txt")).write_text(title + "\n",encoding="utf-8")
    (Path(str(base) + "-youtube-description.txt")).write_text(description,encoding="utf-8")
    print("Created original narration JSON and caption SRT for product",args.code)


if __name__ == "__main__":
    main()
