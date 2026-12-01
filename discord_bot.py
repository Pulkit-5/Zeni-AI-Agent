import discord

from agent import agent
from agno.integrations.discord import DiscordClient


intents = discord.Intents.default()
intents.message_content = True

discord_agent = DiscordClient(
    agent,
    client=discord.Client(intents=intents)
)


if __name__ == "__main__":
    discord_agent.serve()