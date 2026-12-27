import discord
import random
import json
import os
import sqlite3
from datetime import datetime, timezone

def _safe_inventory(user):
    try:
        value = json.loads(user["titles"] or "[]")
        return value if isinstance(value, list) else []
    except (TypeError, ValueError, KeyError):
        return []


def calculate_item_bonuses(user_id, get_user, bot):
    """Return the strongest owned House protection and Pet luck bonuses."""
    user = get_user(user_id)
    if not user:
        return 0, 0
    shop_cog = bot.get_cog("Shop") or bot.get_cog("ShopSystem")
    if not shop_cog:
        return 0, 0
    total_prot = 0
    total_luck = 0
    for item_name in _safe_inventory(user):
        item, category, _tier = shop_cog.get_item_details(item_name)
        if not item:
            continue
        if category == "Houses":
            total_prot = max(total_prot, int(item.get("prot", 0)))
        elif category == "Pets":
            total_luck = max(total_luck, int(item.get("luck", 0)))
        else:
            total_prot = max(total_prot, int(item.get("prot", 0)))
            total_luck = max(total_luck, int(item.get("luck", 0)))
    return total_prot, total_luck


def _permanent_item_multipliers(user, bot):
    """Apply permanent numeric shop effects; descriptive-only items stay cosmetic."""
    flames_mult = 1.0
    xp_mult = 1.0
    shop = bot.get_cog("Shop") or bot.get_cog("ShopSystem")
    if not shop:
        return flames_mult, xp_mult
    for item_name in _safe_inventory(user):
        item, category, _tier = shop.get_item_details(item_name)
        if not item:
            continue
        # Explicit permanent effects from the current market catalogue.
        if item_name == "Demon Heart":
            flames_mult += 0.05
        elif item_name == "Star Soul":
            flames_mult += 0.15
            xp_mult += 0.15
        elif item_name == "The Velvet Throne":
            flames_mult += 0.05
        elif item_name == "Rosewood Cane":
            pass  # Its luck value is consumed by game bonus calculation.
    return flames_mult, xp_mult


def _active_boost_multipliers(conn, user_id, now):
    """Read and expire timed boosts in the same transaction as the reward."""
    conn.execute("DELETE FROM active_boosts WHERE expires_at IS NOT NULL AND expires_at <= ?", (now.isoformat(),))
    rows = conn.execute("SELECT boost_key, multiplier FROM active_boosts WHERE user_id = ? AND (expires_at IS NULL OR expires_at > ?)", (user_id, now.isoformat())).fetchall()
    result = {"flames": 1.0, "xp": 1.0, "all": 1.0, "work": 1.0, "flirt": 1.0, "work_flames": 1.0, "work_xp": 1.0}
    for row in rows:
        key = str(row["boost_key"]).lower()
        if key in result:
            result[key] *= max(1.0, float(row["multiplier"]))
    return result

