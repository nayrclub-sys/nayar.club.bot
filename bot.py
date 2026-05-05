
import logging
import os
import re
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, ConversationHandler
import database

# Enable logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logging.getLogger("httpx").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)

# Bot Token from environment variable
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_IDS = [int(admin_id) for admin_id in os.getenv("ADMIN_IDS", "").split(",") if admin_id]

# Conversation states for /add command
CODE, NAME, SIZE, COLOR, PRICE, STOCK, PHOTO = range(7)

# Helper function to check if user is admin
def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS

# --- Customer Commands ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message when the command /start is issued."""
    user = update.effective_user
    await update.message.reply_html(
        f"Hi {user.mention_html()}!",
    )
    await update.message.reply_text("Welcome from NAYR Club ဘာများကူညီပေးရမလည်းဗျ")

async def products_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Lists all products."""
    products = database.get_all_products()
    if not products:
        await update.message.reply_text("လောလောဆယ် ပစ္စည်းစာရင်း မရှိသေးပါဘူး။")
        return

    for product in products:
        message = (
            f"Code: {product.get(\'Code\', \'N/A\')}\n"
            f"Name: {product.get(\'Name\', \'N/A\')}\n"
            f"Size: {product.get(\'Size\', \'N/A\')}\n"
            f"Color: {product.get(\'Color\', \'N/A\')}\n"
            f"Price: {product.get(\'Price\', \'N/A\')} ကျပ်\n"
            f"Stock: {product.get(\'Stock\', \'N/A\')}"
        )
        if product.get("Photo"):
            await update.message.reply_photo(photo=product["Photo"], caption=message)
        else:
            await update.message.reply_text(message)

async def search_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Searches for products based on query."""
    query = " ".join(context.args).strip()
    if not query:
        await update.message.reply_text("ရှာဖွေလိုသော ပစ္စည်း Code သို့မဟုတ် Name ကို ရိုက်ထည့်ပါ။ ဥပမာ: `/search T-Shirt` သို့မဟုတ် `/search 101`")
        return

    found_products = database.find_product(query)
    if found_products:
        for product in found_products:
            message = (
                f"Code: {product.get(\'Code\', \'N/A\')}\n"
                f"Name: {product.get(\'Name\', \'N/A\')}\n"
                f"Size: {product.get(\'Size\', \'N/A\')}\n"
                f"Color: {product.get(\'Color\', \'N/A\')}\n"
                f"Price: {product.get(\'Price\', \'N/A\')} ကျပ်\n"
                f"Stock: {product.get(\'Stock\', \'N/A\')}"
            )
            if product.get("Photo"):
                await update.message.reply_photo(photo=product["Photo"], caption=message)
            else:
                await update.message.reply_text(message)
    else:
        await update.message.reply_text(f"\"{query}\" နှင့် ကိုက်ညီသော ပစ္စည်း ရှာမတွေ့ပါ။")

async def payment_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Provides payment methods information."""
    await update.message.reply_text(
        "NAYR Club မှ KBZPay နှင့် WavePay တို့ဖြင့် ငွေပေးချေမှုများကို လက်ခံပါသည်။\n\n"\
        "KBZPay: 09XXXXXXXXX (NAYR Club)\n"\
        "WavePay: 09YYYYYYYYY (NAYR Club)\n\n"\
        "ငွေလွှဲပြီးပါက screenshot ပို့ပေးပါရန်။"
    )

async def shipping_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Provides shipping information."""
    await update.message.reply_text(
        "NAYR Club မှ Ninja Van ဖြင့် ပို့ဆောင်ပေးပါသည်။\n\n"\
        "ပို့ဆောင်ခ ခန့်မှန်းခြေ:\n"\
        "- Yangon: 3000 ကျပ်\n"\
        "- Mandalay: 4000 ကျပ်\n"\
        "- အခြားနယ်များ: 5000 - 7000 ကျပ် (အကွာအဝေးပေါ်မူတည်၍)\n\n"\
        "ပစ္စည်းပို့ပြီးပါက Ninja Van Tracking Number ကို ပို့ပေးပါမည်။ Tracking ပြုလုပ်ရန်အတွက် Ninja Van website သို့မဟုတ် app တွင် ထည့်သွင်းစစ်ဆေးနိုင်ပါသည်။ (Ninja Van API integration placeholder)"
    )

