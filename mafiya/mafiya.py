import random
import os
import asyncio
from PIL import Image, ImageDraw, ImageFont
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command

# =====================================================================
# 🔑 SOZLAMALAR
API_TOKEN = '8673986496:AAHdg849zdkAxtvEkhDghXX-CevKmZBlhg8'
OWNER_ID = 8438398134  # <--- FAQAT SHU YERGA O'ZINGIZNING TELEGRAM ID RAQAMINGIZNI YOZING
# =====================================================================

bot = Bot(token=API_TOKEN)
dp = Dispatcher()

# 📊 O'yin kesh bazasi
game_rooms = {}

# 🎭 5 kishilik o'yin uchun standart rollar ro'yxati
ROLES_LIST = ["Mafiya", "Komissar", "Doktor", "Tinch aholi", "Tinch aholi"]


# 🎨 Dinamik Karta yaratish funksiyasi
def create_card(player_name, role_name, bg_image_path):
    if os.path.exists(bg_image_path):
        base_image = Image.open(bg_image_path).convert("RGBA")
    else:
        # Rasm topilmasa, xato bermasligi uchun qorong'u fon yaratadi
        base_image = Image.new("RGBA", (600, 800), color=(30, 30, 40, 255))

    draw = ImageDraw.Draw(base_image)

    # Windows tizimidagi standart Arial shriftidan foydalanamiz
    try:
        font_name = ImageFont.truetype("C:\\Windows\\Fonts\\arial.ttf", 35)
        font_role = ImageFont.truetype("C:\\Windows\\Fonts\\arial.ttf", 50)
    except IOError:
        font_name = ImageFont.load_default()
        font_role = ImageFont.load_default()

    role_color = "#FF4500" if "Mafiya" in role_name else "#00FF7F"

    # Matnlarni rasm ustiga chizish
    draw.text((50, 550), f"O'yinchi: {player_name}", fill="#FFFFFF", font=font_name)
    draw.text((50, 620), f"Rol: {role_name}", fill=role_color, font=font_role)

    output_path = f"card_{player_name.replace(' ', '_')}.png"
    base_image.save(output_path)
    return output_path


# 🎮 1. Guruhda o'yinni boshlash buyrug'i
@dp.message(Command("start_mafia"), F.chat.type.in_({"group", "supergroup"}))
async def start_mafia_game(message: types.Message):
    chat_id = message.chat.id
    bot_user = await bot.get_me()

    # Yangi xonani sozlash
    game_rooms[chat_id] = {
        "players": {},
        "roles": {},
        "alive": {},
        "dead_vote_used": {},
        "status": "registration"
    }

    markup = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="O'yinga qo'shilish 🎭",
                                    url=f"https://t.me/{bot_user.username}?start=join_{chat_id}")]
    ])

    await message.reply(
        "✨ **MAFIYA O'YINI BOSHLANMOQDA!** ✨\n\n"
        "Quyidagi tugmani bosib botga o'ting va ro'yxatdan o'ting! O'yinchilar soni 5 taga yetganda start beriladi.",
        reply_markup=markup,
        parse_mode="Markdown"
    )


# 👤 2. Botning shaxsiysida guruh havolasini qabul qilish va ro'yxatga olish
@dp.message(Command("start"), F.chat.type == "private")
async def private_start(message: types.Message):
    args = message.text.split()

    if len(args) > 1 and args[1].startswith("join_"):
        group_id = int(args[1].replace("join_", ""))
        user_id = message.from_user.id
        user_name = message.from_user.full_name

        if group_id in game_rooms:
            room = game_rooms[group_id]

            if room["status"] != "registration":
                await message.answer("❌ Kechikdingiz, bu guruhda o'yin allaqachon boshlanib ketgan.")
                return

            if user_id not in room["players"]:
                # Foydalanuvchini o'yinga qo'shish
                room["players"][user_id] = user_name
                room["alive"][user_id] = True  # Barcha tirik
                room["dead_vote_used"][user_id] = False  # O'lgan ovozi ishlatilmagan

                await message.answer("✅ Siz o'yinga muvaffaqiyatli qo'shildingiz! Guruhga o'tib boshqalarni kuting.")

                current_players_count = len(room["players"])
                await bot.send_message(
                    chat_id=group_id,
                    text=f"➕ **{user_name}** o'yinga qo'shildi!\n👥 Jami o'yinchilar: `{current_players_count}/5`",
                    parse_mode="Markdown"
                )

                # 🚀 5 ta o'yinchi yig'ilsa, avtomatik boshlanadi
                if current_players_count == 5:
                    await start_role_distribution(group_id)
            else:
                await message.answer("ℹ️ Siz allaqachon bu o'yinga qo'shilgansiz.")
        else:
            await message.answer("❌ Faol o'yin topilmadi yoki havola eskirgan.")
    else:
        await message.answer(
            "Salom! Men kanalingiz uchun maxsus yaratilgan Mafiya botiman. 😎\nO'yinni guruhda yoqish uchun `/start_mafia` deb yozing.")


