import json
import os
import re
from pathlib import Path
import discord

TOKEN = os.getenv("DISCORD_TOKEN")
TARGET_ROLE_NAME = "newbie"
PLAYER_FILE = Path(__file__).with_name("player.json")

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.guilds = True
client= discord.Client(intents=intents)


def   baby():
    if  not PLAYER_FILE. exists():
        return []
    try:
        with PLAYER_FILE.open("r",    encoding="utf-8") as  file:
            data = json.load(file)
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            return data.get("members", [])
    except (json.JSONDecodeError, OSError):
        return []
    return []


def saveplayers(members):
    existing = baby()
    payload = list(existing)
    seen = set()
    for item in payload:
        member_id = str(item.get("id", "")).lower()
        member_name = str(item.get("name", "")).lower()
        if member_id:
            seen.add(f"id:{member_id}")
        if member_name:
            seen.add(f"name:{member_name}")
    for member in members:
        member_id = str(member.get("id", "")).lower()
        member_name = str(member.get("name", "")).lower()
        if member_id and f"id:{member_id}" in seen:
            continue
        if member_name and f"name:{member_name}" in seen:
            continue
        payload.append(member)
        if member_id:
            seen.add(f"id:{member_id}")
        if member_name:
            seen.add(f"name:{member_name}")
    with PLAYER_FILE.open("w", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)
    print(f"luu {len(payload)} thành viên vào {PLAYER_FILE.name}")




def normalizename(value):
    return (value or "").strip().lower()




def get_mod_guild_for_user(user):
    for guild in client.guilds:
        member = guild.get_member(user.id)
        if member and (member.guild_permissions.manage_messages or member.guild_permissions.administrator):
            return guild
    return None


def find_matching_player(discord_name=None, roblox_name=None, mention_member=None):
    players = baby()
    target_discord = normalizename(discord_name)
    target_roblox = normalizename(roblox_name)
    for player in players:
        saved_roblox_name = normalizename(player.get("name", ""))
        if target_roblox and target_roblox != saved_roblox_name:
            continue
        if target_discord:
            saved_display_name = normalizename(player.get("display_name", ""))
            if target_discord != saved_display_name:
                continue
        if mention_member:
            member_candidates = {
                normalizename(mention_member.display_name),
                normalizename(mention_member.name),
            }
            if normalizename(player.get("display_name", "")) not in member_candidates:
                continue
        return player
    return None

@client.event
async def onready():
    print(f"bot on {client.user} ({client.user.id})")
    all_members = []
    for guild in client.guilds:
        role = discord.utils.get(guild.roles, name=TARGET_ROLE_NAME)
        if not role:
            continue
        members = [member for member in guild.members if role in member.roles]
        print(f"[ROLE {TARGET_ROLE_NAME}] Số member: {len(members)}")
        for member in members:
            print(f"discord: {member.display_name} ({member.name})")
            all_members.append(
                {
                    "id": str(member.id),
                    "name": member.name,
                    "display_name": member.display_name,
                    "guild_id": str(guild.id),
                    "guild_name": guild.name,
                }
            )
    saveplayers(all_members)
    print(f"Đã đọc dữ liệu từ {PLAYER_FILE.name}: {len(baby())} bản ghi")


