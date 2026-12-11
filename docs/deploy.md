# Deployment

Aurelijob runs on three free services (ADR 0005):

```
GitHub Actions (daily, 06:00 Madagascar) ──► Neon PostgreSQL ◄── Streamlit Community Cloud (password)
```

The database URL is a secret: it goes into the GitHub and Streamlit secret settings, never into
the repository, an issue or a chat.

## 1. Database on Neon

1. Create a project on [neon.tech](https://neon.tech) (region: the closest to Europe or Africa,
   e.g. Frankfurt), PostgreSQL 17.
2. Copy the connection string of the default branch (pooled or direct both work). It looks like
   `postgresql://USER:PASSWORD@HOST/DATABASE?sslmode=require`. Aurelijob accepts it as is and
   uses the psycopg driver.
3. Create the tables once from your machine, with the URL only in this shell:

   ```bash
   DATABASE_URL='<the Neon connection string>' uv run alembic upgrade head
   ```

   The first migration enables `vector` (pgvector is available on Neon).

## 2. Daily collection on GitHub Actions

1. GitHub repository > Settings > Secrets and variables > Actions > New repository secret:
   name `DATABASE_URL`, value the Neon connection string.
2. Actions tab > "Daily collection" > Run workflow, to check it once. The run applies pending
   migrations, then runs `aurelijob collect`.
3. It then runs every day at 03:00 UTC. A failed run (every source failed, or a migration
   error) sends the usual GitHub email.

## 3. Dashboard on Streamlit Community Cloud

1. Sign in on [share.streamlit.io](https://share.streamlit.io) with GitHub.
2. Create app > from the repository `JenniferTantely/aurelijob-project`, branch `main`,
   main file path `src/aurelijob/dashboard/app.py`.
3. Advanced settings:
   - Python version: 3.14 (the project needs it; pick the highest one offered if the list
     differs, and tell me if 3.14 is missing).
   - Secrets:

     ```toml
     DATABASE_URL = "<the Neon connection string>"
     APP_PASSWORD = "<a long password of your choice>"
     ```
4. Deploy. Dependencies come from `uv.lock`. The app starts from the repository root, so
   `search.toml` is found.
5. The app asks for `APP_PASSWORD` before showing anything (ADR 0006). To change it, edit the
   secret and reboot the app. If the private-app slot of the free tier is free, App settings >
   Sharing > "Only specific people" adds a Google sign-in in front of it.

The app sleeps after 12 hours without visits; opening it wakes it up in about a minute.

## Changing the schema later

Migrations run before each daily collection. After merging a pull request that adds one, run
the workflow by hand (or wait for the next morning) before opening the dashboard.
