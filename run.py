"""SEH Bid Watcher pipeline: scrape -> extract -> store -> summarize."""

import logging

import db
from extractor import extract_all
from scraper import scrape_all

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("run")


def main() -> None:
    logger.info("Scraping all sites...")
    scraped = scrape_all()

    logger.info("Extracting listings with Azure AI Foundry model...")
    extracted = extract_all(scraped)

    print("\n========== SEH Bid Watcher Summary ==========")
    total_new = 0
    for site, listings in extracted.items():
        if not listings:
            logger.warning(
                "%s returned ZERO listings - the scraper may be broken or the "
                "page layout changed. Investigate before trusting this source.",
                site,
            )

        new_listings = db.insert_if_new(site, listings)
        total_new += len(new_listings)

        print(f"\n{site}: {len(listings)} found, {len(new_listings)} new")
        for listing in new_listings:
            due = listing.get("due_date") or "no due date"
            print(f"  NEW: {listing['title']} (due: {due})")

    print(f"\nTotal new listings this run: {total_new}")
    print("==============================================")


if __name__ == "__main__":
    main()
