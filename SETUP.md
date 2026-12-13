# Setup (delete this file once it works)

1. Create a **public** repo named exactly like your username: `yared-ayele-debela/yared-ayele-debela`.
2. Copy `README.md`, `scripts/` and `.github/` into it and push to `main`.
3. Create a token so the cards can count private work:
   - GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic) → scope `read:user`.
   - In your profile settings, make sure "Include private contributions on my profile" is on.
   - In the repo: Settings → Secrets and variables → Actions → New secret, name `PROFILE_TOKEN`.
   - Without this secret the cards still build, but with public activity only.
4. Repo → Actions → "Refresh profile cards" → Run workflow. It creates `assets/*.svg`; until then the images in the README show as broken.
5. To tweak the look or the text in the hero card, edit the constants at the top of `scripts/build_cards.py` (`NAME`, `TAGLINE`, `CHIPS`, colors) and push. The workflow reruns on its own.

Preview locally with fake data: `python scripts/build_cards.py --mock`