@client.event
async def on_message(message):
    if message.author.bot:
        return

    content = message.content.strip()
    lower_content = content.lower()

    if isinstance(message.channel, discord.DMChannel):
        if lower_content.startswith("/thongbao"):
            mod_guild = get_mod_guild_for_user(message.author)
            if mod_guild is None:
                await message.author.send("Bạn không có quyền dùng lệnh này.")
                return

            target_name = "tryout-ping"
            payload = content
            if payload.startswith("/thongbao+"):
                payload = payload[len("/thongbao+"):].strip()
            elif payload.startswith("/thongbao"):
                payload = payload[len("/thongbao"):].strip()

            if payload.startswith("#"):
                target_name = payload[1:].split()[0].strip()
                payload = payload.split(None, 1)[1] if " " in payload else ""
            if not payload:
                await message.author.send(
                    "Sai cú pháp! Ví dụ:\n"
                  "/thongbao+Nội dung thông báo\n"
                    "hoặc\n"
                    "/thongbao #kênh Nội dung thông báo"
                )
                return
            target_channel = discord.utils.get(mod_guild.channels, name=target_name)
            if target_channel is None:
                await message.author.send(f"Không tìm thấy kênh {target_name} trong server này.")
                return

            await target_channel.send(f"@everyone\n{payload}")
            await message.author.send(f"Đã gửi thông báo đến kênh {target_channel.name}.")
            return
        if lower_content == "/help":
            await message.author.send(
                "**📖 Hướng dẫn sử dụng Bot Tryout-Ping**\n\n"
                "**👤 Người dùng thường:**\n"
                "`@name nguoi dung`\n"
          "Ví dụ: ` @anroibao12345`\n"
               "→ Kiểm tra xem tên Roblox của bạn đã được lưu chưa, nếu có sẽ nhận tin nhắn riêng.\n\n"
            "**🔧 Moderator (sử dụng trong kênh):**\n"
                "`/clean` - Dọn 100 tin nhắn gần nhất trong kênh tryout-ping\n"
        "`/clean #kênh` - Dọn 100 tin nhắn trong kênh cụ thể\n"
                "Ví dụ: `/clean #announcements`\n\n"
                "**📢 Gửi thông báo (DM cho bot - chỉ Moderator):**\n"
                "`/thongbao+Nội dung`\n"
                "`/thongbao Nội dung` (gửi vào kênh tryout-ping mặc định)\n"
                "`/thongbao #kênh Nội dung` (gửi vào kênh cụ thể)\n"
                "Ví dụ: `/thongbao #tryout-ping Thử thách bắt đầu lúc 20:00`\n\n"
                "**ℹ️ Thông tin:**\n"
                "`/help` - Xem hướng dẫn này"
            )
            return

        return
    if lower_content == "/help":
        await message.channel.send(
            "**📖 Hướng dẫn sử dụng Bot Tryout-Ping**\n\n"
            "**👤 Người dùng thường:**\n"
            "`@ten nguoi dung`\n"
            "Ví dụ: ` @anroibao12345`\n"
            "→ Kiểm tra xem tên Roblox của bạn đã được lưu chưa, nếu có sẽ nhận tin nhắn riêng.\n\n"
            "**🔧 Moderator:**\n"
            "`/clean` - Dọn 100 tin nhắn gần nhất trong kênh tryout-ping\n"
            "`/clean #kênh` - Dọn 100 tin nhắn trong kênh cụ thể\n"
            "Ví dụ: `/clean #announcements`\n\n"
            "**📢 Gửi thông báo (DM cho bot):**\n"
            "`/thongbao+Nội dung`\n"
            "`/thongbao Nội dung` (gửi vào kênh tryout-ping mặc định)\n"
            "`/thongbao #kênh Nội dung` (gửi vào kênh cụ thể)\n"
            "Ví dụ: `/thongbao #tryout-ping Thử thách bắt đầu lúc 20:00`\n\n"
            "**ℹ️ Thông tin:**\n"
            "`/help` - Xem hướng dẫn này"
        )
        return
    if lower_content.startswith("/clean"):
        if not (
            message.author.guild_permissions.manage_messages
            or message.author.guild_permissions.administrator
        ):
            await message.reply("Bạn không có quyền dùng lệnh này.")
            return

        target_channel = message.channel
        parts = content.split()
        
        if len(parts) > 1 and parts[1].startswith("#"):
            channel_name = parts[1][1:].strip()
            target_channel = discord.utils.get(message.guild.channels, name=channel_name)
            if target_channel is None:
                await message.reply(f"Không tìm thấy kênh {channel_name} trong server này.")
                return
        elif "tryout-ping" not in message.channel.name.lower():
            await message.reply("Lệnh /clean chỉ hoạt động trong kênh tryout-ping hoặc cần chỉ định kênh.")
            return

        deleted = await target_channel.purge(limit=100)
        await message.channel.send(f"Đã dọn sạch {len(deleted)} tin nhắn trong kênh {target_channel.name}.", delete_after=5)
        return

    if "tryout-ping" not in lower_content:
        if message.guild and message.channel.name.lower() == "tryout-ping":
            if not message.mentions and not message.author.bot:
                try:
                    await message.delete()
                    print(f"[AUTO-DELETE] Đã xóa tin nhắn từ {message.author.id} trong kênh tryout-ping")
                except discord.Forbidden:
                    print(f"[AUTO-DELETE] Không thể xóa tin nhắn: quyền bị tắt")
                except Exception as e:
                    print(f"[AUTO-DELETE] Lỗi khi xóa: {e}")
        return

    discord_name = None
    roblox_name = None
    match = re.search(r"/tryout\s+([A-Za-z0-9_.\-]+)", content, re.IGNORECASE)

    if match:
        discord_name = match.group(1).strip()
    elif message.mentions:
        mentioned_member = message.mentions[0]
        discord_name = mentioned_member.display_name or mentioned_member.name

    if not discord_name:
        print("[TRYOUT-PING] true")
        return

    if not match and not message.mentions:
        await message.channel.send(
            "Sai cú pháp! Hướng dẫn:\n"
            "@name nguoi dung dis"
        )
        return

    target_member = None
    if message.mentions and message.mentions[0]:
        target_member = message.mentions[0]
    else:
        for member in message.guild.members:
            if normalizename(member.display_name) == normalizename(discord_name) or normalizename(member.name) == normalizename(discord_name):
                target_member = member
                break

    player_match = find_matching_player(discord_name=discord_name, roblox_name=roblox_name, mention_member=target_member)
    print(f"[TRYOUT-PING] true - discord: {discord_name} - roblox: {roblox_name or 'N/A'} - match: {bool(player_match)}")

    if player_match and target_member:
        try:
            await target_member.send(
                f"Chào bạn, {target_member.display_name}! Tên Roblox của bạn đã trùng khớp với dữ liệu trong hệ thống."
            )
            print(f"[DM] Đã gửi tin nhắn chào cho {target_member.id}")
        except discord.Forbidden:
            print(f"[DM] Không gửi được tin nhắn riêng cho {target_member.id}: quyền DM bị tắt")
        except Exception as e:
            print(f"[DM] Lỗi khi gửi tin nhắn riêng cho {target_member.id}: {e}")

    print("[TRYOUT-PING] true")

if __name__ == "__main__":
        client.run(TOKEN)
