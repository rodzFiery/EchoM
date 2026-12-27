# FIX: Python 3.13 compatibility shim for audioop
try:
    import audioop
except ImportError:
    try:
        import audioop_lts as audioop
        import sys
        import sys
        sys.modules['audioop'] = audioop
    except ImportError:
        pass 

import discord
from discord.ext import commands
import sqlite3
import os
import json
from datetime import datetime, timezone, timedelta
import sys
import asyncio # FIXED: Missing asyncio import added
import database as db_module

# All cogs share the same database path and connection provider.
DATABASE_PATH = db_module.DATABASE_PATH

# EMOJI SET BY RARITY - REBORN WITH EROTIC THEMES
TIER_EMOJIS = {
    "Basic": "⚪", "Normal": "🟢", "Rare": "🔵", 
    "Epic": "🟣", "Legendary": "🟠", "Supreme": "🔴"
}

# SECTION ICONS FOR PAGINATION
CAT_ICONS = {
    "Houses": "🏰", "Pets": "🫦", "Rings": "💍", "Stones": "💎", "Toys": "⛓️"
}

# AUDIT CHANNEL ID
AUDIT_CHANNEL_ID = 1438810509322223677

# ==========================================
# THE BLACK MARKET VAULT (RE-BALANCED PRICES)
# ==========================================
MARKET_DATA = {
    "Houses": {
        "Basic": [
            {"name": "Damp Cell", "price": 15000, "prot": 1, "desc": "A cold iron cage. Humiliating, but shields the first strike."},
            {"name": "Rusty Locker", "price": 25000, "prot": 1, "desc": "Barely enough space to breathe. No one looks here."},
            {"name": "Shadowed Shack", "price": 40000, "prot": 1, "desc": "A crude wooden box in the dungeon's alleyway."},
            {"name": "Stone Alcove", "price": 60000, "prot": 1, "desc": "A hole in the wall. Hard to hit, hard to stay in."},
            {"name": "Maimed Tent", "price": 75000, "prot": 1, "desc": "Tattered cloth that smells of sulfur and old blood."}
        ],
        "Normal": [
            {"name": "Sinner's Flat", "price": 150000, "prot": 2, "desc": "A basic apartment in the Red District. Secure and private."},
            {"name": "Guard's Bunk", "price": 225000, "prot": 2, "desc": "Stolen from a watchman. Comes with a sturdy lock."},
            {"name": "Brick Bunker", "price": 300000, "prot": 2, "desc": "Thick walls. No windows. Pure survival mindset."},
            {"name": "Tribute Lodge", "price": 400000, "prot": 2, "desc": "A community house for survivors. Strength in numbers."},
            {"name": "Basement Vault", "price": 500000, "prot": 2, "desc": "Hidden beneath a bar. Soundproof and reinforced."}
        ],
        "Rare": [
            {"name": "Gothic Manor", "price": 750000, "prot": 4, "desc": "Ivy-covered stone and iron gates. For the rising elite."},
            {"name": "Obsidian Villa", "price": 850000, "prot": 4, "desc": "Forged in the deep pits. Immune to common breaches."},
            {"name": "Neon Penthouse", "price": 1000000, "prot": 4, "desc": "Modern luxury meets dungeon grit. High-tech sensors."},
            {"name": "Hidden Sanctuary", "price": 1250000, "prot": 4, "desc": "Located behind a blood-red waterfall. Perfect solitude."},
            {"name": "Merchant's Estate", "price": 1500000, "prot": 4, "desc": "Gold-trimmed walls. You are a target, but a safe one."}
        ],
        "Epic": [
            {"name": "Velvet Dungeon", "price": 2500000, "prot": 8, "desc": "The ultimate playground. Padded walls and silk shackles."},
            {"name": "Crystal Cathedral", "price": 3200000, "prot": 8, "desc": "A holy site of survival. The glass is harder than diamond."},
            {"name": "Shadow Fortress", "price": 4000000, "prot": 8, "desc": "Built from solid darkness. Exists in two dimensions."},
            {"name": "Iron Monastery", "price": 5500000, "prot": 8, "desc": "A place of cold discipline and total protection."},
            {"name": "Sky-Bound Spire", "price": 7500000, "prot": 8, "desc": "A tower floating above the toxins. Only drones can reach you."}
        ],
        "Legendary": [
            {"name": "The Ivory Tower", "price": 9500000, "prot": 10, "desc": "Untouchable. Unreachable. Unforgiving prestige."},
            {"name": "Abyssal Throne", "price": 11000000, "prot": 10, "desc": "A seat of power in the void. FB is almost impossible."},
            {"name": "Grand Exhibition Hall", "price": 12500000, "prot": 10, "desc": "You are the centerpiece. The Master guards your sleep."},
            {"name": "Molten Citadel", "price": 14000000, "prot": 10, "desc": "A castle on a lava lake. Only the heat can find you."},
            {"name": "Kraken's Maw", "price": 16000000, "prot": 10, "desc": "Underwater and sealed. Absolute isolation."}
        ],
        "Supreme": [
            {"name": "The Forbidden Palace", "price": 25000000, "prot": 12, "desc": "The Master's quarters. You are property of the highest tier."},
            {"name": "Dominion Prime", "price": 35000000, "prot": 12, "desc": "Total control over the landscape. You dictate the rules."},
            {"name": "Eternity's Bastion", "price": 50000000, "prot": 12, "desc": "Built outside of time. You cannot fall if time stops."},
            {"name": "The Red Sun", "price": 75000000, "prot": 12, "desc": "A celestial body mansion. You are a God of the Pit."},
            {"name": "Absolute Null", "price": 100000000, "prot": 15, "desc": "SUPREME: You exist in negative space. FB is a myth."}
        ]
    },
    "Pets": {
        "Basic": [
            {"name": "Scrawny Rat", "price": 10000, "luck": 1, "desc": "It bites. Occasionally the right people."},
            {"name": "One-EyED Cat", "price": 20000, "luck": 1, "desc": "Grumpy, but brings luck in the final stretch."},
            {"name": "Sewer Toad", "price": 30000, "luck": 1, "desc": "Its slime is lucky. Don't ask why."},
            {"name": "Maimed Pigeon", "price": 45000, "luck": 1, "desc": "Flies low, but its heart is in the win."},
            {"name": "Starving Cur", "price": 60000, "luck": 1, "desc": "Loyal to anyone with a Flame and a whip."}
        ],
        "Normal": [
            {"name": "Pit Viper", "price": 150000, "luck": 2, "desc": "Deadly and sleek. Precision for the final blow."},
            {"name": "Trained Raven", "price": 225000, "luck": 2, "desc": "Whispers the enemy's fear to you."},
            {"name": "Black Rabbit", "price": 350000, "luck": 2, "desc": "Symbol of the dark moon and quick victories."},
            {"name": "Ferret Thief", "price": 500000, "luck": 2, "desc": "Steals the momentum from your 1v1 opponent."},
            {"name": "Dungeon Bat", "price": 750000, "luck": 2, "desc": "Sonic waves guide your final strike in the dark."}
        ],
        "Rare": [
            {"name": "Shadow Panther", "price": 900000, "luck": 4, "desc": "Hunter of the abyss. Favors the silent striker."},
            {"name": "Silver Wolf", "price": 1100000, "luck": 4, "desc": "The alpha of the pack. Dominance is in its blood."},
            {"name": "Mech Spider", "price": 1350000, "luck": 4, "desc": "Calculates the winning move for you in real-time."},
            {"name": "Blood Hound", "price": 1600000, "luck": 4, "desc": "Tracks the scent of victory through the arena."},
            {"name": "Harpy Chick", "price": 2000000, "luck": 4, "desc": "Vicious and seductive. A very rare companion."}
        ],
        "Epic": [
            {"name": "Obsidian Gargoyle", "price": 3500000, "luck": 8, "desc": "Stays frozen until the final 1v1 begins."},
            {"name": "Succubus Spirit", "price": 4500000, "luck": 8, "desc": "She charms the RNG in your favor."},
            {"name": "Void Serpent", "price": 6000000, "luck": 8, "desc": "A creature from between-spaces. Reality is its toy."},
            {"name": "Iron Golem Minion", "price": 8000000, "luck": 8, "desc": "An unstoppable force protecting your victory."},
            {"name": "Spectral Stag", "price": 10000000, "luck": 8, "desc": "A ghostly king. Regal, deadly, and lucky."}
        ],
        "Legendary": [
            {"name": "Inferno Drake", "price": 15000000, "luck": 12, "desc": "Breathes fire upon your enemy's chances."},
            {"name": "Master's Shadow", "price": 18000000, "luck": 12, "desc": "A piece of the Master. Your win is decreed."},
            {"name": "Lich Owl", "price": 22000000, "luck": 12, "desc": "Sees all futures. Chooses the one where you win."},
            {"name": "Behemoth Cub", "price": 26000000, "luck": 12, "desc": "Tiny, but carries the strength of a thousand games."},
            {"name": "Siren of Pits", "price": 30000000, "luck": 12, "desc": "Her song makes the final opponent surrender."}
        ],
        "Supreme": [
            {"name": "World-Eater Worm", "price": 45000000, "luck": 12, "desc": "A god-tier parasite. It eats the bad luck of its owner."},
            {"name": "Phoenix Reborn", "price": 60000000, "luck": 12, "desc": "You cannot lose. You only rise again to conquer."},
            {"name": "Avatar of Lust", "price": 80000000, "luck": 12, "desc": "The ultimate temptation. The arena falls in love with you."},
            {"name": "Chronos Cat", "price": 100000000, "luck": 12, "desc": "Rewinds time until you land the killing blow."},
            {"name": "Tiamat's Seed", "price": 150000000, "luck": 12, "desc": "SUPREME: The multi-headed God of Luck. It is over."}
        ]
    },
    "Rings": {
        "Basic": [
            {"name": "Rare Ring", "price": 15000, "shared_protection": 1, "desc": "A simple band. Required for !marry. Grants +1% Shared Protection."},
            {"name": "Epic Ring", "price": 25000, "shared_protection": 2, "desc": "Crude, but binds souls tightly. Required for !marry. Grants +2% Shared Protection."},
            {"name": "Legendary Ring", "price": 40000, "shared_protection": 3, "desc": "Forged in the pit. Required for !marry. Grants +3% Shared Protection."},
            {"name": "Supreme Ring", "price": 60000, "shared_protection": 4, "desc": "The highest mark of devotion. Required for !marry. Grants +4% Shared Protection."}
        ],
        "Normal": [
            {"name": "Iron Girdle", "price": 250000, "shared_protection": 5, "desc": "Strong enough to withstand betrayal. Grants +5% Shared Protection."},
            {"name": "Steel Promise", "price": 400000, "shared_protection": 6, "desc": "A pact of iron and fire for best friends. Grants +6% Shared Protection."},
            {"name": "Leather Thong", "price": 650000, "shared_protection": 7, "desc": "Suggestive and binding. BDSM flavor. Grants +7% Shared Protection."},
            {"name": "Lead Shackle", "price": 1000000, "shared_protection": 8, "desc": "A heavy burden shared is a burden halved. Grants +8% Shared Protection."},
            {"name": "Brass Seal", "price": 1500000, "shared_protection": 9, "desc": "Official recognition of your partnership. Grants +9% Shared Protection."}
        ],
        "Rare": [
            {"name": "Silver Vow", "price": 2500000, "shared_protection": 10, "desc": "Lustrous and enduring. Grants +10% Shared Protection."},
            {"name": "Amethyst Loop", "price": 3000000, "shared_protection": 11, "desc": "Protects the mind from arena-induced madness. Grants +11% Shared Protection."},
            {"name": "Sapphire Bond", "price": 3800000, "shared_protection": 12, "desc": "A deep connection, as vast as the dark sea. Grants +12% Shared Protection."},
            {"name": "Garnet Kiss", "price": 4500000, "shared_protection": 13, "desc": "A ring that tastes of salt and desire. Grants +13% Shared Protection."},
            {"name": "Emerald Trust", "price": 5500000, "shared_protection": 14, "desc": "The rarest commodity in the dungeon: Trust. Grants +14% Shared Protection."}
        ],
        "Epic": [
            {"name": "Gold Covenant", "price": 12000000, "shared_protection": 15, "desc": "Wealth and power shared between two dominant souls. Grants +15% Shared Protection."},
            {"name": "Ruby Passion", "price": 16000000, "shared_protection": 16, "desc": "Burns with the heat of the Red Room. Grants +16% Shared Protection."},
            {"name": "Diamond Decree", "price": 22000000, "shared_protection": 17, "desc": "A marriage that cannot be broken by death events. Grants +17% Shared Protection."},
            {"name": "Platinum Oath", "price": 28000000, "shared_protection": 18, "desc": "The highest tier of friendship. Grants +18% Shared Protection."},
            {"name": "Shadow Ring", "price": 35000000, "shared_protection": 19, "desc": "Two people, one shadow. Total synchronization. Grants +19% Shared Protection."}
        ],
        "Legendary": [
            {"name": "Obsidian Brand", "price": 50000000, "shared_protection": 20, "desc": "Permanent. Painful. Powerful. Grants +20% Shared Protection."},
            {"name": "Master's Blessing", "price": 65000000, "shared_protection": 21, "desc": "The Master himself officiates this bond. Grants +21% Shared Protection."},
            {"name": "Eldritch Eye", "price": 75000000, "shared_protection": 22, "desc": "A ring that blinks. You see what your partner sees. Grants +22% Shared Protection."},
            {"name": "Dragon's Heart", "price": 85000000, "shared_protection": 23, "desc": "Brave and fiery. Grants +23% Shared Protection."},
            {"name": "Void Marriage", "price": 100000000, "shared_protection": 24, "desc": "Bound beyond the grave. Respawn together. Grants +24% Shared Protection."}
        ],
        "Supreme": [
            {"name": "The One Ring", "price": 175000000, "shared_protection": 25, "desc": "SUPREME: One to rule the pit. Absolute shared dominance. Grants +25% Shared Protection."},
            {"name": "Soul Braid", "price": 250000000, "shared_protection": 26, "desc": "SUPREME: Your souls are literally woven together. Grants +26% Shared Protection."},
            {"name": "Infinity Band", "price": 350000000, "shared_protection": 27, "desc": "SUPREME: Shared balance and no cooldowns for partners. Grants +27% Shared Protection."},
            {"name": "Heart of Chaos", "price": 450000000, "shared_protection": 28, "desc": "SUPREME: You can sacrifice your partner to win instantly. Grants +28% Shared Protection."},
            {"name": "The Master's Rib", "price": 600000000, "shared_protection": 29, "desc": "SUPREME: Created from the Master. You are the creators. Grants +29% Shared Protection."}
        ]
    },
    "Stones": {
        "Basic": [
            {"name": "Pebble of Greed", "price": 7500, "desc": "+5% Work Flames for 1h."},
            {"name": "Dull Shard", "price": 15000, "desc": "Slightly increases beg success rate."},
            {"name": "Cold Flint", "price": 30000, "desc": "Sparks a small fire in the soul. +10 XP."},
            {"name": "Salt Crystal", "price": 50000, "desc": "Rub it in the word. Intimidates others."},
            {"name": "Soot Stone", "price": 85000, "desc": "Hides your presence for 10 minutes."}
        ],
        "Normal": [
            {"name": "Polished Malachite", "price": 250000, "desc": "+10% Flames for 2h."},
            {"name": "Tiger's Eye", "price": 450000, "desc": "Luck in small gambles increased."},
            {"name": "Bloodstone", "price": 750000, "desc": "Consumable: Heal 50% HP in trial events."},
            {"name": "Moonstone", "price": 1250000, "desc": "Increases flirt rewards for 1h."},
            {"name": "Jade Essence", "price": 2500000, "desc": "Permanent +100 Max Balance limit."}
        ],
        "Rare": [
            {"name": "Sun Gem", "price": 4000000, "desc": "Forces 'Peak Heat' for you only for 30m."},
            {"name": "Tear of Siren", "price": 5500000, "desc": "Allows one escape from a dungeon trap."},
            {"name": "Wraith Shard", "price": 7000000, "desc": "Turns you invisible in the lobby for 5m."},
            {"name": "Lust Crystal", "price": 9000000, "desc": "Doubles all flirt/pimp rewards for 1h."},
            {"name": "Void Fragment", "price": 12000000, "desc": "Teleports you out of a losing 1v1 (No XP gain)."}
        ],
        "Epic": [
            {"name": "Demon Heart", "price": 25000000, "desc": "Permanent +5% Flame bonus from all sources."},
            {"name": "Angel Wing", "price": 35000000, "desc": "Protects you from one 'Blackout' event."},
            {"name": "Dragon Scale", "price": 45000000, "prot": 2, "desc": "Socketable: Permanent +2% First Blood Prot."},
            {"name": "Titan Core", "price": 60000000, "desc": "Doubles all XP for 24 hours."},
            {"name": "Witch's Brew", "price": 85000000, "desc": "Resets all daily/weekly cooldowns instantly."}
        ],
        "Legendary": [
            {"name": "Star Soul", "price": 110000000, "desc": "Permanent +15% XP/FXP gain."},
            {"name": "Master's Key", "price": 130000000, "desc": "Allows you to bypass a 'Blackout' for everyone."},
            {"name": "God's Tear", "price": 155000000, "desc": "Heals all injuries and grants 1M Flames."},
            {"name": "Hellfire Core", "price": 185000000, "luck": 5, "desc": "Socketable: 1v1 Final match luck +5%."},
            {"name": "Abyssal Pearl", "price": 220000000, "desc": "Permanent: You no longer lose flames on death."}
        ],
        "Supreme": [
            {"name": "Infinity Stone", "price": 350000000, "desc": "SUPREME: Control over time. Reset any cooldown."},
            {"name": "The Origin Gem", "price": 450000000, "desc": "SUPREME: Grants one free win per week."},
            {"name": "The Master's Eye", "price": 600000000, "desc": "SUPREME: See everyone's secret items and balance."},
            {"name": "Chaos Emerald", "price": 850000000, "desc": "SUPREME: Change the winner of a game (Once/Week)."},
            {"name": "Reality Shard", "price": 1200000000, "desc": "SUPREME: Force Peak Heat for the whole server for 24h."}
        ]
    },
    "Toys": {
        "Basic": [
            {"name": "Leather Crop", "price": 10000, "desc": "Suggestive. +5% Work XP for 1h."},
            {"name": "Ball Gag", "price": 25000, "desc": "Silences the weak. Increases intimidation."},
            {"name": "Blindfold", "price": 50000, "desc": "Focuses the mind. +2% Luck in trials."},
            {"name": "Feather Tickler", "price": 85000, "desc": "Distracts the enemy. Minor luck boost."},
            {"name": "Silk Ribbon", "price": 125000, "desc": "Binds gently. Shared XP bonus 1%."}
        ],
        "Normal": [
            {"name": "Weighted Paddle", "price": 450000, "desc": "Delivers a lesson. +5% Pimp/Work rewards."},
            {"name": "Latex Hood", "price": 750000, "desc": "Anonymity in the pit. Reduces death penalty."},
            {"name": "Steel Handcuffs", "price": 1250000, "desc": "Standard issue control. +5% Intimidation."},
            {"name": "Velvet Rope", "price": 2100000, "desc": "BDSM flavor. Increases flirt success 10%."},
            {"name": "Glass Plug", "price": 3500000, "desc": "Beautiful and daring. Boosts status in gallery."}
        ],
        "Rare": [
            {"name": "Electric Wand", "price": 5500000, "desc": "Shocking results. +10% Work Flames for 1h."},
            {"name": "Spiked Collar", "price": 7000000, "desc": "Shows who is owned. +5% FXP gain."},
            {"name": "Nipple Clamps", "price": 9000000, "desc": "Focus through pain. Reduces trial cooldown."},
            {"name": "Fur-Lined Cuffs", "price": 12000000, "desc": "Comfort in bondage. Shared luck +5%."},
            {"name": "Rosewood Cane", "price": 16000000, "luck": 1, "desc": "Elegant discipline. Permanent +1% Luck."}
        ],
        "Epic": [
            {"name": "Gilded Cage", "price": 35000000, "prot": 5, "desc": "The most expensive home. FB Prot +5%."},
            {"name": "Crystal Dildo", "price": 45000000, "desc": "Pure luxury. Increases XP gain by 10% for 12h."},
            {"name": "Iron Maiden", "price": 60000000, "desc": "The ultimate test. Survivors get 1M Flames."},
            {"name": "Vibrating Egg", "price": 85000000, "desc": "Constant buzz. Keeps you alert for Blackouts."},
            {"name": "Master's Paddle", "price": 120000000, "desc": "Signed by the Master. Intimidates everyone."}
        ],
        "Legendary": [
            {"name": "Dragon's Tail", "price": 150000000, "luck": 8, "desc": "A whip made of dragon hide. Luck +8%."},
            {"name": "The Gilded Leash", "price": 185000000, "desc": "Total ownership. Dominants get 5% of Sub's work."},
            {"name": "Obsidian Mask", "price": 220000000, "desc": "Hides your soul. No one can steal your flames."},
            {"name": "The Velvet Throne", "price": 275000000, "desc": "A seat for a King. Permanent +5% all income."},
            {"name": "Crowned Shackle", "price": 350000000, "desc": "The mark of a legend. Your name glows red."}
        ],
        "Supreme": [
            {"name": "The God's Crop", "price": 550000000, "desc": "SUPREME: One hit grants instant Level Up."},
            {"name": "Absolute Restraint", "price": 750000000, "desc": "SUPREME: Lock any user out of commands for 10m."},
            {"name": "Sovereign's Scepter", "price": 950000000, "desc": "SUPREME: Control the arena events."},
            {"name": "The Eternal Collar", "price": 1250000000, "desc": "SUPREME: You are now the Master's Favorite."},
            {"name": "Void Pleasure", "price": 2000000000, "desc": "SUPREME: Ascend beyond the dungeon. Infinite XP."}
        ]
    }
}

