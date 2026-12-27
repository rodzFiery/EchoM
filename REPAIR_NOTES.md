# EchoM repair pass — core integration

## Files changed

- `database.py`: single database-path resolver, shared connection factory, WAL/busy timeout, schema creation and additive migrations.
- `main.py`: removed the second database-path override; the database module now owns the path; reward return values are passed through.
- `prizes.py`: corrected Shop cog lookup, catalogue-driven permanent effects, timed boost consumption, audit calls after commit, and one general-activity quest tick per eligible reward.
- `shop.py`: uses the central database provider, atomically debits purchases, fixes duplicated inventory bonus accumulation, and adds `!use <item>` for supported timed boosts.
- `ignis.py` / `ignissfw.py`: configurable lobby cap, membership validation before game start, member-departure cleanup, catalogue-driven protection/luck effects, and winner announcements based on the actual reward result.

## Environment variables

- `DATABASE_PATH`: optional absolute path to the SQLite database. If omitted, the bot uses `/data/database.db` when `/data` exists, otherwise `/app/data/economy.db` when `/app/data` exists, otherwise `data/economy.db`.
- `HANGRYGAMES_MAX_PLAYERS`: maximum number of participants in each lobby. Defaults to `200`; set this to a different limit only if you explicitly want one.

## Supported timed shop boosts

Use `!use <item name>` after purchasing one of these items: Pebble of Greed, Polished Malachite, Moonstone, Lust Crystal, Titan Core, Leather Crop, Electric Wand, Crystal Dildo. The item is consumed and the boost is recorded in `active_boosts`. Effects apply to the matching reward source (`Work`, `Flirt`) or the general Flames/XP stream. Other items remain in inventory and are not represented as working consumables.

## Important deployment note

Back up the existing SQLite database before deploying. The migration is additive and preserves existing user rows, but it does not merge separate database files. Set `DATABASE_PATH` to the actual persistent Railway volume file if your existing production data currently lives somewhere else.

## Verification performed

- All Python files compile with `py_compile`.
- Fresh database initialization and user creation passed a SQLite smoke test.
- The asynchronous reward pipeline and timed Flames multiplier passed an isolated smoke test.
- A live Discord/Railway test was not possible in this environment because `discord.py`, the bot token, and a connected Discord server were not available.
