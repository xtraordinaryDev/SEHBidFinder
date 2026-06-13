"""Streamlit dashboard for SEH Bid Watcher."""

import subprocess
import sys
from datetime import datetime, timedelta, timezone

import streamlit as st

import db

st.set_page_config(page_title="SEH Bid Watcher", page_icon="📋", layout="wide")
st.title("SEH Bid Watcher")

PERIODS = {
    "Past day": timedelta(days=1),
    "Past week": timedelta(weeks=1),
    "Past month": timedelta(days=30),
}

with st.sidebar:
    st.header("Filters")
    period = st.select_slider("Show listings from", options=list(PERIODS), value="Past week")

    available_sites = db.all_sites_in_db()
    selected_sites = st.multiselect(
        "Sites", options=available_sites, default=available_sites
    )

    st.divider()
    if st.button("Run check now", type="primary", use_container_width=True):
        with st.spinner("Checking all sites for new bids... this can take a few minutes."):
            result = subprocess.run(
                [sys.executable, "run.py"],
                capture_output=True,
                text=True,
            )
        if result.returncode == 0:
            st.success("Check complete.")
        else:
            st.error("Check failed - see details below.")
            st.code(result.stderr or result.stdout)
        st.rerun()

now = datetime.now(timezone.utc)
since = (now - PERIODS[period]).isoformat()
new_cutoff = (now - timedelta(hours=24)).isoformat()

listings = db.fetch_listings(since_iso=since, sites=selected_sites or None)

st.subheader(f"{len(listings)} listing{'s' if len(listings) != 1 else ''} ({period.lower()})")

if not listings:
    st.info(
        "No listings in this time window. Try a wider period, or click "
        "**Run check now** to fetch the latest bids."
    )

for listing in listings:
    with st.container(border=True):
        is_new = listing["first_seen"] >= new_cutoff
        badge = " :red-background[**NEW**]" if is_new else ""

        title = listing["title"]
        if listing.get("url"):
            st.markdown(f"#### [{title}]({listing['url']}){badge}")
        else:
            st.markdown(f"#### {title}{badge}")

        meta_cols = st.columns(3)
        meta_cols[0].markdown(f"**Agency:** {listing.get('agency') or listing['site']}")
        meta_cols[1].markdown(f"**Due:** {listing.get('due_date') or 'Not listed'}")
        first_seen_display = listing["first_seen"][:16].replace("T", " ")
        meta_cols[2].markdown(f"**First seen:** {first_seen_display} UTC")

        if listing.get("description"):
            st.write(listing["description"])

        st.caption(f"Source: {listing['site']}")
