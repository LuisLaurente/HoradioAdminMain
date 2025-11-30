import os
import sys
# CORRECCIÓN IMPORTANTE:
sys.path.insert(0, os.path.dirname(__file__))

from flask import Flask, send_from_directory
from flask_cors import CORS
from models.user import db
from models.event import Event, Category, UserSettings
from routes.auth import auth_bp, init_oauth
from routes.events import events_bp
from routes.telegram import telegram_bp
from telegram_bot import init_telegram_bot
from scheduler import init_scheduler

app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), 'static'))
app.config['SECRET_KEY'] = 'asdf#FGSgvasgf$5$WGT'

# Configurar CORS
CORS(app, origins="*")

# Configurar OAuth
google = init_oauth(app)

# Configurar bot de Telegram
telegram_token = os.environ.get('TELEGRAM_BOT_TOKEN', 'your-telegram-bot-token')
telegram_bot = init_telegram_bot(telegram_token, app.app_context)

# Configurar scheduler de notificaciones
scheduler = init_scheduler(app.app_context)

# Registrar blueprints
app.register_blueprint(auth_bp, url_prefix='/auth')
app.register_blueprint(events_bp, url_prefix='/api')
app.register_blueprint(telegram_bp, url_prefix='/api')

# Configurar base de datos
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{os.path.join(os.path.dirname(__file__), 'database', 'app.db')}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

# Crear tablas
with app.app_context():
    db.create_all()

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    static_folder_path = app.static_folder
    if static_folder_path is None:
            return "Static folder not configured", 404

    if path != "" and os.path.exists(os.path.join(static_folder_path, path)):
        return send_from_directory(static_folder_path, path)
    else:
        index_path = os.path.join(static_folder_path, 'index.html')
        if os.path.exists(index_path):
            return send_from_directory(static_folder_path, 'index.html')
        else:
            return "index.html not found", 404

# Endpoint para obtener estado del scheduler (para debugging)
@app.route('/api/scheduler/status')
def scheduler_status():
    from scheduler import get_scheduler
    scheduler = get_scheduler()
    if scheduler:
        return scheduler.get_scheduler_status()
    else:
        return {'error': 'Scheduler not initialized'}, 500

if __name__ == '__main__':
    try:
        app.run(host='0.0.0.0', port=5000, debug=True)
    except KeyboardInterrupt:
        # Limpiar recursos al cerrar
        if scheduler:
            scheduler.shutdown()
        if telegram_bot:
            import asyncio
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(telegram_bot.stop_bot())
            loop.close()