async def free_text_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles free text queries for products."""
    text = update.message.text.lower()

    # Check for specific keywords for payment/shipping first
    if "ငွေဘယ်လိုပေးရမလဲ" in text or "payment" in text:
        await payment_command(update, context)
        return
    if "ပို့ဆောင်ခ" in text or "shipping" in text or "ပို့ဆောင်ပေး" in text:
        await shipping_command(update, context)
        return

    # Try to extract product code or name from free text
    match_code = re.search(r'(?:code|item|ပစ္စည်း|နံပါတ်)\s*(\d+)', text)
    match_name = re.search(r'(?:shirt|t-shirt|dress|jeans|hoodie|အင်္ကျီ|ဘောင်းဘီ|ဂါဝန်)\s*([a-zA-Z0-9\s]+)', text)

    query = ""
    if match_code:
        query = match_code.group(1)
    elif match_name:
        query = match_name.group(0).strip() # Take the whole matched phrase
    else:
        # Fallback to using the whole text as query if no specific pattern found
        query = text

    found_products = database.find_product(query)
    if found_products:
        for product in found_products:
            message = (
                f"Code: {product.get(\'Code\', \'N/A\')}\n"
                f"Name: {product.get(\'Name\', \'N/A\')}\n"
                f"Size: {product.get(\'Size\', \'N/A\')}\n"
                f"Color: {product.get(\'Color\', \'N/A\')}\n"
                f"Price: {product.get(\'Price\', \'N/A\')} ကျပ်\n"
                f"Stock: {product.get(\'Stock\', \'N/A\')}"
            )
            if product.get("Photo"):
                await update.message.reply_photo(photo=product["Photo"], caption=message)
            else:
                await update.message.reply_text(message)
    else:
        await update.message.reply_text("တောင်းပန်ပါတယ်၊ ရှာမတွေ့ပါဘူး။ တခြားပစ္စည်းများ ရှာဖွေလိုပါသလား။")

# --- Admin Commands ---

async def admin_check(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("ဤ command ကို အသုံးပြုရန် admin ခွင့်ပြုချက် လိုအပ်ပါသည်။")
        return False
    return True

async def add_product_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Starts the conversation to add a new product."""
    if not await admin_check(update, context):
        return ConversationHandler.END
    await update.message.reply_text("ပစ္စည်းအသစ်ထည့်ရန် Code ကို ရိုက်ထည့်ပါ။ (ဥပမာ: 101)")
    return CODE

