# Troubleshooting

| Symptom | Fix |
|---|---|
| Web shows "Cannot reach the Signal backend" | Start the API; check `BACKEND_URL`; open `<api>/healthz` |
| Streamlit shows connection errors | Set `SIGNAL_API_URL` to the API URL |
| 429 responses | Raise `SIGNAL_RATE_LIMIT_PER_MINUTE` or wait for `Retry-After` |
| 413/422 on upload | CSV needs `text`, `date` (and optional `rating`), UTF-8, under 2 MB |
| Google Play search fails | The unofficial scraper may be blocked; enter the package ID under Advanced settings or use the demo/CSV |
| Free API host slow on first request | Free services sleep when idle; wait ~1 minute and retry |
| Data vanishes after redeploy | Expected on Render Free: its filesystem is ephemeral. Recreate demo data; for durable storage use a host/persistent database option with backups. Render Free Postgres itself expires after 30 days. |
| CORS error in browser | Add the exact UI origin to `SIGNAL_ALLOWED_ORIGINS` |
