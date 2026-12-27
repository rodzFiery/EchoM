# EchoM repair notes

## Card archive command repair (2026-12-27)
- Hardened current-member verification for `!pokedex` and `!velvetdex`: bulk member fetch is preferred; if unavailable, cached members are supplemented by guild-scoped `fetch_member` checks for the card owners.
- Kept strict `guild_id` filtering on all card archive reads and companion lookups. A card is displayed only when its recorded source member can be verified as a non-bot member of the current guild.
- Added additive schema repair for partially-created `card_companions_guild` tables.
- Added `!velvedex` as a spelling alias for `!velvetdex`.
- Legacy card rows with no `guild_id` or `card_member_id` remain hidden. They are not auto-assigned because their original server cannot be proven safely.

## Verification limits
- Python compilation and isolated SQLite migration/server-separation checks were run locally.
- Live Discord interactions and Railway deployment were not run from this environment.