async def update_user_stats_async(user_id, amount, xp_gain, wins, kills, deaths, source, get_user, bot, get_db_connection, CLASSES, nsfw_mode_active, send_audit_log):
    # Fetch fresh user data at the start of the async call
    user = get_user(user_id)
    if not user: return
    u_class = user['class']
    
    ext = bot.get_cog("FieryExtensions")
    
    # --- INVENTORY / BOOST INTEGRATION ---
    u_prot, u_luck = calculate_item_bonuses(user_id, get_user, bot)
    item_flames_mult, item_xp_mult = _permanent_item_multipliers(user, bot)
    
    # --- ANNIVERSARY MULTIPLIER LOGIC ---
    anni_mult = 1.0
    if user['spouse'] and user['marriage_date']:
        try:
            m_date = datetime.strptime(user['marriage_date'], "%Y-%m-%d")
            today = datetime.now()
            if m_date.day == today.day and m_date.month == today.month:
                anni_mult = 2.0 
        except: pass

    # MULTIPLIERS: Legendary Heat + NSFW Time Double Bonus
    heat_mult = ext.heat_multiplier if (ext and hasattr(ext, 'heat_multiplier')) else 1.0
    nsfw_mult = 2.0 if nsfw_mode_active else 1.0
    xp_heat_mult = 3.0 if (ext and hasattr(ext, 'master_present') and ext.master_present) else 1.0 
    
    # FIXED: Extracting numeric values from description strings in CLASSES
    b_flames = 1.0
    b_xp = 1.0
    if u_class == "Dominant": b_flames = 1.20
    elif u_class == "Submissive": b_xp = 1.25
    elif u_class == "Switch": b_flames, b_xp = 1.14, 1.14
    elif u_class == "Exhibitionist": b_flames, b_xp = 1.40, 0.80
    
    # ADDED: CRITICAL REWARD LOGIC (Pet Luck)
    luck_roll = random.randint(1, 100)
    final_luck_mult = 2.0 if luck_roll <= u_luck else 1.0
    
    # Preservation of the calculation line per instructions
    final_amount = int(amount * b_flames * item_flames_mult * heat_mult * nsfw_mult * final_luck_mult * anni_mult)
    final_xp = int(xp_gain * b_xp * item_xp_mult * xp_heat_mult * nsfw_mult * anni_mult)

    pending_rewards = []
    pending_audit_logs = []
    tax_paid = 0

    # --- SQL TRANSACTION BLOCK ---
    with get_db_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        fresh_user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if fresh_user:
            user = fresh_user
        boosts = _active_boost_multipliers(conn, user_id, datetime.now(timezone.utc))
        final_amount = int(final_amount * boosts["all"] * boosts["flames"])
        final_xp = int(final_xp * boosts["all"] * boosts["xp"])
        if source == "Work":
            final_amount = int(final_amount * boosts["work_flames"] * boosts["work"])
            final_xp = int(final_xp * boosts["work_xp"])
        elif source == "Flirt":
            final_amount = int(final_amount * boosts["flirt"])
            final_xp = int(final_xp * boosts["flirt"])
        conn.execute("INSERT OR IGNORE INTO quests (user_id) VALUES (?)", (user_id,))
        
        # --- RELATIONSHIP PASSIVE INCOME LOGIC ---
        try:
            rel = conn.execute("SELECT * FROM relationships WHERE user_one = ? OR user_two = ?", (user_id, user_id)).fetchone()
            if rel and final_amount > 0:
                partner_id = rel['user_two'] if rel['user_one'] == user_id else rel['user_one']
                share_rate = rel['passive_income']
                if share_rate > 0:
                    partner_share = int(final_amount * share_rate)
                    conn.execute("UPDATE users SET balance = balance + ? WHERE id = ?", (partner_share, partner_id))
                    if send_audit_log:
                        pending_audit_logs.append((partner_id, partner_share, f"Shared Income from Asset <@{user_id}>", 0))
        except sqlite3.OperationalError:
            # Older databases may not yet have relationship data; schema migration runs at startup.
            pass

        # --- CONTRACT TAX LOGIC ---
        active_contract = conn.execute("SELECT * FROM contracts WHERE submissive_id = ?", (user_id,)).fetchone()
        if active_contract:
            try:
                expiry = datetime.fromisoformat(active_contract['expiry'])
                if datetime.now(timezone.utc) < expiry:
                    if final_amount > 0:
                        tax_rate = active_contract['tax_rate']
                        tax_paid = int(final_amount * tax_rate)
                        final_amount -= tax_paid
                        conn.execute("UPDATE users SET balance = balance + ? WHERE id = ?", (tax_paid, active_contract['dominant_id']))
                        if send_audit_log:
                            pending_audit_logs.append((active_contract['dominant_id'], tax_paid, f"⛓️ Contract Tax: Extracted from <@{user_id}>", 0))
                else:
                    conn.execute("DELETE FROM contracts WHERE submissive_id = ?", (user_id,))
            except (TypeError, ValueError, KeyError):
                pass
        
        # --- LEGENDARY BLOOD BOUNTY ---
        if kills > 0 and ext and hasattr(ext, 'master_present') and ext.master_present:
             final_amount += 500 

        # --- QUEST REWARD INTEGRATION ---
        if source not in ["Daily Reward", "Weekly Reward"]:
            # ADDED: Total Wealth Gatherer tracker for high-yield commands
            if final_amount > 0:
                conn.execute("UPDATE quests SET d15 = d15 + ?, w7 = w7 + ? WHERE user_id = ?", (final_amount, final_amount, user_id))

            if kills > 0: 
                conn.execute("UPDATE quests SET d1 = d1 + ?, w2 = w2 + ? WHERE user_id = ?", (kills, kills, user_id))
                q = conn.execute("SELECT d1, w2 FROM quests WHERE user_id = ?", (user_id,)).fetchone()
                if q and q['d1'] >= 1: 
                    conn.execute("UPDATE quests SET d1 = 0 WHERE user_id = ?", (user_id,))
                    pending_rewards.append(("Daily Reward", 250, 100))
                if q and q['w2'] >= 25: 
                    conn.execute("UPDATE quests SET w2 = 0 WHERE user_id = ?", (user_id,))
                    pending_rewards.append(("Weekly Reward", 2000, 1000))

            if wins > 0: 
                conn.execute("UPDATE quests SET d6 = d6 + 1, w1 = w1 + 1 WHERE user_id = ?", (user_id,))
                q = conn.execute("SELECT d6, w1 FROM quests WHERE user_id = ?", (user_id,)).fetchone()
                if q and q['d6'] >= 1: 
                    conn.execute("UPDATE quests SET d6 = 0 WHERE user_id = ?", (user_id,))
                    pending_rewards.append(("Daily Reward", 250, 100))
                if q and q['w1'] >= 5: 
                    conn.execute("UPDATE quests SET w1 = 0 WHERE user_id = ?", (user_id,))
                    pending_rewards.append(("Weekly Reward", 2000, 1000))

            if source == "Work": 
                conn.execute("UPDATE quests SET d5 = d5 + 1, w5 = w5 + 1 WHERE user_id = ?", (user_id,))
                q = conn.execute("SELECT d5, w5 FROM quests WHERE user_id = ?", (user_id,)).fetchone()
                if q and q['d5'] >= 5: 
                    conn.execute("UPDATE quests SET d5 = 0 WHERE user_id = ?", (user_id,))
                    pending_rewards.append(("Daily Reward", 250, 100))
                if q and q['w5'] >= 30: 
                    conn.execute("UPDATE quests SET w5 = 0 WHERE user_id = ?", (user_id,))
                    pending_rewards.append(("Weekly Reward", 2000, 1000))

            if source == "Beg": 
                conn.execute("UPDATE quests SET d4 = d4 + 1, w15 = w15 + 1 WHERE user_id = ?", (user_id,))
                q = conn.execute("SELECT d4, w15 FROM quests WHERE user_id = ?", (user_id,)).fetchone()
                if q and q['d4'] >= 5: 
                    conn.execute("UPDATE quests SET d4 = 0 WHERE user_id = ?", (user_id,))
                    pending_rewards.append(("Daily Reward", 250, 100))
                if q and q['w15'] >= 20: 
                    conn.execute("UPDATE quests SET w15 = 0 WHERE user_id = ?", (user_id,))
                    pending_rewards.append(("Weekly Reward", 2000, 1000))

            if source == "Flirt": 
                conn.execute("UPDATE quests SET d11 = d11 + 1, w10 = w10 + 1 WHERE user_id = ?", (user_id,))
                q = conn.execute("SELECT d11, w10 FROM quests WHERE user_id = ?", (user_id,)).fetchone()
                if q and q['d11'] >= 5: 
                    conn.execute("UPDATE quests SET d11 = 0 WHERE user_id = ?", (user_id,))
                    pending_rewards.append(("Daily Reward", 250, 100))
                if q and q['w10'] >= 20: 
                    conn.execute("UPDATE quests SET w10 = 0 WHERE user_id = ?", (user_id,))
                    pending_rewards.append(("Weekly Reward", 2000, 1000))
            
            # Every eligible reward source contributes exactly one general-activity tick.
            conn.execute("UPDATE quests SET d12 = d12 + 1, w6 = w6 + 1 WHERE user_id = ?", (user_id,))
            q_gen = conn.execute("SELECT d12, w6 FROM quests WHERE user_id = ?", (user_id,)).fetchone()
            if q_gen and q_gen['d12'] >= 10: 
                conn.execute("UPDATE quests SET d12 = 0 WHERE user_id = ?", (user_id,))
                pending_rewards.append(("Daily Reward", 250, 100))
            if q_gen and q_gen['w6'] >= 50: 
                conn.execute("UPDATE quests SET w6 = 0 WHERE user_id = ?", (user_id,))
                pending_rewards.append(("Weekly Reward", 2000, 1000))

        # --- UPDATE MAIN STATS ---
        if ext and hasattr(ext, 'add_heat') and amount > 0:
            ext.add_heat(0.5)

        new_xp = user['xp'] + final_xp
        new_level = user['level']
        while new_xp >= (new_level * 1000):
            new_xp -= (new_level * 1000)
            new_level += 1
            
        conn.execute("""UPDATE users SET balance = MAX(0, balance + ?), xp = ?, level = ?, 
                        wins = wins + ?, kills = kills + ?, deaths = deaths + ? 
                        WHERE id = ?""", 
                      (final_amount, new_xp, new_level, wins, kills, deaths, user_id))
        conn.execute("UPDATE global_stats SET total_kills = total_kills + ?, total_deaths = total_deaths + ? WHERE id = 1", (kills, deaths))
        conn.commit()

    # --- POST-TRANSACTION LOGS (never await Discord while a SQL transaction is open) ---
    if send_audit_log:
        for log_uid, log_amount, log_source, log_xp in pending_audit_logs:
            await send_audit_log(log_uid, log_amount, log_source, log_xp)
    if (final_amount != 0 or final_xp > 0) and send_audit_log:
        await send_audit_log(user_id, final_amount, source, final_xp)
        
    for r_source, r_amount, r_xp in pending_rewards:
        await update_user_stats_async(user_id, r_amount, r_xp, 0, 0, 0, r_source, get_user, bot, get_db_connection, CLASSES, nsfw_mode_active, send_audit_log)
    return {"flames": final_amount, "xp": final_xp, "tax": tax_paid}