class ShopDropdown(discord.ui.Select):
    def __init__(self, current_category):
        options = [
            discord.SelectOption(label=cat, emoji=CAT_ICONS[cat], default=(cat == current_category))
            for cat in MARKET_DATA.keys()
        ]
        super().__init__(placeholder="Switch Department...", min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction):
        view: ShopView = self.view
        view.category = self.values[0]
        view.page = 1
        await view.cog.update_shop_message(interaction, view.category, view.page, view.user)

class ShopView(discord.ui.View):
    def __init__(self, cog, category, page, user, items):
        super().__init__(timeout=60)
        self.cog = cog
        self.category = category
        self.page = page
        self.user = user
        self.items = items
        # ADD CATEGORY DROPDOWN
        self.add_item(ShopDropdown(category))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.user.id:
            await interaction.response.send_message("Only the boutique customer can use these buttons.", ephemeral=True)
            return False
        return True

    async def handle_buy(self, interaction, index):
        if index >= len(self.items): return
        item_name = self.items[index]['name']
        # FIX: Call the callback directly since buy_item is a Command object
        await self.cog.buy_item.callback(self.cog, interaction, item_name=item_name)

    @discord.ui.button(label="◀ Previous", style=discord.ButtonStyle.grey, row=2)
    async def prev(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.page -= 1
        await self.cog.update_shop_message(interaction, self.category, self.page, self.user)

    @discord.ui.button(label="Next ▶", style=discord.ButtonStyle.grey, row=2)
    async def next(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.page += 1
        await self.cog.update_shop_message(interaction, self.category, self.page, self.user)

    @discord.ui.button(label="💰1", style=discord.ButtonStyle.success, row=1)
    async def buy1(self, i, b): await self.handle_buy(i, 0)
    @discord.ui.button(label="💰2", style=discord.ButtonStyle.success, row=1)
    async def buy2(self, i, b): await self.handle_buy(i, 1)
    @discord.ui.button(label="💰3", style=discord.ButtonStyle.success, row=1)
    async def buy3(self, i, b): await self.handle_buy(i, 2)
    @discord.ui.button(label="💰4", style=discord.ButtonStyle.success, row=1)
    async def buy4(self, i, b): await self.handle_buy(i, 3)
    @discord.ui.button(label="💰5", style=discord.ButtonStyle.success, row=1)
    async def buy5(self, i, b): await self.handle_buy(i, 4)

class Shop(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db_path = db_module.DATABASE_PATH
        self.init_relation_db()

    def get_db_connection(self):
        return db_module.get_db_connection()

    def init_relation_db(self):
        # Migration is centralized; this call also upgrades older relationships tables.
        db_module.init_db()

    def get_item_details(self, name):
        for category, tiers in MARKET_DATA.items():
            for tier, items in tiers.items():
                for item in items:
                    if item['name'].lower() == name.lower():
                        return item, category, tier
        return None, None, None

    async def update_shop_message(self, interaction, category, page, user):
        tiers = list(MARKET_DATA[category].keys())
        page = max(1, min(page, len(tiers)))
        embed, view = await self.create_shop_ui(category, page, user)
        if interaction.response.is_done():
            await interaction.edit_original_response(embed=embed, view=view)
        else:
            await interaction.response.edit_message(embed=embed, view=view)

    async def create_shop_ui(self, category, page, user):
        tiers = list(MARKET_DATA[category].keys())
        current_tier = tiers[page-1]
        items = MARKET_DATA[category][current_tier]
        t_emoji = TIER_EMOJIS[current_tier]
        cat_icon = CAT_ICONS.get(category, "🔞")

        embed = discord.Embed(title=f"{cat_icon} RED ROOM BOUTIQUE: {category.upper()}", color=0x800020)
        embed.set_thumbnail(url="https://i.imgur.com/8N8K8S8.png") 
        embed.description = f"🫦 **Sector:** {current_tier} {t_emoji}\n*Browse the vault, asset.*"

        item_list = ""
        for i, item in enumerate(items):
            item_list += f"💰{i+1} {t_emoji} **{item['name']}** — `{item['price']:,}` 🔥\n*{item['desc']}*\n\n"
         
        embed.add_field(name=f"━━━ {current_tier.upper()} SELECTION ━━━", value=item_list, inline=False)
        embed.set_footer(text=f"Tier {page}/{len(tiers)} | Use Buttons or !buy <Name>")
        embed.timestamp = datetime.now(timezone.utc)
         
        view = ShopView(self, category, page, user, items)
        view.prev.disabled = (page == 1)
        view.next.disabled = (page == len(tiers))
        for idx, btn in enumerate([view.buy1, view.buy2, view.buy3, view.buy4, view.buy5]):
            btn.disabled = (idx >= len(items))
             
        return embed, view

    @commands.command(name="shop")
    async def shop_display(self, ctx, category: str = "Houses", page: int = 1):
        category = category.capitalize()
        if category not in MARKET_DATA:
            err_emb = discord.Embed(title="❌ Market Error", description="Valid Categories: Houses, Pets, Rings, Stones, Toys", color=0xFF0000)
            return await ctx.send(embed=err_emb)

        embed, view = await self.create_shop_ui(category, page, ctx.author)
        await ctx.send(embed=embed, view=view)

    @commands.command(name="buy")
    async def buy_item(self, ctx, *, item_name: str):
        # FIX: Ensure we use the correct author object for interactions vs commands
        author = ctx.user if isinstance(ctx, discord.Interaction) else ctx.author
         
        # FIX: Defer interaction to prevent "Interaction Failed"
        if isinstance(ctx, discord.Interaction):
            if not ctx.response.is_done():
                await ctx.response.defer(ephemeral=True)

        found_item, found_cat, found_tier = self.get_item_details(item_name)
         
        if not found_item: 
            err_emb = discord.Embed(title="❌ Item Not Found", description=f"The item '{item_name}' does not exist.", color=0xFF0000)
            if isinstance(ctx, discord.Interaction):
                return await ctx.followup.send(embed=err_emb, ephemeral=True)
            return await ctx.send(embed=err_emb)

        # FIXED FIRST ISSUE once and forever: ALL items under the "Rings" category now trigger the marriage/soul ceremony logic gates
        is_marriage_ring = found_cat == "Rings"

        with self.get_db_connection() as conn:
            user_row = conn.execute("SELECT balance, titles FROM users WHERE id = ?", (author.id,)).fetchone()
             
            if not user_row:
                lack_emb = discord.Embed(title="❌ Insufficient Flames", description="You have no account. Use commands to earn flames first.", color=0xFF0000)
                if isinstance(ctx, discord.Interaction):
                    return await ctx.followup.send(embed=lack_emb, ephemeral=True)
                return await ctx.send(lack_emb)

            if user_row['balance'] < found_item['price']:
                lack_emb = discord.Embed(title="❌ Insufficient Flames", description=f"You need **{found_item['price']:,}** 🔥.", color=0xFF0000)
                if isinstance(ctx, discord.Interaction):
                    return await ctx.followup.send(embed=lack_emb, ephemeral=True)
                return await ctx.send(lack_emb)

            try:
                inv = json.loads(user_row['titles'] or "[]")
                if not isinstance(inv, list):
                    raise ValueError("Inventory is not a list")
            except (TypeError, ValueError, json.JSONDecodeError):
                inv = []
            if found_item['name'] in inv:
                own_emb = discord.Embed(title="❌ Already Possessed", description=f"You already own the **{found_item['name']}**.", color=0xFFFF00)
                if isinstance(ctx, discord.Interaction):
                    return await ctx.followup.send(embed=own_emb, ephemeral=True)
                return await ctx.send(own_emb)

            inv.append(found_item['name'])
            debit = conn.execute(
                "UPDATE users SET balance = balance - ?, titles = ? WHERE id = ? AND balance >= ?",
                (found_item['price'], json.dumps(inv), author.id, found_item['price'])
            )
            if debit.rowcount != 1:
                conn.rollback()
                lack_emb = discord.Embed(title="❌ Insufficient Flames", description="Your balance changed before the purchase completed. Please try again.", color=0xFF0000)
                if isinstance(ctx, discord.Interaction):
                    return await ctx.followup.send(embed=lack_emb, ephemeral=True)
                return await ctx.send(embed=lack_emb)
            conn.commit()

        # FIXED FIRST ISSUE: Route item parameters securely into the mutual calibration ritual
        if is_marriage_ring:
            return await self.handle_ring_purchase(ctx, found_item, found_tier)

        success_emb = discord.Embed(title="🫦 Acquisition Successful", description=f"You have taken possession of: **{found_item['name']}**", color=0x00FF00)
         
        if found_tier == "Supreme":
            success_emb.title = "🚨 SUPREME ASSET CLAIMED!"
            success_emb.color = 0xFF0000
            if isinstance(ctx, discord.Interaction):
                # ADDED: Send directly to channel so the whole server actually sees the ping. Ephemeral follow-ups hide it.
                await ctx.channel.send(content=f"@everyone 🔞 **A SOUL HAS REACHED APEX POWER!**", embed=success_emb)
                await ctx.followup.send("Your supreme status has been announced.", ephemeral=True)
            else:
                await ctx.send(content=f"@everyone 🔞 **A SOUL HAS REACHED APEX POWER!**", embed=success_emb)
        else:
            if isinstance(ctx, discord.Interaction):
                await ctx.followup.send(embed=success_emb, ephemeral=True)
            else:
                await ctx.send(embed=success_emb)

        main_mod = sys.modules['__main__']
        audit_channel = self.bot.get_channel(AUDIT_CHANNEL_ID)
        if audit_channel:
            log_emb = main_mod.fiery_embed("🕵️ VOYEUR TRANSACTION REPORT", f"The Master's Ledger has recorded a purchase in {found_cat}.")
            log_emb.set_thumbnail(url="https://i.imgur.com/8N8K8S8.png")
            log_emb.add_field(name="Asset Involved", value=author.mention, inline=True)
            log_emb.add_field(name="Item Claimed", value=f"{TIER_EMOJIS[found_tier]} **{found_item['name']}**", inline=True)
            log_emb.add_field(name="Price Paid", value=f"`{found_item['price']:,}` 🔥", inline=True)
            log_emb.description = f"🔞 **VOYEUR NOTE:** {author.display_name} is increasing their power. Their inventory has been updated with the {found_tier} asset: *{found_item['desc']}*"
            log_emb.set_footer(text="The Ledger never lies. Your wealth is monitored.")
            log_emb.timestamp = datetime.now(timezone.utc)
            await audit_channel.send(embed=log_emb)

    @commands.command(name="inv", aliases=["inventory", "assets"])
    async def inventory(self, ctx, member: discord.Member = None):
        target = member or ctx.author
         
        with self.get_db_connection() as conn:
            user = conn.execute("SELECT titles, spouse FROM users WHERE id = ?", (target.id,)).fetchone()
        # ADDED: Close the connection leak
        conn.close()
         
        if not user or not user['titles'] or user['titles'] == "[]":
            desc = "This soul owns nothing but their chains." if target == ctx.author else f"{target.display_name} is currently naked of assets."
            return await ctx.send(embed=discord.Embed(title=f"🎒 {target.display_name.upper()}'S VAULT", description=desc, color=0x808080))

        owned_names = json.loads(user['titles'])
        categories = {"Houses": [], "Pets": [], "Stones": [], "Toys": [], "Rings": [], "Other": []}
         
        for name in owned_names:
            item, cat, tier = self.get_item_details(name)
            if item and cat in categories:
                emoji = TIER_EMOJIS.get(tier, "⚪")
                stat_text = ""
                if cat == "Houses": stat_text = f" [🛡️ Prot: {item.get('prot', 0)}%]"
                elif cat == "Pets": stat_text = f" [🍀 Luck: {item.get('luck', 0)}%]"
                elif cat == "Rings": stat_text = f" [🛡️ Shared Prot: {item.get('shared_protection', 0)}%]"
                
                # ADDED: Show properties if item has protection or luck regardless of category
                if cat not in ["Houses", "Pets", "Rings"]:
                    extra_stats = []
                    if item.get('prot', 0) > 0: extra_stats.append(f"🛡️ Prot: {item.get('prot')}%")
                    if item.get('luck', 0) > 0: extra_stats.append(f"🍀 Luck: {item.get('luck')}%")
                    if extra_stats: stat_text = f" [{', '.join(extra_stats)}]"
                    
                categories[cat].append(f"{emoji} **{item['name']}**{stat_text}")
            else:
                matched_backup = False
                for market_cat, tiers in MARKET_DATA.items():
                    for tier_name, item_list in tiers.items():
                        for market_item in item_list:
                            if market_item['name'].lower() == name.lower():
                                emoji = TIER_EMOJIS.get(tier_name, "⚪")
                                stat_text = ""
                                if market_cat == "Rings":
                                    stat_text = f" [🛡️ Shared Prot: {market_item.get('shared_protection', 0)}%]"
                                else:
                                    extra_stats = []
                                    if market_item.get('prot', 0) > 0: extra_stats.append(f"🛡️ Prot: {market_item.get('prot')}%")
                                    if market_item.get('luck', 0) > 0: extra_stats.append(f"🍀 Luck: {market_item.get('luck')}%")
                                    if extra_stats: stat_text = f" [{', '.join(extra_stats)}]"
                                categories[market_cat].append(f"{emoji} **{market_item['name']}**{stat_text}")
                                matched_backup = True
                                break
                        if matched_backup: break
                    if matched_backup: break
                
                if not matched_backup:
                    categories["Other"].append(f"⚪ **{name}**")

        embed = discord.Embed(title=f"🎒 {target.display_name.upper()}'S PRIVATE VAULT", color=0xFF69B4)
        embed.set_thumbnail(url=target.display_avatar.url)
         
        if user['spouse']:
            embed.description = f"💍 **Bound to:** <@{user['spouse']}>"

        for cat_name, items in categories.items():
            if items:
                content = "\n".join(items)
                if len(content) > 1000: content = content[:997] + "..."
                embed.add_field(name=f"{CAT_ICONS.get(cat_name, '📦')} {cat_name.upper()}", value=content, inline=False)

        embed.set_footer(text=f"Total Assets: {len(owned_names)} | The Master is watching.")
        embed.timestamp = datetime.now(timezone.utc)
        await ctx.send(embed=embed)

    async def handle_ring_purchase(self, ctx, item, tier):
        author = ctx.user if isinstance(ctx, discord.Interaction) else ctx.author
        channel = ctx.channel if hasattr(ctx, 'channel') else ctx.message.channel

        def check(m):
            return m.author == author and m.channel == channel

        prompt_emb = discord.Embed(title="💍 Soul Binding Ceremony", description=f"You are sacrificing flames for the **{item['name']}**.\nTag the soul you wish to bind to your destiny.", color=0xFF69B4)
         
        if isinstance(ctx, discord.Interaction):
            await ctx.followup.send(embed=prompt_emb)
        else:
            await ctx.send(embed=prompt_emb)
         
        try:
            msg = await self.bot.wait_for('message', timeout=30.0, check=check)
            if not msg.mentions:
                # ADDED: Refund logic so users aren't robbed of their ring and flames if they mess up the tag
                with self.get_db_connection() as refund_conn:
                    user_row = refund_conn.execute("SELECT titles FROM users WHERE id = ?", (author.id,)).fetchone()
                    if user_row:
                        inv = json.loads(user_row['titles']) if user_row['titles'] else []
                        if item['name'] in inv: inv.remove(item['name'])
                        refund_conn.execute("UPDATE users SET balance = balance + ?, titles = ? WHERE id = ?", (item['price'], json.dumps(inv), author.id))
                        refund_conn.commit()
                refund_conn.close()
                return await channel.send(embed=discord.Embed(title="❌ Binding Failed", description="You cannot bind a ghost. Tag a user. Transaction refunded.", color=0xFF0000))
             
            target = msg.mentions[0]
            if target.id == author.id:
                # ADDED: Refund logic
                with self.get_db_connection() as refund_conn:
                    user_row = refund_conn.execute("SELECT titles FROM users WHERE id = ?", (author.id,)).fetchone()
                    if user_row:
                        inv = json.loads(user_row['titles']) if user_row['titles'] else []
                        if item['name'] in inv: inv.remove(item['name'])
                        refund_conn.execute("UPDATE users SET balance = balance + ?, titles = ? WHERE id = ?", (item['price'], json.dumps(inv), author.id))
                        refund_conn.commit()
                refund_conn.close()
                return await channel.send(embed=discord.Embed(title="❌ Forbidden Narcissism", description="A bond requires two souls. Transaction refunded.", color=0xFF0000))

            luck_bonus = 0.0 
            income_bonus = 0.0 
            
            # FIXED: Grabs the absolute sequential value specified dynamically from the custom data array parameter
            protection_bonus = float(item.get('shared_protection', 0)) / 100.0

            with self.get_db_connection() as conn:
                user = conn.execute("SELECT balance FROM users WHERE id = ?", (author.id,)).fetchone()
                if not user:
                    return await channel.send(embed=discord.Embed(title="❌ Account Error", description="Soul not found in the registry.", color=0xFF0000))

                u1, u2 = sorted([author.id, target.id])
                
                # FIXED: Added tracking directly to relationships infrastructure query matrix map
                conn.execute("""INSERT OR REPLACE INTO relationships 
                                (user_one, user_two, type, shared_luck, passive_income, shared_protection) 
                                VALUES (?, ?, ?, ?, ?, ?)""",
                             (u1, u2, "Bound", luck_bonus, income_bonus, protection_bonus))
                 
                # FIXED: Saved spouse metrics directly onto both users tables so `!inv` correctly reads relationship state
                conn.execute("UPDATE users SET spouse = ? WHERE id = ?", (target.id, author.id))
                conn.execute("UPDATE users SET spouse = ? WHERE id = ?", (author.id, target.id))
                conn.commit()
            # ADDED: Close the connection leak
            conn.close()

            bond_emb = discord.Embed(title="💞 THE CHAINS OF DESIRE", color=0xFF1493)
            bond_emb.description = f"{author.mention} and {target.mention} have sealed their fates with the **{item['name']}**.\n\n" \
                                   f"🛡️ **Shared Preservation (Protection):** +{int(protection_bonus*100)}%"
            await channel.send(embed=bond_emb)

            main_mod = sys.modules['__main__']
            audit_channel = self.bot.get_channel(AUDIT_CHANNEL_ID)
            if audit_channel:
                log_emb = main_mod.fiery_embed("🕵️ VOYEUR BONDING AUDIT", f"The Master's Voyeurs have recorded a soul-binding ritual.")
                log_emb.set_thumbnail(url="https://i.imgur.com/8N8K8S8.png")
                log_emb.add_field(name="Soul One (Buyer)", value=author.mention, inline=True)
                log_emb.add_field(name="Soul Two (Target)", value=target.mention, inline=True)
                log_emb.add_field(name="The Bond", value=f"{TIER_EMOJIS[tier]} **{item['name']}**", inline=True)
                log_emb.description = f"💍 **VOYEUR NOTE:** Two assets are now synchronized. {author.display_name} has sacrificed `{item['price']:,}` 🔥 to weave their fate with {target.display_name}."
                log_emb.timestamp = datetime.now(timezone.utc)
                await audit_channel.send(embed=log_emb)

        except Exception as e:
            # ADDED: Refund logic
            with self.get_db_connection() as refund_conn:
                user_row = refund_conn.execute("SELECT titles FROM users WHERE id = ?", (author.id,)).fetchone()
                if user_row:
                    inv = json.loads(user_row['titles']) if user_row['titles'] else []
                    if item['name'] in inv: inv.remove(item['name'])
                    refund_conn.execute("UPDATE users SET balance = balance + ?, titles = ? WHERE id = ?", (item['price'], json.dumps(inv), author.id))
                    refund_conn.commit()
            refund_conn.close()
            await channel.send(embed=discord.Embed(title="❌ Ritual Interrupted", description="The Master is bored by your hesitation. Request expired. Transaction refunded.", color=0xFF0000))

    @commands.command(name="use")
    async def use_item(self, ctx, *, item_name: str):
        """Consume a supported timed-boost item from the player's inventory."""
        effects = {
            "Pebble of Greed": ("work_flames", 1.05, 1),
            "Polished Malachite": ("flames", 1.10, 2),
            "Moonstone": ("flirt", 1.25, 1),
            "Lust Crystal": ("flirt", 2.00, 1),
            "Titan Core": ("xp", 2.00, 24),
            "Leather Crop": ("work_xp", 1.05, 1),
            "Electric Wand": ("work_flames", 1.10, 1),
            "Crystal Dildo": ("xp", 1.10, 12),
        }
        item, category, _tier = self.get_item_details(item_name)
        if not item:
            return await ctx.send("❌ That item does not exist in the market.")
        effect = effects.get(item["name"])
        if not effect:
            return await ctx.send("ℹ️ This asset has no consumable effect configured. It remains in your inventory.")
        boost_key, multiplier, hours = effect
        expires = datetime.now(timezone.utc) + timedelta(hours=hours)
        with self.get_db_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT titles FROM users WHERE id = ?", (ctx.author.id,)).fetchone()
            if not row:
                return await ctx.send("❌ Your account could not be found.")
            try:
                inventory = json.loads(row["titles"] or "[]")
                if not isinstance(inventory, list):
                    inventory = []
            except (TypeError, ValueError):
                inventory = []
            if item["name"] not in inventory:
                return await ctx.send("❌ You do not own this item.")
            inventory.remove(item["name"])
            conn.execute("UPDATE users SET titles = ? WHERE id = ?", (json.dumps(inventory), ctx.author.id))
            conn.execute("INSERT INTO active_boosts (user_id, boost_key, multiplier, expires_at, source_item) VALUES (?, ?, ?, ?, ?)",
                         (ctx.author.id, boost_key, multiplier, expires.isoformat(), item["name"]))
            conn.commit()
        await ctx.send(f"🔥 **{item['name']} activated.** +{(multiplier - 1):.0%} effect for **{hours} hour(s)**. Expires <t:{int(expires.timestamp())}:R>.")

    @commands.command(name="sell")
    async def sell_item(self, ctx, *, item_name: str):
        found_item, found_cat, found_tier = self.get_item_details(item_name)
        if not found_item:
            return await ctx.send(embed=discord.Embed(title="❌ Item Not Found", description="This asset does not exist in our records.", color=0xFF0000))

        with self.get_db_connection() as conn:
            user = conn.execute("SELECT titles FROM users WHERE id = ?", (ctx.author.id,)).fetchone()
             
            # FIXED: Added none check to prevent NoneType dictionary lookup crash
            if not user:
                conn.close() # ADDED: Close the connection leak
                return await ctx.send(embed=discord.Embed(title="❌ Account Not Found", description="You have no account.", color=0xFF0000))
                 
            inv = json.loads(user['titles']) if user['titles'] else []
             
            if found_item['name'] not in inv:
                conn.close() # ADDED: Close the connection leak
                return await ctx.send(embed=discord.Embed(title="❌ Theft Attempt", description="You cannot sell what you do not possess.", color=0xFF0000))
             
            sell_value = int(found_item['price'] * 0.5)
            inv.remove(found_item['name'])
             
            conn.execute("UPDATE users SET balance = balance + ?, titles = ? WHERE id = ?", (sell_value, json.dumps(inv), ctx.author.id))
            conn.commit()
        # ADDED: Close the connection leak
        conn.close()

        sell_emb = discord.Embed(title="💰 ASSET LIQUIDATED", description=f"The Master has reclaimed the **{found_item['name']}**.\n\nReturned: **{sell_value:,}** 🔥", color=0xFFFF00)
        await ctx.send(sell_emb)

    @commands.command(name="checkbuffs")
    async def check_buffs(self, ctx, member: discord.Member = None):
        target = member or ctx.author
         
        with self.get_db_connection() as conn:
            user = conn.execute("SELECT titles FROM users WHERE id = ?", (target.id,)).fetchone()
        conn.close()
         
        total_prot = 0
        total_luck = 0
        
        if user and user['titles'] and user['titles'] != "[]":
            inv = json.loads(user['titles'])
            for name in inv:
                item, cat, tier = self.get_item_details(name)
                if item:
                    total_prot = max(total_prot, int(item.get('prot', 0)))
                    total_luck = max(total_luck, int(item.get('luck', 0)))

        rel_luck = 0
        rel_prot = 0 # ADDED: Protection metrics variable layout
        
        # FIXED: Global query updated to sweep both user parameters safely within the layout bounds
        with self.get_db_connection() as conn:
            rel = conn.execute("SELECT shared_luck, shared_protection FROM relationships WHERE user_one = ? OR user_two = ?", (target.id, target.id)).fetchone()
            if rel: 
                rel_luck = int(rel['shared_luck'] * 100)
                if 'shared_protection' in rel.keys() and rel['shared_protection'] is not None:
                    rel_prot = int(rel['shared_protection'] * 100)
        conn.close()

        # ADDED: Accumulate active ring protection metrics directly onto total analysis visibility frame
        total_prot += rel_prot

        embed = discord.Embed(title=f"📊 COMBAT ANALYSIS: {target.display_name.upper()}", color=0xFF4500)
        embed.set_thumbnail(url=target.display_avatar.url)
         
        desc = (
            f"🛡️ **First Blood Protection:** `{total_prot}%` \n"
            f"*Chance to dodge death rolls in the early game (Includes Ring Bond: +{rel_prot}%).*\n\n"
            f"🍀 **Final Stand Luck:** `{total_luck}%` \n"
            f"*Bonus percentage added to your 1v1 win probability.*\n\n"
            f"💍 **Relationship Shared Luck:** `+{rel_luck}%` \n"
            f"*Bonus luck synchronized with your bound partner.*"
        )
         
        embed.description = desc
        embed.set_footer(text="The calculations are final. The Master knows the odds.")
        embed.timestamp = datetime.now(timezone.utc)
         
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Shop(bot))
