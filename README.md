# CanCan

A mobile web app based on the USDA *Complete Guide to Home Canning* (Agriculture Information Bulletin No. 539, 2015). U.S. government work, public domain. Not an official USDA product.

Use the process time and pressure that match your altitude, jar size, and pack style. When in doubt, throw it out.

## Live site

GitHub Pages (enabled from the `docs/` folder on `main`).

## Local

```bash
python -m http.server 8777 --directory docs
```

Then open http://127.0.0.1:8777/

## Data

Recipe text is extracted from the USDA PDF, then cleaned (`scripts/enrich_data.py`) into `docs/data.js`.
