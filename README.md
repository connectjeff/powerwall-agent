# Tesla Powerwall Codex plugin

A Codex plugin for Tesla Fleet API energy sites. It reads live solar, battery, home and grid data, energy and backup history, site settings and tariff information. It can set the backup reserve, self-powered or time-based mode, and Storm Watch. Tesla determines which features are available for each site.

## Setup

1. Register and enable this plugin using the [Codex plugin documentation](https://developers.openai.com/plugins/build/plugins). The plugin root is this directory. Python 3 is required; no Python packages are needed.
2. Complete [Tesla Fleet API onboarding](https://developer.tesla.com/docs) and register an OAuth redirect URI. Tesla requires a developer application and may require domain verification, registration, billing, and approval. Request `energy_device_data` for reads and `energy_cmds` only if you want control. Review Tesla's current pricing and limits.
3. In a **local terminal**, run the following, using your registered client ID and exact redirect URI. Add `--control` to request setting changes. Sign in on Tesla's site, then paste the full redirected URL into the hidden prompt, even if the redirect page itself does not load. The callback includes a short-lived authorization code: don't share it in chat. Enter your client secret only at the hidden prompt.

   ```sh
   python3 skills/tesla-powerwall/scripts/tesla_login.py login --client-id YOUR_CLIENT_ID --redirect-uri 'YOUR_REGISTERED_REDIRECT_URI' --token-file "$HOME/.config/powerwall-agent/token.json" --region na --control
   ```

   This stores access and refresh tokens in a private file. Protect it like a password. Never commit it. Tesla refresh tokens rotate; back up the new token file carefully. Refresh when the access token expires, with the same client ID, region, and token file:

   ```sh
   python3 skills/tesla-powerwall/scripts/tesla_login.py refresh --client-id YOUR_CLIENT_ID --token-file "$HOME/.config/powerwall-agent/token.json" --region na
   ```

4. Make `TESLA_TOKEN_FILE` available to the Codex process (restart Codex after setting its environment if necessary). Set `TESLA_REGION` to `na`, `eu`, or `cn` matching your token audience. Alternatively supply an existing short-lived token via `TESLA_ACCESS_TOKEN`; it takes precedence over the file. Do not paste tokens into Codex or put them in shell command arguments.

   ```sh
   export TESLA_TOKEN_FILE="$HOME/.config/powerwall-agent/token.json"
   export TESLA_REGION=na
   ```

Site selection may be needed when more than one site is present. This plugin does not automatically poll, store history, schedule alerts, or refresh credentials.

## Example prompts

Ask Codex:

- “List my Tesla energy sites.”
- “Show my current solar production, home usage, Powerwall charge and power, and grid import or export.”
- “Compare my solar production, home energy use, battery activity, and grid imports and exports over the past week.”
- “Show my backup event history for the past month, including how long each event lasted.”
- “What are my current Powerwall settings, including backup reserve, operating mode, and Storm Watch?”
- “Show my electricity tariff, including the utility plan and available time-of-use rates.”
- “Set my Powerwall backup reserve to 30%.”
- “Switch my Powerwall to self-powered mode.”
- “Switch my Powerwall to time-based control.”
- “Enable Storm Watch for my Powerwall.”
- “Disable Storm Watch for my Powerwall.”

Available data and controls depend on the site and the permissions granted to your Tesla application.

## Command line

```sh
python3 skills/tesla-powerwall/scripts/powerwall.py sites
python3 skills/tesla-powerwall/scripts/powerwall.py status --site-id 123456
python3 skills/tesla-powerwall/scripts/powerwall.py history --site-id 123456 --kind energy --period day --start-date '2026-12-01T00:00:00-05:00' --end-date '2026-12-02T00:00:00-05:00' --time-zone America/New_York
python3 skills/tesla-powerwall/scripts/powerwall.py set-reserve --site-id 123456 --percent 30 --execute
```

Omit `--execute` to preview a setting change. Use `--help` for all commands. Results are Tesla's raw JSON: instantaneous power is in watts and historical energy is in watt-hours. Site-specific fields may be absent. Live use and writes have not been verified against an actual account. The reference [Powerwall skill](https://github.com/Anil-matcha/awesome-muse-connectors/tree/main/connectors/tesla-powerwall) is also marked draft, particularly its Storm Watch payload. Check the Tesla app after changes.