# 🃏 3. Rollarni taqsimlash va MAZFIY RO'YXATNI FAQAT SIZGA YUBORISH
async def start_role_distribution(group_id):
    room = game_rooms[group_id]
    room["status"] = "playing"

    await bot.send_message(group_id,
                           "🚀 **Hamma o'yinchilar yig'ildi! Rollar tarqatilmoqda...**\nShaxsiy xabarlaringizni tekshiring! 🤐",
                           parse_mode="Markdown")

    players = room["players"]
    user_ids = list(players.keys())

    shuffled_roles = ROLES_LIST.copy()
    random.shuffle(shuffled_roles)

    # 👑 FAQAT SIZ UCHUN yuboriladigan maxfiy hisobot matni
    admin_report = f"👑 **MAFIYA ADMIN PANELI (FAQAT SIZ UCHUN)** 👑\n" \
                   f"📍 Guruh ID: `{group_id}`\n\n**O'yinchilar va ularning haqiqiy rollari:**\n"

    for user_id in user_ids:
        role = shuffled_roles.pop()
        room["roles"][user_id] = role
        player_name = players[user_id]

        # Siz uchun hisobotga qo'shamiz
        admin_report += f"👤 {player_name} — 🎭 **{role}** (Tirik 🟢)\n"

        # Grafik shablonni tanlash
        bg_img = "civilian.png"
        if role == "Mafiya":
            bg_img = "mafia.png"
        elif role == "Komissar":
            bg_img = "sheriff.png"
        elif role == "Doktor":
            bg_img = "doctor.png"

        # Rasm yaratish
        card_file = create_card(player_name, role, bg_img)

        try:
            # O'yinchining o'ziga faqat o'z kartasini yuborish
            photo = types.FSInputFile(card_file)
            await bot.send_photo(
                chat_id=user_id,
                photo=photo,
                caption=f"🎭 **Sizning maxfiy kartangiz!**\n\nRolingiz: **{role}**\n\n*Ogohlantirish: Rolingizni sir saqlang!*",
                parse_mode="Markdown"
            )
            if os.path.exists(card_file): os.remove(card_file)
        except Exception as e:
            print(f"Kartani yuborishda xato: {e}")
            await bot.send_message(user_id, f"Sizning rolingiz: **{role}** (Rasm yuklanmadi)")

    # 👑 Guruhda o'yinni kim boshlaganidan qat'i nazar, barcha rollar FAQAT SIZGA boradi:
    try:
        await bot.send_message(chat_id=OWNER_ID, text=admin_report, parse_mode="Markdown")
    except Exception as e:
        print(f"Loyiha egasiga xabar yuborishda xatolik (Botga shaxsiydan start bosganingizni tekshiring): {e}")

    await asyncio.sleep(2)
    await start_voting_day(group_id)


# 🗳 4. Kun rejasi: Guruhda ovoz berish tugmalari
async def start_voting_day(group_id):
    room = game_rooms[group_id]

    markup_list = []
    for p_id, p_name in room["players"].items():
        if room["alive"][p_id]:
            markup_list.append(
                [types.InlineKeyboardButton(text=f"❌ {p_name} ni osish", callback_data=f"vote_{group_id}_{p_id}")])

    markup = types.InlineKeyboardMarkup(inline_keyboard=markup_list)

    await bot.send_message(
        chat_id=group_id,
        text="☀️ **SHAHARDA KUN REJASI!** ☀️\n\nKimdan shubhalanyapsiz? Quyidagi o'yinchilardan biriga ovoz bering.\n"
             "⚠️ *Eslatma: O'lgan o'yinchilar ham hayoti davomida faqat 1 marta vasiyat ovozi bera oladilar!*",
        reply_markup=markup,
        parse_mode="Markdown"
    )


# 🎛 5. Ovoz berish tugmalari bosilganda ishlaydigan logika
@dp.callback_query(F.data.startswith("vote_"))
async def process_voting(callback: types.CallbackQuery):
    data_parts = callback.data.split("_")
    group_id = int(data_parts[1])
    target_id = int(data_parts[2])

    voter_id = callback.from_user.id
    voter_name = callback.from_user.full_name

    room = game_rooms.get(group_id)
    if not room:
        await callback.answer("Faol o'yin topilmadi.", show_alert=True)
        return

    if voter_id not in room["players"]:
        await callback.answer("Siz bu o'yinda ishtirok etmayapsiz!", show_alert=True)
        return

    is_alive = room["alive"].get(voter_id, False)
    vote_used = room["dead_vote_used"].get(voter_id, False)
    target_name = room["players"][target_id]

    # --- O'LGAN ODAM OVOZ BERGANDA ---
    if not is_alive:
        if vote_used:
            await callback.answer("❌ Siz o'lgansiz va 1 martalik vasiyat ovozingizdan foydalanib bo'lgansiz!",
                                  show_alert=True)
            return
        else:
            room["dead_vote_used"][voter_id] = True
            await callback.answer("👻 Vasiyat ovozingiz qabul qilindi!")
            await bot.send_message(group_id,
                                   f"👻 **O'lik arvoh ({voter_name})** o'zining yagona haqqidan foydalanib, **{target_name}**ga qarshi ovoz berdi!")
            return

    # --- TIRIK ODAM OVOZ BERGANDA ---
    await callback.answer(f"Siz {target_name}ga ovoz berdingiz!")
    await bot.send_message(group_id, f"🗳 **{voter_name}** -> **{target_name}**ga qarshi ovoz berdi.")


# 🚀 Botni ishga tushirish (Main)
async def main():
    print("🤖 Mafiya boti (Owner-Mode) muvaffaqiyatli ishga tushdi!")
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())