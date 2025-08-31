import discord
from discord.ext import commands
import asyncio
import re
import os
import json

# -------------------- LOAD CONFIG --------------------
with open("config.json") as f:
    config = json.load(f)

# -------------------- BOT SETUP --------------------
TOKEN = os.getenv('DISCORD_BOT_TOKEN')  # Keep token secret
MAX_DURATION = 86400  # 24 hours max

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

active_tasks = []  # Keep track of auto-unjail tasks

# -------------------- HELPER FUNCTIONS --------------------
def parse_duration(duration_str):
    match = re.match(r"(\d+)([smh]?)", duration_str.lower())
    if not match:
        return None
    amount, unit = match.groups()
    amount = int(amount)
    if unit == "m":
        amount *= 60
    elif unit == "h":
        amount *= 3600
    return min(amount, MAX_DURATION)

async def auto_unjail(member, seconds, jailer_id, duration_str):
    await asyncio.sleep(seconds)
    try:
        member = await member.guild.fetch_member(member.id)
    except:
        return
    server_config = config.get(str(member.guild.id))
    if not server_config:
        return
    role = member.guild.get_role(server_config["jailed_role"])
    if role and role in member.roles:
        await member.remove_roles(role)

        jail_channel = bot.get_channel(server_config["jail_message_channel"])
        if jail_channel:
            await jail_channel.send(f"The shadows release {member.mention}. Freedom tastes sweet under the moon.")

        log_channel = bot.get_channel(server_config["log_channel"])
        if log_channel:
            jailer = bot.get_user(jailer_id)
            jailer_name = jailer.display_name if jailer else f"User ID: {jailer_id}"
            await log_channel.send(
                f"🔓 **Auto-Unjail Log**\n**User:** {member.mention} ({member.display_name})\n"
                f"**Jailed by:** {jailer_name}\n**Duration:** {duration_str}\n**Status:** Released automatically"
            )

# -------------------- EVENTS --------------------
@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")

# -------------------- COMMANDS --------------------
@bot.command()
async def hello(ctx):
    await ctx.send(f"Greetings, wanderer. The Glade sees you, {ctx.author.mention}.")

@bot.command()
async def jail(ctx, member: discord.Member, duration: str = "60s"):
    server_config = config.get(str(ctx.guild.id))
    if not server_config:
        await ctx.send("Server not configured yet!")
        return

    allowed_roles = server_config["allowed_roles"]
    jailed_role_id = server_config["jailed_role"]
    role = ctx.guild.get_role(jailed_role_id)

    if not any(r.id in allowed_roles for r in ctx.author.roles):
        await ctx.send("You dare command the Glade? Only chosen ones may wield such power.")
        return
    if not role:
        await ctx.send("⚠️ Jailed role not found.")
        return
    if role in member.roles:
        await ctx.send(f"{member.mention} is already caught in the Midnight Glade.")
        return

    seconds = parse_duration(duration)
    if seconds is None:
        await ctx.send("⚠️ Invalid duration! Use number + s/m/h, e.g., 30s, 5m, 2h")
        return

    await member.add_roles(role)
    jail_channel = bot.get_channel(server_config["jail_message_channel"])
    if jail_channel:
        await jail_channel.send(f"{member.mention} finds themselves bound in the shadows of the Glade for {duration}")
    else:
        await ctx.send(f"{member.mention} finds themselves bound in the shadows of the Glade for {duration}")

    log_channel = bot.get_channel(server_config["log_channel"])
    if log_channel:
        await log_channel.send(
            f"⛓️ **Jail Log**\n**User:** {member.mention} ({member.display_name})\n"
            f"**Jailed by:** {ctx.author.display_name}\n**Duration:** {duration}\n**Status:** Jailed"
        )

    task = asyncio.create_task(auto_unjail(member, seconds, ctx.author.id, duration))
    active_tasks.append(task)
    active_tasks[:] = [t for t in active_tasks if not t.done()]

@bot.command()
async def unjail(ctx, member: discord.Member):
    server_config = config.get(str(ctx.guild.id))
    if not server_config:
        await ctx.send("Server not configured yet!")
        return

    allowed_roles = server_config["allowed_roles"]
    jailed_role_id = server_config["jailed_role"]
    role = ctx.guild.get_role(jailed_role_id)

    if not any(r.id in allowed_roles for r in ctx.author.roles):
        await ctx.send("You dare command the Glade? Only chosen ones may wield such power.")
        return
    if not role:
        await ctx.send("⚠️ Jailed role not found.")
        return
    if role not in member.roles:
        await ctx.send(f"{member.mention} is not jailed!")
        return

    await member.remove_roles(role)
    jail_channel = bot.get_channel(server_config["jail_message_channel"])
    if jail_channel:
        await jail_channel.send(f"The shadows release {member.mention}. Freedom tastes sweet under the moon.")
    else:
        await ctx.send(f"The shadows release {member.mention}. Freedom tastes sweet under the moon.")

    log_channel = bot.get_channel(server_config["log_channel"])
    if log_channel:
        await log_channel.send(
            f"🔓 **Manual Unjail Log**\n**User:** {member.mention} ({member.display_name})\n"
            f"**Unjailed by:** {ctx.author.display_name}\n**Status:** Manually released"
        )

# -------------------- RUN BOT --------------------
if __name__ == "__main__":
    if not TOKEN:
        print("❌ DISCORD_BOT_TOKEN environment variable is not set!")
        exit(1)
    bot.run(TOKEN)
