"""
lector_serial.py
================
Lee los datos del Arduino por puerto serial,
los guarda en SQLite (Django ORM) y en Firebase Realtime Database.

Detecta automáticamente el puerto en Windows (COM) y Linux/Mac.

Uso:
    python lector_serial.py

Instalar dependencias:
    pip install pyserial firebase-admin django
"""

import os
import sys
import time
import serial
import django
import firebase_admin
from firebase_admin import credentials, db
from datetime import datetime
from serial.tools import list_ports

# ─── Configuración ───────────────────────────────────────────────────────────

BAUDRATE = 9600  # Velocidad de transmisión en baudios (debe coincidir con Serial.begin en Arduino)
FIREBASE_URL = 'https://estacion-33c7d-default-rtdb.firebaseio.com'  # URL de nuestra base de datos en tiempo real de Firebase

# Ruta absoluta hacia el archivo JSON que contiene las llaves de acceso secretas de Firebase SDK
CREDENCIALES_FIREBASE = os.path.join(
    os.path.dirname(__file__),
    'estacion-33c7d-firebase-adminsdk-fbsvc-7458615690.json'
)

# ─── Detección automática del puerto ─────────────────────────────────────────

def detectar_puerto():
    """Detecta automáticamente el puerto de conexión del Arduino en Windows, Linux y Mac."""
    puertos = list_ports.comports()  # Obtiene la lista de todos los puertos disponibles en el sistema
    posibles = []  # Lista para almacenar los puertos que parezcan ser un Arduino

    print("Buscando Arduino...\n")
    # Recorre e imprime cada puerto encontrado con su descripción de hardware
    for i, puerto in enumerate(puertos):
        print(f"  {i+1}) {puerto.device} - {puerto.description}")
        
        # Filtra si el nombre o descripción contiene palabras clave típicas de placas Arduino o chips seriales comunes
        if any(x in puerto.description for x in ["Arduino", "CH340", "USB Serial", "CP210", "UART"]) \
           or any(x in puerto.device for x in ["ttyACM", "ttyUSB"]):
            posibles.append(puerto.device)

    # Si encuentra exactamente un dispositivo que coincide con los filtros, lo selecciona de forma automática
    if len(posibles) == 1:
        print(f"\n Arduino detectado automáticamente en {posibles[0]}")
        return posibles[0]
        
    # Si encuentra más de un dispositivo compatible, le pide al usuario interactivos que seleccione cuál usar
    elif len(posibles) > 1:
        print("\n Se detectaron varios dispositivos posibles:")
        for i, dev in enumerate(posibles):
            print(f"  {i+1}) {dev}")
        eleccion = input("Selecciona el número del puerto: ")
        try:
            return posibles[int(eleccion) - 1]
        except (ValueError, IndexError):
            print(" Selección inválida.")
            return None
            
    # Si no detecta nada automáticamente, le permite al usuario escribir manualmente su puerto
    else:
        print("\n No se detectó ningún Arduino automáticamente.")
        eleccion = input("Ingresa el puerto manualmente (ej: COM5 o /dev/ttyACM0): ").strip()
        return eleccion if eleccion else None

# ─── Inicializar Django ───────────────────────────────────────────────────────

# Inserta la ruta del directorio actual en el sistema de módulos de Python
sys.path.insert(0, os.path.dirname(__file__))

# Configura la variable de entorno para enlazar el entorno de ejecución con los ajustes (settings) de Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'EstacionMeteorologica.settings')

# Levanta y arranca el entorno de Django para poder usar sus modelos fuera del servidor web
django.setup()

# Se importa el modelo de la Base de Datos una vez que Django ha sido correctamente inicializado
from clima.models import LecturaSensor 

# ─── Inicializar Firebase ─────────────────────────────────────────────────────

# Carga el archivo de credenciales de seguridad de Firebase
cred = credentials.Certificate(CREDENCIALES_FIREBASE)

# Inicializa la aplicación de Firebase conectándola a la URL de Realtime Database especificada
firebase_admin.initialize_app(cred, {'databaseURL': FIREBASE_URL})

# Crea un puntero de referencia directa hacia el nodo raíz llamado 'estacion' en la base de datos de Firebase
firebase_ref = db.reference('estacion')


# ─── Parsear líneas del serial ────────────────────────────────────────────────

