
import os
import asyncio
import discord
import uvicorn

from discord import app_commands
from discord.ext import commands
from supabase import create_client
from dotenv import load_dotenv
from api import app

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = int(os.getenv("GUILD_ID", "0"))
ROLE_ID = int(os.getenv("ROLE_ID", "0"))
VERIFY_CHANNEL_ID = int(os.getenv("VERIFY_CHANNEL_ID", "0"))

NICKNAME_TEMPLATE = os.getenv(
    "NICKNAME_TEMPLATE",
    "{username} | {city_id}"
)

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

if not all([TOKEN, SUPABASE_URL, SUPABASE_KEY, GUILD_ID, ROLE_ID]):
    raise RuntimeError("Configure as variáveis de ambiente corretamente.")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

guild_obj = discord.Object(id=GUILD_ID)


@bot.event
async def on_ready():
    try:
        bot.tree.copy_global_to(guild=guild_obj)
        synced = await bot.tree.sync(guild=guild_obj)

        print(f"Bot conectado: {bot.user}")
        print(f"Comandos sincronizados: {len(synced)}")

        for command in synced:
            print(f"Comando disponível: /{command.name}")

    except Exception as error:
        print(f"Erro ao sincronizar comandos: {error}")


@bot.tree.command(
    name="vincular",
    description="Vincula sua conta ao personagem do RP.",
    guild=guild_obj
)
@app_commands.describe(
    city_id="Seu ID da cidade",
    codigo="Código mostrado dentro do jogo"
)
async def vincular(
    interaction: discord.Interaction,
    city_id: str,
    codigo: str
):
    await interaction.response.defer(ephemeral=True)

    if VERIFY_CHANNEL_ID and interaction.channel_id != VERIFY_CHANNEL_ID:
        await interaction.followup.send(
            "Use o canal correto de vinculação.",
            ephemeral=True
        )
        return

    try:
        result = (
            supabase.table("players")
            .select("*")
            .eq("city_id", city_id)
            .execute()
        )

        if not result.data:
            await interaction.followup.send(
                "ID não encontrado. Entre no jogo primeiro.",
                ephemeral=True
            )
            return

        player = result.data[0]

        if not player.get("verification_code") or player["verification_code"] != codigo:
            await interaction.followup.send(
                "Código incorreto. Confira o código no jogo.",
                ephemeral=True
            )
            return

        if player.get("discord_user_id"):
            await interaction.followup.send(
                "Esse personagem já está vinculado.",
                ephemeral=True
            )
            return

        duplicate = (
            supabase.table("players")
            .select("city_id")
            .eq("discord_user_id", str(interaction.user.id))
            .execute()
        )

        if duplicate.data:
            await interaction.followup.send(
                "Sua conta Discord já está vinculada a outro personagem.",
                ephemeral=True
            )
            return

        guild = interaction.guild

        if guild is None:
            await interaction.followup.send(
                "Execute o comando dentro do servidor.",
                ephemeral=True
            )
            return

        member = await guild.fetch_member(interaction.user.id)
        role = guild.get_role(ROLE_ID)

        if role is None:
            await interaction.followup.send(
                "Cargo de vinculado não encontrado.",
                ephemeral=True
            )
            return

        nickname = NICKNAME_TEMPLATE.format(
            username=player["roblox_username"],
            roblox_id=city_id,
            city_id=city_id
        )

        await member.add_roles(role)
        await member.edit(nick=nickname[:32])

        supabase.table("players").update({
            "discord_user_id": str(interaction.user.id),
            "authorized": True,
            "verification_code": None
        }).eq("city_id", city_id).execute()

        await interaction.followup.send(
            f"Vinculação concluída! Seu ID na cidade é {city_id}.",
            ephemeral=True
        )

    except Exception as error:
        print(f"Erro ao vincular: {error}")
        await interaction.followup.send(
            "Ocorreu um erro. Avise a administração.",
            ephemeral=True
        )


@bot.tree.command(
    name="desvincular",
    description="Desvincula um personagem do Discord.",
    guild=guild_obj
)
@app_commands.describe(city_id="ID da cidade")
@app_commands.default_permissions(administrator=True)
async def desvincular(
    interaction: discord.Interaction,
    city_id: str
):
    await interaction.response.defer(ephemeral=True)

    try:
        if interaction.guild is None:
            await interaction.followup.send(
                "Execute dentro do servidor.",
                ephemeral=True
            )
            return

        result = (
            supabase.table("players")
            .select("*")
            .eq("city_id", city_id)
            .execute()
        )

        if not result.data:
            await interaction.followup.send(
                "ID não encontrado.",
                ephemeral=True
            )
            return

        player = result.data[0]
        discord_id = player.get("discord_user_id")

        if discord_id:
            try:
                member = await interaction.guild.fetch_member(int(discord_id))
                role = interaction.guild.get_role(ROLE_ID)

                if role:
                    await member.remove_roles(role)

            except discord.NotFound:
                pass

        supabase.table("players").update({
            "discord_user_id": None,
            "authorized": False
        }).eq("city_id", city_id).execute()

        await interaction.followup.send(
            f"Personagem {city_id} desvinculado.",
            ephemeral=True
        )

    except Exception as error:
        print(f"Erro ao desvincular: {error}")
        await interaction.followup.send(
            "Não foi possível concluir a operação.",
            ephemeral=True
        )


async def main():
    config = uvicorn.Config(
        app,
        host="0.0.0.0",
        port=int(os.getenv("PORT", "10000")),
        log_level="info"
    )

    server = uvicorn.Server(config)

    await asyncio.gather(
        bot.start(TOKEN),
        server.serve()
    )


if __name__ == "__main__":
    asyncio.run(main())

