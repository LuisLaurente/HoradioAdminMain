from flask import Blueprint, request, jsonify, session, redirect, url_for, current_app
from authlib.integrations.flask_client import OAuth
from models.user import db, User # Asegúrate de que 'db' y 'User' estén correctamente importados
from models.event import UserSettings # Asegúrate de que 'UserSettings' esté correctamente importado
from datetime import datetime
import os

# --- Configuración Inicial ---
auth_bp = Blueprint('auth', __name__)

# Inicialización de la extensión OAuth (Global)
# **Importante:** Esta variable global debe ser accesible para las rutas.
oauth = OAuth()

def init_oauth(app):
    """Inicializa la extensión OAuth con la aplicación Flask y registra el cliente de Google."""
    oauth.init_app(app)
    
    # Configurar Google OAuth
    google = oauth.register(
        name='google',
        client_id=os.environ.get('GOOGLE_CLIENT_ID', 'your-google-client-id'),
        client_secret=os.environ.get('GOOGLE_CLIENT_SECRET', 'your-google-client-secret'),
        server_metadata_url='https://accounts.google.com/.well-known/openid_configuration',
        client_kwargs={
            'scope': 'openid email profile'
        }
    )
    return google

# -----------------------------

@auth_bp.route('/login')
def login():
    """Iniciar el proceso de autenticación con Google."""
    try:
        # 💡 CORRECCIÓN AQUÍ: Accedemos directamente al cliente de Google registrado
        # a través del objeto 'oauth' global usando el nombre 'google'.
        google = oauth.google
        
        if not google:
            # Esta comprobación es útil si la inicialización (init_oauth) falló
            return jsonify({'error': 'Cliente Google OAuth no configurado correctamente. Verifique init_oauth.'}), 500
            
        # URL de redirección después de la autenticación
        redirect_uri = url_for('auth.callback', _external=True)
        
        # Iniciar la redirección de OAuth
        return google.authorize_redirect(redirect_uri)
        
    except Exception as e:
        # Se ha incluido el error específico para ayudar a la depuración
        return jsonify({'error': f'Error en el proceso de login: {str(e)}'}), 500

@auth_bp.route('/callback')
def callback():
    """Callback después de la autenticación con Google."""
    try:
        # 💡 CORRECCIÓN AQUÍ: Accedemos directamente al cliente de Google registrado
        google = oauth.google
        
        if not google:
            return jsonify({'error': 'Cliente Google OAuth no configurado correctamente.'}), 500
            
        # Obtener el token de acceso
        token = google.authorize_access_token()
        
        if not token:
            return jsonify({'error': 'No se pudo obtener el token de acceso'}), 400
            
        # Obtener información del usuario
        # Authlib lo obtiene automáticamente al solicitar el token si el scope incluye 'openid'
        user_info = token.get('userinfo') 
        
        if not user_info:
            return jsonify({'error': 'No se pudo obtener la información del usuario'}), 400
            
        # Buscar o crear el usuario en la base de datos
        user = User.query.filter_by(google_id=user_info['sub']).first()
        
        if not user:
            # Crear nuevo usuario
            user = User(
                google_id=user_info['sub'],
                email=user_info['email'],
                name=user_info['name'],
                picture=user_info.get('picture', ''),
                is_active=True,
                created_at=datetime.utcnow(),
                last_login=datetime.utcnow()
            )
            db.session.add(user)
            db.session.flush() # Obtener el ID antes del commit final
            
            # Crear configuraciones por defecto para el usuario
            user_settings = UserSettings(
                user_id=user.id,
                timezone='UTC',
                default_reminder_minutes=30,
                notifications_enabled=True,
                daily_summary_enabled=False,
                daily_summary_time='08:00'
            )
            db.session.add(user_settings)
            db.session.commit()
        else:
            # Actualizar última conexión
            user.last_login = datetime.utcnow()
            db.session.commit()
        
        # Guardar información del usuario en la sesión
        session['user_id'] = user.id
        session['user_name'] = user.name
        session['user_email'] = user.email
        session['user_picture'] = user.picture
        
        # Redirigir al dashboard (asumiendo que '/' es el dashboard)
        return redirect('/')
        
    except Exception as e:
        return jsonify({'error': f'Error en el callback: {str(e)}'}), 500

@auth_bp.route('/logout', methods=['POST'])
def logout():
    """Cerrar sesión del usuario."""
    try:
        session.clear()
        return jsonify({'message': 'Sesión cerrada exitosamente'}), 200
    except Exception as e:
        return jsonify({'error': f'Error al cerrar sesión: {str(e)}'}), 500

@auth_bp.route('/user')
def get_current_user():
    """Obtener información del usuario actual."""
    try:
        if 'user_id' not in session:
            return jsonify({'authenticated': False}), 401
            
        user_id = session['user_id']
        user = User.query.get(user_id)
        
        if not user:
            session.clear()
            return jsonify({'authenticated': False}), 401
            
        return jsonify({
            'authenticated': True,
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Error al obtener usuario: {str(e)}'}), 500

@auth_bp.route('/check')
def check_auth():
    """Verificar si el usuario está autenticado."""
    try:
        if 'user_id' in session:
            return jsonify({'authenticated': True}), 200
        else:
            return jsonify({'authenticated': False}), 200
    except Exception as e:
        return jsonify({'error': f'Error al verificar autenticación: {str(e)}'}), 500