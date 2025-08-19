import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import requests
import base64
import time
import xml.etree.ElementTree as ET
import json
import os
import threading

TOKEN = "8450030998:AAG3mb8vOiPvClJ6-c7CtsehZ7ZYAYBrBKI"
bot = telebot.TeleBot(TOKEN)

DATA_FILE = "accounts.json"

if os.path.exists(DATA_FILE):
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        user_data = json.load(f)
else:
    user_data = {}

def save_data():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(user_data, f, ensure_ascii=False, indent=4)

def login(number, password, email):
    if number.startswith("0"):
        num = number[1:]
    else:
        num = number
    code = f"{email}:{password}"
    base64_bytes = base64.b64encode(code.encode("ascii"))
    xauth = "Basic " + base64_bytes.decode("ascii")
    urllog = "https://mab.etisalat.com.eg:11003/Saytar/rest/authentication/loginWithPlan"
    headerslog = {
        "applicationVersion": "2",
        "applicationName": "MAB",
        "Accept": "text/xml",
        "Authorization": xauth,
        "APP-BuildNumber": "964",
        "APP-Version": "27.0.0",
        "OS-Type": "Android",
        "OS-Version": "12",
        "APP-STORE": "GOOGLE",
        "Is-Corporate": "false",
        "Content-Type": "text/xml; charset=UTF-8",
        "Connection": "Keep-Alive",
        "Accept-Encoding": "gzip",
        "User-Agent": "okhttp/5.0.0-alpha.11"
    }
    datalog = """<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>
    <loginRequest><deviceId></deviceId><firstLoginAttempt>true</firstLoginAttempt>
    <platform>Android</platform><udid></udid></loginRequest>"""
    log = requests.post(urllog, headers=headerslog, data=datalog)
    if "true" in log.text:
        ck = log.headers.get("Set-Cookie", "").split(";")[0]
        auth_token = log.headers.get("auth", "")
        return {"number": num, "cookie": ck, "auth_token": auth_token}
    else:
        return None

def unsubscribe(number, auth_token, cookie):
    url = "https://mab.etisalat.com.eg:11003/Saytar/rest/servicemanagement/submitOrderV2"
    payload = f"""<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>
    <submitOrderRequest><mabOperation></mabOperation>
    <msisdn>{number}</msisdn>
    <operation>UNSUBSCRIBE_FANZONE</operation>
    <productName>MAIN_FAN_ZONE</productName></submitOrderRequest>"""
    headers = {
        'User-Agent': "okhttp/5.0.0-alpha.11",
        'Accept': "text/xml",
        'applicationVersion': "2",
        'applicationName': "MAB",
        'Language': "ar",
        'APP-BuildNumber': "10625",
        'APP-Version': "32.0.0",
        'OS-Type': "Android",
        'auth': f"Bearer {auth_token}",
        'Is-Corporate': "false",
        'Content-Type': "text/xml; charset=UTF-8",
        'Cookie': cookie
    }
    res = requests.post(url, data=payload, headers=headers).text
    return "تم الغاء الاشتراك في العرض 😎❤️" if "true" in res else "❌ فشل في إلغاء الاشتراك"

def subscribe_multiple(number, auth_token, cookie, chat_id):
    for _ in range(5):
        url = "https://mab.etisalat.com.eg:11003/Saytar/rest/servicemanagement/submitOrderV2"
        payload = f"""<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>
        <submitOrderRequest><mabOperation></mabOperation>
        <msisdn>{number}</msisdn>
        <operation>ACTIVATE</operation>
        <productName>ALBUMS_FAN_ZONE</productName></submitOrderRequest>"""
        headers = {
            'User-Agent': "okhttp/5.0.0-alpha.11",
            'Accept': "text/xml",
            'applicationVersion': "2",
            'applicationName': "MAB",
            'Language': "ar",
            'APP-BuildNumber': "10651",
            'APP-Version': "33.2.0",
            'OS-Type': "Android",
            'auth': f"Bearer {auth_token}",
            'Is-Corporate': "false",
            'Content-Type': "text/xml; charset=UTF-8",
            'Cookie': cookie
        }
        res = requests.post(url, data=payload, headers=headers).text
        bot.send_message(chat_id, "تم الاشتراك في العرض بنجاح✅❤️" if "true" in res else "❌ فشل في الاشتراك")
        time.sleep(1)

