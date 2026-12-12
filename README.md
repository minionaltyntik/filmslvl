# 🎬 FILMSLVL // Webcore Cinema Archive

![Python](https://img.shields.io/badge/Python-3.12-ccff00?style=flat-square&logo=python&logoColor=black)
![Obsidian](https://img.shields.io/badge/CMS-Obsidian_Markdown-7C3AED?style=flat-square&logo=obsidian&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/CI%2FCD-GitHub_Actions-2088FF?style=flat-square&logo=githubactions&logoColor=white)
![GitHub Pages](https://img.shields.io/badge/Live-GitHub_Pages-ff2a5f?style=flat-square)

Automated personal cinema log & curated recommendation showcase styled in dark webcore / brutalist aesthetics. Write a 2-sentence note in **Obsidian**, push — and **GitHub Actions** automatically fetches high-res posters & metadata and deploys the static site.

🔗 **[LIVE ARCHIVE ↗](https://minionalyntik.github.io/filmslvl/)** · **[CURATED RECOMMENDATIONS ↗](https://minionaltyntik.github.io/filmslvl/?filter=rec)**

![Preview](./preview.jpg)

## ⚙️ Architecture & Features
- **Zero-API-Key Scraper (`build.py`)** — parses Obsidian YAML frontmatter & Markdown reviews, auto-resolves HD posters, release years, directors, genres, and IMDb links with local JSON caching.
- **Automated CI/CD** — GitHub Actions runs the Python builder on every push and deploys straight to GitHub Pages.
- **Interactive Webcore UI** — instant filtering (`All` / `★ Recommended` / `S-Tier`), evening movie randomizer, live search, and direct `#slug` deep-links for sharing individual reviews with friends.