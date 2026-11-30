from telegram import InlineKeyboardButton, InlineKeyboardMarkup

def main_menu(is_admin=False):
    rows = [
        [InlineKeyboardButton('🛍 Browse services', callback_data='menu:services'), InlineKeyboardButton('🧾 My orders', callback_data='menu:orders')],
        [InlineKeyboardButton('💳 My wallet', callback_data='menu:wallet'), InlineKeyboardButton('👤 My profile', callback_data='menu:profile')],
        [InlineKeyboardButton('🎁 Referral', callback_data='menu:referral'), InlineKeyboardButton('💬 Support', callback_data='menu:support')],
    ]
    if is_admin:
        rows.append([InlineKeyboardButton('🛡 Admin information', callback_data='menu:admin')])
    return InlineKeyboardMarkup(rows)
