import logging
import os
from threading import Thread
from werkzeug.serving import make_server
from app import create_app
from app.extensions import db
from app.bot import build_bot

logging.basicConfig(level=os.getenv('LOG_LEVEL', 'INFO'), format='%(asctime)s %(levelname)s %(name)s: %(message)s')
# HTTPX logs request URLs; Telegram bot URLs contain the bot token. Never log them.
logging.getLogger('httpx').setLevel(logging.WARNING)
logging.getLogger('httpcore').setLevel(logging.WARNING)
logger = logging.getLogger('boosthub')

def run_health_server(flask_app):
    port = int(os.getenv('PORT', '10000'))
    server = make_server('0.0.0.0', port, flask_app)
    server.serve_forever()

def main():
    token = os.getenv('TELEGRAM_BOT_TOKEN', '').strip()
    if not token:
        raise RuntimeError('TELEGRAM_BOT_TOKEN is missing. Add it to the environment.')
    flask_app = create_app()
    with flask_app.app_context():
        db.create_all()
        Thread(target=run_health_server, args=(flask_app,), daemon=True).start()
        logger.info('BoostHub health endpoint started.')
        bot = build_bot(token)
        logger.info('Starting BoostHub Telegram polling.')
        bot.run_polling(allowed_updates=['message', 'callback_query'])

if __name__ == '__main__':
    main()
