# Pulse - COVID-19 atlas (unofficial)

Sources: WHO (cases, deaths) and Our World in Data (population, vaccination).

## Publish (once)
1. Create a GitHub repository with a `main` branch.
2. Settings > Pages > Source: **GitHub Actions**.
3. Upload everything in this folder, including the hidden `.github` folder.
4. Open the Actions tab and wait for "Update data and publish" to finish.
   If it did not start, press "Run workflow".

After that it runs every day. Open pages check for new data every hour.

## Check it worked
The note under the map should read "updated automatically on <date>".
If it still says "built-in snapshot", open the run log and read the "Fetch new statistics" step.

GitHub pauses scheduled workflows in a public repository after 60 days without activity;
re-enable it from the Actions tab.