def update_user_stats(user_id, amount, xp_gain, wins, kills, deaths, get_user, CLASSES, get_db_connection):
    """Sync version for internal core calls."""
    user = get_user(user_id)
    if not user: return
    u_class = user['class']
    
    # Matching the fixed logic above
    b_flames = 1.0
    b_xp = 1.0
    if u_class == "Dominant": b_flames = 1.20
    elif u_class == "Submissive": b_xp = 1.25
    elif u_class == "Switch": b_flames, b_xp = 1.14, 1.14
    elif u_class == "Exhibitionist": b_flames, b_xp = 1.40, 0.80
    
    final_amount = int(amount * b_flames)
    final_xp = int(xp_gain * b_xp)

    new_xp = user['xp'] + final_xp
    new_level = user['level']
    while new_xp >= (new_level * 1000):
        new_xp -= (new_level * 1000)
        new_level += 1
    with get_db_connection() as conn:
        conn.execute("""UPDATE users SET balance = MAX(0, balance + ?), xp = ?, level = ?, 
                        wins = wins + ?, kills = kills + ?, deaths = deaths + ? 
                        WHERE id = ?""", 
                      (final_amount, new_xp, new_level, wins, kills, deaths, user_id))
        conn.execute("UPDATE global_stats SET total_kills = total_kills + ?, total_deaths = total_deaths + ? WHERE id = 1", (kills, deaths))
        conn.commit()
