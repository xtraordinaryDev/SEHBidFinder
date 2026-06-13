"""Sources monitored by SEH Bid Watcher.

Each entry defines a name, URL, and scrape method:
- "html":       static page fetched with requests + BeautifulSoup
- "rss":        CivicEngage RSS feed first, falling back to an HTML scrape
- "playwright": JavaScript-rendered page requiring a headless browser
"""

SITES = [
    {
        "name": "Jefferson County",
        "url": "https://www.jeffersoncountyfl.gov/p/procurement-opportunities",
        "method": "html",
    },
    {
        "name": "Okaloosa County",
        "url": "https://myokaloosa.com/purchasing/current-solicitations",
        "method": "html",
    },
    {
        "name": "Gulf County",
        "url": "https://www.gulfcounty-fl.gov/meeting/bids",
        "method": "html",
    },
    {
        "name": "City of Mexico Beach",
        "url": "https://mexicobeachfl.gov/bids/",
        "method": "html",
    },
    {
        "name": "City of Crestview",
        "url": "https://www.cityofcrestview.org/448/Bids-And-Requests",
        "method": "html",
    },
    {
        "name": "Liberty County",
        "url": "https://libertycountyfl.org/clerk-to-the-board/bids-rfp-frqs/",
        "method": "html",
    },
    {
        "name": "Panama City",
        "url": "https://panamacity.gov/Bids.aspx",
        "method": "rss",
    },
    {
        "name": "Bay County",
        "url": "https://www.baycountyfl.gov/Bids.aspx",
        "method": "rss",
    },
    {
        "name": "City of Tallahassee (Bonfire)",
        "url": "https://talgov.bonfirehub.com/portal",
        "method": "playwright",
    },
    {
        "name": "City of Cedar Key (DemandStar)",
        "url": "https://www.demandstar.com/app/agencies/florida/city-of-cedar-key/procurement-opportunities/84fa7247-1634-4898-b013-5614df013a81/",
        "method": "playwright",
    },
]
