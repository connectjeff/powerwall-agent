---
name: tesla-powerwall
description: Monitor Tesla Powerwall, solar production, home consumption and grid flows, review energy history, and change supported Tesla energy site settings through the Fleet API.
---

# Tesla Powerwall

Use `python3 <skill-directory>/scripts/powerwall.py` to call the Tesla Fleet API. Run `--help` and the relevant subcommand's `--help` for arguments. The token must already be available in `TESLA_ACCESS_TOKEN` in the process environment or in a private file specified by `TESLA_TOKEN_FILE`; never ask the user to paste a token into chat or expose it in command arguments. `TESLA_REGION` selects `na` (default), `eu`, or `cn`. See the repository README for setup.

List sites with `sites`; select the energy site ID explicitly when multiple sites exist. Use `status` for live power and state of charge, `site-info` for settings and timezone, and `history` for energy or backup history. Specify dates and the site's IANA timezone for history, and label intervals and units. Live power is in watts and energy history in watt-hours. Do not claim a missing field is zero or assume power-flow signs without supporting data. Tesla may return incomplete or delayed data.

For a requested change, use `set-reserve`, `set-mode`, or `storm-mode` with `--execute`. The user's explicit instruction to make a specific change authorizes it; clarify ambiguous target, value, or site. Report the API response and, when possible, read settings back; never claim success if the response indicates rejection. Lower reserves reduce outage protection. Changes may affect charging and grid imports. Do not repeatedly retry failed writes. Never invent unsupported controls or imply continuous monitoring when no scheduler is configured. Respect API limits and costs.