def parsear_datos(lineas):
    """Procesa e interpreta las cadenas de texto crudas recibidas desde el Arduino 
    y las estructura dentro de un diccionario de Python.
    """
    datos = {}
    for linea in lineas:
        linea = linea.strip() # Limpia espacios en blanco y saltos de línea (\n \r)
        
        # Extracción de datos del Sensor de Temperatura y Humedad DHT11
        if linea.startswith('DHT11:'):
            partes = linea[6:].split(',') # Remueve 'DHT11:' y corta los valores separados por comas
            if len(partes) == 2:
                datos['temperatura'] = float(partes[0])
                datos['humedad'] = float(partes[1])

        # Extracción de datos del Sensor Barométrico BMP180
        elif linea.startswith('BMP180:'):
            partes = linea[7:].split(',') # Remueve 'BMP180:' y separa presión local, altitud y presión sobre el nivel del mar
            if len(partes) == 3:
                datos['presion_local'] = float(partes[0])
                datos['altitud'] = float(partes[1])
                datos['presion_nivel_mar'] = float(partes[2])

        # Extracción del estado del Sensor de Gotas de Lluvia
        elif linea.startswith('LLUVIA:'):
            datos['estado_lluvia'] = linea[7:].strip()

        # Extracción de datos de Luminosidad (Fotorresistencia LDR)
        elif linea.startswith('LUZ:'):
            datos['luminosidad'] = float(linea[4:])

    return datos # Retorna el diccionario estructurado listo para enviarse a las bases de datos


def guardar_sqlite(datos):
    """Inserta el diccionario de lecturas en la base de datos relacional SQLite local usando el ORM de Django."""
    lectura = LecturaSensor(**datos) # Desempaqueta el diccionario directamente en las columnas del modelo
    lectura.save() # Guarda físicamente el registro en el archivo db.sqlite3
    print(f"   SQLite: guardado con ID {lectura.id}")
    return lectura # Retorna el objeto guardado (útil para extraer el ID autogenerado)


def guardar_firebase(datos, lectura_id):
    """Envía los datos recolectados a Firebase para la visualización en tiempo real e histórico remoto."""
    # Estructura el paquete de datos clonando las lecturas, inyectando el ID de SQLite y la estampa de tiempo actual en formato ISO
    payload = {**datos, 'id': lectura_id, 'timestamp': datetime.now().isoformat()}
    
    # .set() sobrescribe el nodo 'ultima_lectura' para mostrar siempre el estado actual de la estación instantáneamente
    firebase_ref.child('ultima_lectura').set(payload)
    
    # .push() crea un ID único consecutivo e inserta los datos dentro del nodo 'historial' para guardar registros históricos
    firebase_ref.child('historial').push(payload)
    print(f"   Firebase: datos enviados")


# ─── Loop principal ───────────────────────────────────────────────────────────

def main():
    # Intenta detectar en qué puerto COM o tty está conectado el microcontrolador
    puerto = detectar_puerto()
    if not puerto:
        print(" No se pudo determinar el puerto. Conecta el Arduino e intenta de nuevo.")
        sys.exit(1) # Finaliza la ejecución del programa si no hay un puerto válido

    print(f"\nConectando al puerto {puerto}...")
    try:
        # Inicializa la conexión por el puerto de comunicación serial
        ser = serial.Serial(puerto, BAUDRATE, timeout=10)
        time.sleep(2) # Pausa obligatoria de 2 segundos para permitir que el Arduino se reinicie tras abrir el puerto
        print(" Conectado al Arduino\n")
    except serial.SerialException as e:
        print(f" Error al abrir el puerto serial: {e}")
        print("Verifica que el Serial Monitor del IDE de Arduino esté cerrado.")
        sys.exit(1)

    buffer = [] # Lista temporal para acumular las strings individuales impresas por el Arduino

    # Ciclo infinito de escucha del puerto serial
    while True:
        try:
            # Verifica si existen datos pendientes por leer en la cola del puerto serial
            if ser.in_waiting:
                # Lee una línea binaria completa, la decodifica a caracteres de texto UTF-8 ignorando errores de ruido eléctrico, y quita los saltos de línea
                linea = ser.readline().decode('utf-8', errors='ignore').strip()

                if linea:
                    print(f"   {linea}") # Muestra en la consola de la computadora lo que el Arduino va enviando en vivo
                    buffer.append(linea) # Acumula la línea dentro del búfer temporal

                # Cuando el búfer junta 5 líneas (que equivalen al reporte de los 5 sensores emparejados en el Arduino)
                if len(buffer) >= 5:
                    datos = parsear_datos(buffer) # Transforma las líneas de texto crudo en un diccionario estructurado
                    buffer = [] # Vacía el búfer para dejar espacio al siguiente reporte de lecturas

                    if datos:
                        print(f"\n Procesando lectura...")
                        try:
                            # Orquestación de guardado dual: Primero en la base de datos local y luego en la nube
                            lectura = guardar_sqlite(datos)
                            guardar_firebase(datos, lectura.id)
                        except Exception as e:
                            print(f"   Error al guardar: {e}")
                        print()

        except KeyboardInterrupt:
            # Captura cuando el usuario presiona las teclas Ctrl + C en la terminal
            print("\n Detenido por el usuario")
            ser.close() # Cierra de manera limpia y segura el puerto serial de la máquina para evitar dejarlo bloqueado
            break
        except Exception as e:
            # Maneja imprevistos globales como caídas de tensión o cables desconectados temporalmente
            print(f" Error inesperado: {e}")
            time.sleep(1) # Espera 1 segundo antes de volver a intentar el bucle y prevenir bucles infinitos de alta velocidad de error


if __name__ == '__main__':
    main() # Punto de entrada inicial que ejecuta la función principal del programa