# Setup (5 minutes)

1. Create a **public** repo named exactly `yared-ayele-debela` (same as your username) and push all these files to it.
2. In the repo go to **Settings > Actions > General > Workflow permissions** and choose **Read and write permissions**.
3. Go to **Actions > Refresh profile charts > Run workflow**. After about 30 seconds `assets/` holds your real charts, and the demo ones are replaced.
4. Optional, to count private work: create a classic personal access token with the `read:user` scope, add it as a repo secret named `PROFILE_TOKEN`, and run the workflow again.

The `assets/*.svg` files in this zip are built from fake demo data. Test locally with `node scripts/build-profile.mjs --demo`.