async def add_product_code(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    code = update.message.text.strip()
    if database.get_product_by_code(code):
        await update.message.reply_text("ဤ Code ဖြင့် ပစ္စည်းရှိပြီးသားဖြစ်သည်။ အခြား Code တစ်ခု ထည့်ပါ။")
        return CODE
    context.user_data["add_product"] = {"Code": code}
    await update.message.reply_text("ပစ္စည်းအမည် (Name) ကို ရိုက်ထည့်ပါ။ (ဥပမာ: T-Shirt)")
    return NAME

async def add_product_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["add_product"]["Name"] = update.message.text.strip()
    await update.message.reply_text("Size ကို ရိုက်ထည့်ပါ။ (ဥပမာ: S/M/L/XL)")
    return SIZE

async def add_product_size(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["add_product"]["Size"] = update.message.text.strip()
    await update.message.reply_text("Color ကို ရိုက်ထည့်ပါ။ (ဥပမာ: Red)")
    return COLOR

async def add_product_color(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["add_product"]["Color"] = update.message.text.strip()
    await update.message.reply_text("Price ကို ရိုက်ထည့်ပါ။ (ကျပ်) (ဥပမာ: 15000)")
    return PRICE

async def add_product_price(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    try:
        price = int(update.message.text.strip())
        context.user_data["add_product"]["Price"] = price
        await update.message.reply_text("Stock အရေအတွက်ကို ရိုက်ထည့်ပါ။ (ဥပမာ: 10)")
        return STOCK
    except ValueError:
        await update.message.reply_text("Price ကို ဂဏန်းဖြင့်သာ ရိုက်ထည့်ပါ။")
        return PRICE

async def add_product_stock(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    try:
        stock = int(update.message.text.strip())
        context.user_data["add_product"]["Stock"] = stock
        await update.message.reply_text("Photo link ကို ရိုက်ထည့်ပါ။ (ဥပမာ: https://i.imgur.com/example.jpg)")
        return PHOTO
    except ValueError:
        await update.message.reply_text("Stock ကို ဂဏန်းဖြင့်သာ ရိုက်ထည့်ပါ။")
        return STOCK

async def add_product_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["add_product"]["Photo"] = update.message.text.strip()
    product_data = context.user_data["add_product"]
    success = database.add_product(
        product_data["Code"],
        product_data["Name"],
        product_data["Size"],
        product_data["Color"],
        product_data["Price"],
        product_data["Stock"],
        product_data["Photo"]
    )
    if success:
        await update.message.reply_text(f"Code {product_data["Code"]} ပစ္စည်းကို အောင်မြင်စွာ ထည့်သွင်းပြီးပါပြီ။")
    else:
        await update.message.reply_text(f"Code {product_data["Code"]} ပစ္စည်း ထည့်သွင်းရာတွင် အမှားအယွင်း ရှိခဲ့ပါသည်။")
    context.user_data.clear()
    return ConversationHandler.END

async def cancel_add_product(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancels the product addition process."""
    await update.message.reply_text("ပစ္စည်းထည့်သွင်းခြင်းကို ဖျက်သိမ်းလိုက်ပါပြီ။")
    context.user_data.clear()
    return ConversationHandler.END

async def update_product_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Starts the conversation to update a product."""
    if not await admin_check(update, context):
        return ConversationHandler.END
    if not context.args:
        await update.message.reply_text("ပြင်ဆင်လိုသော ပစ္စည်း၏ Code ကို ထည့်ပါ။ ဥပမာ: `/update 101`")
        return ConversationHandler.END
    
    code = context.args[0]
    product = database.get_product_by_code(code)
    if not product:
        await update.message.reply_text(f"Code {code} ဖြင့် ပစ္စည်း ရှာမတွေ့ပါ။")
        return ConversationHandler.END
    
    context.user_data["update_product"] = {"Code": code}
    await update.message.reply_text(
        f"Code {code} အတွက် မည်သည့်အချက်အလက်ကို ပြင်ဆင်လိုပါသလဲ။\n"
        "Name, Size, Color, Price, Stock, Photo (တစ်ခုချင်းစီ ရိုက်ထည့်ပါ)"
    )
    return NAME # Reusing NAME state for update fields

async def update_product_field(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    field_value = update.message.text.strip()
    code = context.user_data["update_product"]["Code"]
    
    # Determine which field to update based on previous context or user input
    # This simple example assumes user types 'Name: NewName' or 'Price: 12345'
    # A more robust solution would involve inline keyboards or more states.
    
    parts = field_value.split(":", 1)
    if len(parts) == 2:
        field_name = parts[0].strip().lower()
        value = parts[1].strip()
        
        update_data = {}
        if field_name == "name":
            update_data["name"] = value
        elif field_name == "size":
            update_data["size"] = value
        elif field_name == "color":
            update_data["color"] = value
        elif field_name == "price":
            try:
                update_data["price"] = int(value)
            except ValueError:
                await update.message.reply_text("Price ကို ဂဏန်းဖြင့်သာ ရိုက်ထည့်ပါ။")
                return NAME # Stay in the same state
        elif field_name == "stock":
            try:
                update_data["stock"] = int(value)
            except ValueError:
                await update.message.reply_text("Stock ကို ဂဏန်းဖြင့်သာ ရိုက်ထည့်ပါ။")
                return NAME # Stay in the same state
        elif field_name == "photo":
            update_data["photo"] = value
        else:
            await update.message.reply_text("မမှန်ကန်သော အချက်အလက်။ Name, Size, Color, Price, Stock, Photo ထဲမှ တစ်ခုကို ရွေးပါ။")
            return NAME # Stay in the same state
            
        if update_data:
            success = database.update_product(code, **update_data)
            if success:
                await update.message.reply_text(f"Code {code} အတွက် အချက်အလက်များကို အောင်မြင်စွာ ပြင်ဆင်ပြီးပါပြီ။")
            else:
                await update.message.reply_text(f"Code {code} အတွက် အချက်အလက် ပြင်ဆင်ရာတွင် အမှားအယွင်း ရှိခဲ့ပါသည်။")
    else:
        await update.message.reply_text("ပုံစံမမှန်ပါ။ ဥပမာ: `Name: New T-Shirt` သို့မဟုတ် `Price: 20000`")
        return NAME # Stay in the same state

    context.user_data.clear()
    return ConversationHandler.END

async def delete_product_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Deletes a product by code."""
    if not await admin_check(update, context):
        return
    if not context.args:
        await update.message.reply_text("ဖျက်လိုသော ပစ္စည်း၏ Code ကို ထည့်ပါ။ ဥပမာ: `/delete 101`")
        return
    
    code = context.args[0]
    success = database.delete_product(code)
    if success:
        await update.message.reply_text(f"Code {code} ပစ္စည်းကို အောင်မြင်စွာ ဖျက်လိုက်ပါပြီ။")
    else:
        await update.message.reply_text(f"Code {code} ဖြင့် ပစ္စည်း ရှာမတွေ့ပါ သို့မဟုတ် ဖျက်၍ မရပါ။")

async def list_products_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Admin command to list all products."""
    if not await admin_check(update, context):
        return
    await products_command(update, context) # Reuse customer products listing

async def update_stock_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Updates stock for a product."""
    if not await admin_check(update, context):
        return
    if len(context.args) != 2:
        await update.message.reply_text("အသုံးပြုပုံ: `/stock <code_နံပါတ်> <အရေအတွက်>` ဥပမာ: `/stock 101 15`")
        return
    
    code = context.args[0]
    try:
        new_stock = int(context.args[1])
    except ValueError:
        await update.message.reply_text("အရေအတွက်ကို ဂဏန်းဖြင့်သာ ထည့်ပါ။")
        return
    
    success = database.update_product_stock(code, new_stock)
    if success:
        await update.message.reply_text(f"Code {code} အတွက် Stock ကို {new_stock} အဖြစ် ပြင်ဆင်ပြီးပါပြီ။")
    else:
        await update.message.reply_text(f"Code {code} ဖြင့် ပစ္စည်း ရှာမတွေ့ပါ သို့မဟုတ် Stock ပြင်ဆင်၍ မရပါ။")


def main() -> None:
    """Start the bot."""
    database.init_db() # Initialize SQLite database

    if not BOT_TOKEN:
        logger.error("BOT_TOKEN environment variable not set. Please set it before running the bot.")
        return

    application = Application.builder().token(BOT_TOKEN).build()

    # Customer Commands
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("products", products_command))
    application.add_handler(CommandHandler("search", search_command))
    application.add_handler(CommandHandler("payment", payment_command))
    application.add_handler(CommandHandler("shipping", shipping_command))
    
    # Admin Commands (Conversation Handlers for interactive flows)
    add_conv_handler = ConversationHandler(
        entry_points=[CommandHandler("add", add_product_start)],
        states={
            CODE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_code)],
            NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_name)],
            SIZE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_size)],
            COLOR: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_color)],
            PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_price)],
            STOCK: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_stock)],
            PHOTO: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_photo)],
        },
        fallbacks=[CommandHandler("cancel", cancel_add_product)],
    )
    application.add_handler(add_conv_handler)

    # Simple Admin Commands
    application.add_handler(CommandHandler("update", update_product_start))
    application.add_handler(CommandHandler("delete", delete_product_command))
    application.add_handler(CommandHandler("list", list_products_command))
    application.add_handler(CommandHandler("stock", update_stock_command))

    # Free text message handler (must be after command handlers)
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, free_text_query_handler))

    # Run the bot until the user presses Ctrl-C
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
