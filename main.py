import aiohttp
import discord
import asyncio

TOKEN = "TOKEN"
GUILD_ID_1 = GUILD1
GUILD_ID_2 = GUILD2

WEBHOOK_URL_1 = "WEBHOOK1"
WEBHOOK_URL_2 = "WEBHOOK2"
RATE_LIMIT_WEBHOOK_URL = "RATE_LIMIT_WEBHOOK"

class MyClient(discord.Client):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.session = None

    async def setup_hook(self):
        self.session = aiohttp.ClientSession()
        print("HTTP session created")

    async def on_ready(self):
        print(f'Logged in as {self.user}')

        guild1 = self.get_guild(GUILD_ID_1)
        if guild1:
            print(f'Connected to guild 1: {guild1.name} (ID: {guild1.id})')
        else:
            print(f'Failed to connect to guild 1 with ID: {GUILD_ID_1}')

        guild2 = self.get_guild(GUILD_ID_2)
        if guild2:
            print(f'Connected to guild 2: {guild2.name} (ID: {guild2.id})')
        else:
            print(f'Failed to connect to guild 2 with ID: {GUILD_ID_2}')

    async def send_to_webhook(self, url, data, webhook_name):
        if not self.session:
            print("HTTP session not initialized")
            return

        try:
            async with self.session.post(url, json=data) as response:
                if response.status == 204:
                    print(f'Message forwarded to {webhook_name}: {data.get("content", "No content")}')
                elif response.status == 429:
                    try:
                        response_json = await response.json()
                        retry_after = response_json.get("retry_after", 1)
                    except:
                        retry_after = 1
                    
                    print(f'Rate limited. Retrying after {retry_after} seconds.')

                    rate_limit_data = {
                        "content": f"Rate limit encountered for {webhook_name}. Retrying after {retry_after} seconds.",
                        "username": "Rate Limit Monitor"
                    }
                    try:
                        async with self.session.post(RATE_LIMIT_WEBHOOK_URL, json=rate_limit_data) as rl_response:
                            pass
                    except Exception as rl_e:
                        print(f'Failed to send rate limit notification: {rl_e}')
                    
                    await asyncio.sleep(retry_after)
                    await self.send_to_webhook(url, data, webhook_name)
                else:
                    text = await response.text()
                    print(f'Failed to send message to {webhook_name}: {response.status}, {text}')
        except Exception as e:
            print(f'Error sending to {webhook_name}: {e}')

    async def on_message(self, message):
        if message.author == self.user:
            return

        if not message.guild or message.guild.id not in [GUILD_ID_1, GUILD_ID_2]:
            return

        if message.guild.id == GUILD_ID_1:
            webhook_url = WEBHOOK_URL_1
            webhook_name = f"Webhook for Guild 1 ({message.guild.name})"
        elif message.guild.id == GUILD_ID_2:
            webhook_url = WEBHOOK_URL_2
            webhook_name = f"Webhook for Guild 2 ({message.guild.name})"
        else:
            return  # Should not reach here due to earlier check

        clean_content = message.content.replace("@everyone", "@\u200beveryone").replace("@here", "@\u200bhere")
        avatar_url = str(message.author.avatar.url) if message.author.avatar else None

        embed = discord.Embed(description=clean_content, color=discord.Color.random())
        embed.set_author(name=message.author.name, icon_url=avatar_url)
        embed.set_footer(text=f"Message from {message.channel.name} in {message.guild.name}")

        data = {
            "embeds": [embed.to_dict()],
            "username": message.author.name,
            "avatar_url": avatar_url
        }

        await self.send_to_webhook(webhook_url, data, webhook_name)

        for attachment in message.attachments:
            attachment_embed = discord.Embed(description="Attachment:", color=discord.Color.random())
            attachment_embed.set_author(name=message.author.name, icon_url=avatar_url)
            attachment_embed.set_image(url=attachment.url)
            attachment_embed.set_footer(text=f"Attachment from {message.channel.name} in {message.guild.name}")

            attachment_data = {
                "embeds": [attachment_embed.to_dict()],
                "username": message.author.name,
                "avatar_url": avatar_url
            }
            await self.send_to_webhook(webhook_url, attachment_data, webhook_name)

        for embed in message.embeds:
            embed_data = {
                "username": message.author.name,
                "avatar_url": avatar_url,
                "embeds": [embed.to_dict()]
            }
            await self.send_to_webhook(webhook_url, embed_data, webhook_name)

    async def close(self):
        if self.session:
            await self.session.close()
            print("HTTP session closed")
        await super().close()

client = MyClient()
client.run(TOKEN)