import os
import re
import sqlite3
import aiohttp
import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN", "").strip()
GUILD_ID = int(os.getenv("GUILD_ID", "0"))
VERIFY_CHANNEL_ID = int(os.getenv("VERIFY_CHANNEL_ID", "0"))
ROLE_ID = int(os.getenv("ROLE_ID", "0"))
NICKNAME_TEMPLATE = os.getenv("NICKNAME_TEMPLATE", "{username} | {roblox_id}")

if not TOKEN or not GUILD_ID or not VERIFY_CHANNEL_ID or not ROLE_ID:
    raise RuntimeError("Configure DISCORD_TOKEN, GUILD_ID, VERIFY_CHANNEL_ID e ROLE_ID no arquivo .env")

intents = discord.Intents.default()
intents.guilds = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)
db = sqlite3.connect("vinculos.db")
db.execute("""
CREATE TABLE IF NOT EXISTS links (
    roblox_id TEXT PRIMARY KEY,
    discord_id TEXT UNIQUE NOT NULL,
    roblox_username TEXT NOT NULL
)
""")
db.commit()

async def get_roblox_username(user_id: str):
    url = "https://users.roblox.com/v1/users"
    timeout = aiohttp.ClientTimeout(total=12)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.post(url, json={"userIds": [int(user_id)], "excludeBannedUsers": False}) as resp:
            if resp.status != 200:
                return None
            data = await resp.json()
            users = data.get("data", [])
            if not users:
                return None
            return users[0].get("name")

@bot.event
async def on_ready():
    try:
        guild = discord.Object(id=GUILD_ID)
        # Os comandos foram declarados globalmente; copie-os para o servidor
        # configurado antes de sincronizar os comandos específicos desse servidor.
        bot.tree.copy_global_to(guild=guild)
        synced = await bot.tree.sync(guild=guild)
        nomes = ", ".join(cmd.name for cmd in synced) or "nenhum"
        print(f"Conectado como {bot.user}. {len(synced)} comando(s) sincronizado(s): {nomes}.")
    except Exception as exc:
        print(f"Falha ao sincronizar comandos: {exc}")

@bot.tree.command(name="vincular", description="Vincula seu ID do Roblox ao Discord")
@app_commands.describe(roblox_id="ID numérico da sua conta Roblox")
async def vincular(interaction: discord.Interaction, roblox_id: str):
    if interaction.guild_id != GUILD_ID:
        await interaction.response.send_message("Este comando só funciona no servidor configurado.", ephemeral=True)
        return
    if interaction.channel_id != VERIFY_CHANNEL_ID:
        await interaction.response.send_message("Use este comando no canal correto de vinculação.", ephemeral=True)
        return
    if not re.fullmatch(r"\d{1,20}", roblox_id):
        await interaction.response.send_message("Envie somente o ID numérico da sua conta Roblox.", ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True, thinking=True)

    username = await get_roblox_username(roblox_id)
    if not username:
        await interaction.followup.send("Não encontrei uma conta Roblox com esse ID. Confira o número e tente novamente.", ephemeral=True)
        return

    cur = db.cursor()
    cur.execute("SELECT discord_id FROM links WHERE roblox_id = ?", (roblox_id,))
    existing_roblox = cur.fetchone()
    cur.execute("SELECT roblox_id FROM links WHERE discord_id = ?", (str(interaction.user.id),))
    existing_discord = cur.fetchone()

    if existing_roblox and existing_roblox[0] != str(interaction.user.id):
        await interaction.followup.send("Esse ID Roblox já está vinculado a outro Discord. Peça ajuda à administração.", ephemeral=True)
        return
    if existing_discord and existing_discord[0] != roblox_id:
        await interaction.followup.send("Seu Discord já está vinculado a outro ID Roblox. Peça ajuda à administração para alterar.", ephemeral=True)
        return

    guild = interaction.guild
    member = interaction.user if isinstance(interaction.user, discord.Member) else guild.get_member(interaction.user.id)
    role = guild.get_role(ROLE_ID)
    if member is None or role is None:
        await interaction.followup.send("Não consegui localizar o membro ou o cargo configurado. Avise a administração.", ephemeral=True)
        return

    try:
        await member.add_roles(role, reason=f"Vinculação Roblox ID {roblox_id}")
        new_nick = NICKNAME_TEMPLATE.format(username=username, roblox_id=roblox_id)
        await member.edit(nick=new_nick[:32], reason="Atualização do apelido após vinculação")
    except discord.Forbidden:
        await interaction.followup.send("O bot não tem permissão para dar esse cargo ou alterar apelidos. Confira as permissões e a posição do cargo do bot.", ephemeral=True)
        return
    except discord.HTTPException:
        await interaction.followup.send("O Discord não conseguiu atualizar o membro. Tente novamente ou avise a administração.", ephemeral=True)
        return

    db.execute(
        "INSERT OR REPLACE INTO links (roblox_id, discord_id, roblox_username) VALUES (?, ?, ?)",
        (roblox_id, str(interaction.user.id), username)
    )
    db.commit()

    await interaction.followup.send(
        f"Vinculação concluída! Conta Roblox: **{username}** | ID **{roblox_id}**. Cargo liberado.",
        ephemeral=True
    )

@bot.tree.command(name="desvincular", description="(Admin) Remove uma vinculação pelo ID Roblox")
@app_commands.describe(roblox_id="ID Roblox que será desvinculado")
@app_commands.checks.has_permissions(administrator=True)
async def desvincular(interaction: discord.Interaction, roblox_id: str):
    row = db.execute("SELECT discord_id FROM links WHERE roblox_id = ?", (roblox_id,)).fetchone()
    if not row:
        await interaction.response.send_message("Esse ID não está vinculado.", ephemeral=True)
        return
    member = interaction.guild.get_member(int(row[0]))
    role = interaction.guild.get_role(ROLE_ID)
    if member and role and role in member.roles:
        await member.remove_roles(role, reason=f"Desvinculação Roblox ID {roblox_id}")
    db.execute("DELETE FROM links WHERE roblox_id = ?", (roblox_id,))
    db.commit()
    await interaction.response.send_message(f"Vinculação do ID {roblox_id} removida.", ephemeral=True)

@desvincular.error
async def desvincular_error(interaction: discord.Interaction, error):
    if isinstance(error, app_commands.MissingPermissions):
        msg = "Você precisa ser administrador para usar esse comando."
    else:
        msg = "Ocorreu um erro ao desvincular."
    if interaction.response.is_done():
        await interaction.followup.send(msg, ephemeral=True)
    else:
        await interaction.response.send_message(msg, ephemeral=True)

bot.run(TOKEN)