def check_consumption(number, auth_token, cookie):
    url = f"https://mab.etisalat.com.eg:11003/Saytar/rest/servicemanagement/getGenericConsumptionsV2?requestParam=%3CdialAndLanguageRequest%3E%3CsegmentId%3EAHLAN%3C%2FsegmentId%3E%3CsubscriberNumber%3E{number}%3C%2FsubscriberNumber%3E%3Clanguage%3E1%3C%2Flanguage%3E%3CshortCode%3EMNG1%3C%2FshortCode%3E%3C%2FdialAndLanguageRequest%3E"
    headers = {
        'User-Agent': "okhttp/5.0.0-alpha.11",
        'Accept': "text/xml",
        'applicationVersion': "2",
        'applicationName': "MAB",
        'Language': "ar",
        'APP-BuildNumber': "10625",
        'APP-Version': "32.0.0",
        'OS-Type': "Android",
        'auth': f"Bearer {auth_token}",
        'Is-Corporate': "false",
        'Cookie': cookie
    }
    res = requests.get(url, headers=headers).text
    try:
        root = ET.fromstring(res)
        for val in root.iter("remainingValue"):
            return float(val.text)
    except:
        return None

def track_consumption(chat_id, login_data):
    remaining = check_consumption(login_data["number"], login_data["auth_token"], login_data["cookie"])
    consumption_msg = bot.send_message(chat_id, f"📊 الاستهلاك الحالي: {remaining} ميجا")
    last_remaining = remaining

    while True:
        time.sleep(2)
        remaining = check_consumption(login_data["number"], login_data["auth_token"], login_data["cookie"])
        if remaining is not None:
            if remaining != last_remaining:
                bot.edit_message_text(f"📊 الاستهلاك الحالي: {remaining} ميجا",
                                      chat_id=chat_id,
                                      message_id=consumption_msg.message_id)
                last_remaining = remaining
            if remaining < 20:
                bot.send_message(chat_id, "⚠️ الاستهلاك أقل من 20 ميجا — سيتم إعادة التفعيل...")
                unsub_msg = unsubscribe(login_data["number"], login_data["auth_token"], login_data["cookie"])
                bot.send_message(chat_id, unsub_msg)
                subscribe_multiple(login_data["number"], login_data["auth_token"], login_data["cookie"], chat_id)

@bot.message_handler(commands=["start"])
def start(message):
    if str(message.chat.id) in user_data:
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("🗑 حذف الحساب وإضافة جديد", callback_data="delete_and_new"))
        markup.add(InlineKeyboardButton("❌ إلغاء", callback_data="cancel"))
        bot.send_message(message.chat.id, "⚠️ لديك حساب مسجل بالفعل، اختر:", reply_markup=markup)
    else:
        bot.send_message(message.chat.id, "📱 أرسل رقم الهاتف:")
        bot.register_next_step_handler(message, get_number)

@bot.message_handler(commands=["delete"])
def delete_account(message):
    if str(message.chat.id) in user_data:
        del user_data[str(message.chat.id)]
        save_data()
        bot.send_message(message.chat.id, "✅ تم حذف الحساب بنجاح. أرسل /start لإضافة حساب جديد.")
    else:
        bot.send_message(message.chat.id, "ℹ️ لا يوجد حساب مسجل لحذفه.")

@bot.callback_query_handler(func=lambda call: call.data in ["delete_and_new", "cancel"])
def handle_existing_account(call):
    if call.data == "delete_and_new":
        del user_data[str(call.message.chat.id)]
        save_data()
        bot.send_message(call.message.chat.id, "📱 أرسل رقم الهاتف:")
        bot.register_next_step_handler(call.message, get_number)
    elif call.data == "cancel":
        bot.send_message(call.message.chat.id, "❌ تم إلغاء العملية.")

def get_number(message):
    user_data[str(message.chat.id)] = {"number": message.text}
    save_data()
    bot.send_message(message.chat.id, "🔑 أرسل كلمة المرور:")
    bot.register_next_step_handler(message, get_password)

def get_password(message):
    user_data[str(message.chat.id)]["password"] = message.text
    save_data()
    bot.send_message(message.chat.id, "📧 أرسل الإيميل:")
    bot.register_next_step_handler(message, get_email)

def get_email(message):
    user_data[str(message.chat.id)]["email"] = message.text
    save_data()
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🚀 بدء العملية", callback_data="start_process"))
    bot.send_message(message.chat.id, "✅ اضغط الزر لبدء العملية:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "start_process")
def process(call):
    bot.answer_callback_query(call.id)
    data = user_data[str(call.message.chat.id)]
    bot.send_message(call.message.chat.id, "🔄 جاري تسجيل الدخول...")
    login_data = login(data["number"], data["password"], data["email"])
    if login_data:
        bot.send_message(call.message.chat.id, "❤️‍🔥تم تسجيل الدخول❤️‍🔥")
        unsub_msg = unsubscribe(login_data["number"], login_data["auth_token"], login_data["cookie"])
        bot.send_message(call.message.chat.id, unsub_msg)
        subscribe_multiple(login_data["number"], login_data["auth_token"], login_data["cookie"], call.message.chat.id)
        bot.send_message(call.message.chat.id, "📡 جاري متابعة الاستهلاك...")
        threading.Thread(target=track_consumption, args=(call.message.chat.id, login_data), daemon=True).start()
    else:
        bot.send_message(call.message.chat.id, "❌ فشل تسجيل الدخول")

bot.polling()