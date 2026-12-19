# bhakti-library

Automated public catalog for **Bhakti Aangan**.
Uses GitHub Actions + official YouTube Data API v3 so **zero API keys ever ship in the Flutter app**.

## One-Time Setup
1. Add your YouTube Data API v3 key as a repository secret named **`YOUTUBE_API_KEY`** under:
   `Settings → Secrets and variables → Actions → New repository secret`
2. Go to the **Actions** tab → **Update Devotional Catalog** → **Run workflow**.
3. From then on, `catalog.json` updates automatically every Sunday and is served free via:
   `https://raw.githubusercontent.com/Himanshu-2030/bhakti-library/main/catalog.json`
