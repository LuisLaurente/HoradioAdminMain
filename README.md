# Instrucciones para correr el proyecto

1. **Instala Python 3.10+**  
   Descárgalo desde [python.org](https://www.python.org/downloads/).

2. **Descomprime el archivo .rar**  
   Usa WinRAR, 7-Zip o similar.

3. **Abre una terminal en la carpeta del proyecto**  
   (Shift + clic derecho > "Abrir ventana de PowerShell aquí")

4. **Crea y activa un entorno virtual**  
   ```powershell
   python -m venv venv
   .\venv\Scripts\activate
   ```

5. **Instala las dependencias**  
   ```powershell
   pip install -r requirements.txt
   ```

6. **Configura las variables de entorno**  
   Crea un archivo `.env` (si es necesario) y agrega tus claves, por ejemplo:
   ```
   TELEGRAM_BOT_TOKEN=tu-token-aqui
   ```

7. **Inicia el servidor**  
   ```powershell
   python src/main.py
   ```

---

**Notas:**
- Si falta el archivo `requirements.txt`, genera uno con:
  ```powershell
  pip freeze > requirements.txt
  ```
- Asegúrate de incluir todos los archivos necesarios en el .rar.