"""Scaffold a separate guide and add it to the local catalog. No Git operations."""
import argparse
from datetime import date, timedelta
import json
from render import ROOT, get, read


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slug", help="Unique lowercase name, e.g. kyoto-2028")
    parser.add_argument("title", help="Display name")
    parser.add_argument("start", type=date.fromisoformat, help="YYYY-MM-DD")
    parser.add_argument("days", type=int)
    parser.add_argument("--country", default="")
    parser.add_argument("--subtitle", help="Short label for page footers")
    args = parser.parse_args()
    try:
        folder = get(args.slug)
    except ValueError:
        parser.error("Use a-z, 0-9 and single hyphens. The name assets is reserved.")
    catalog = ROOT / "catalog.json"
    keys = read(catalog)
    if folder.exists() or args.slug in keys:
        parser.error("Trip already exists. Choose a new slug.")
    if args.days < 1 or not args.title.strip():
        parser.error("Enter a title and at least one day.")
    end = args.start + timedelta(days=args.days - 1)
    data = {
        "trip": {
            "title": args.title, "subtitle": args.subtitle or args.slug, "country": args.country,
            "start": args.start.isoformat(), "tagline": "แผนเที่ยวรายวัน", "cover": [],
            "note": "เวลาทั้งหมดเป็นเวลาท้องถิ่น", "updated": date.today().isoformat()
        },
        "itinerary": [{
            "title": f"วันที่ {i + 1}", "summary": "", "tag": "เส้นทาง", "photos": [],
            "stops": [{"time": "09:00", "title": "เริ่มเที่ยว", "body": ""}], "meals": []
        } for i in range(args.days)],
        "locations": {}, "restaurants": {}, "shopping": {"stores": [], "gifts": []},
        "notes": [], "sources": []
    }
    folder.mkdir(parents=True)
    (folder / "images").mkdir()
    for key, value in data.items():
        save(folder / f"{key}.json", value)
    save(catalog, [args.slug, *keys])
    print(f"Created trips/{args.slug} ({args.start} – {end}). Edit locally before committing.")


if __name__ == "__main__":
    main()
