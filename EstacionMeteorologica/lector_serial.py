"""
lector_serial.py
================
Lee los datos del Arduino por puerto serial,
los guarda en SQLite (Django ORM) y en Firebase Realtime Database.

Detecta automáticamente el puerto en Windows (COM) y Linux/Mac (ttyUSB/ttyACM).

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

from dotenv import load_dotenv
load_dotenv()

BAUDRATE = 9600
FIREBASE_URL = os.environ.get('FIREBASE_URL')
CREDENCIALES_FIREBASE = os.path.join(
    os.path.dirname(__file__),
    os.environ.get('FIREBASE_CREDENTIALS', 'credenciales.json')
)

# ─── Detección automática del puerto ─────────────────────────────────────────

def detectar_puerto():
    """Detecta automáticamente el puerto del Arduino en Windows, Linux y Mac."""
    puertos = list_ports.comports()
    posibles = []

    print("🔎 Buscando Arduino...\n")
    for i, puerto in enumerate(puertos):
        print(f"  {i+1}) {puerto.device} - {puerto.description}")
        if any(x in puerto.description for x in ["Arduino", "CH340", "USB Serial", "CP210", "UART"]) \
           or any(x in puerto.device for x in ["ttyACM", "ttyUSB"]):
            posibles.append(puerto.device)

    if len(posibles) == 1:
        print(f"\n✅ Arduino detectado automáticamente en {posibles[0]}")
        return posibles[0]
    elif len(posibles) > 1:
        print("\n⚠️ Se detectaron varios dispositivos posibles:")
        for i, dev in enumerate(posibles):
            print(f"  {i+1}) {dev}")
        eleccion = input("Selecciona el número del puerto: ")
        try:
            return posibles[int(eleccion) - 1]
        except (ValueError, IndexError):
            print("❌ Selección inválida.")
            return None
    else:
        print("\n❌ No se detectó ningún Arduino automáticamente.")
        eleccion = input("Ingresa el puerto manualmente (ej: COM5 o /dev/ttyACM0): ").strip()
        return eleccion if eleccion else None

# ─── Inicializar Django ───────────────────────────────────────────────────────

sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'EstacionMeteorologica.settings')
django.setup()

from clima.models import LecturaSensor  # noqa: E402

# ─── Inicializar Firebase ─────────────────────────────────────────────────────

cred = credentials.Certificate(CREDENCIALES_FIREBASE)
firebase_admin.initialize_app(cred, {'databaseURL': FIREBASE_URL})
firebase_ref = db.reference('estacion')


# ─── Parsear líneas del serial ────────────────────────────────────────────────

def parsear_datos(lineas):
    datos = {}
    for linea in lineas:
        linea = linea.strip()
        if linea.startswith('DHT11:'):
            partes = linea[6:].split(',')
            if len(partes) == 2:
                datos['temperatura'] = float(partes[0])
                datos['humedad'] = float(partes[1])

        elif linea.startswith('BMP180:'):
            partes = linea[7:].split(',')
            if len(partes) == 3:
                datos['presion_local'] = float(partes[0])
                datos['altitud'] = float(partes[1])
                datos['presion_nivel_mar'] = float(partes[2])

        elif linea.startswith('LLUVIA:'):
            datos['estado_lluvia'] = linea[7:].strip()

        elif linea.startswith('MQ2:'):
            partes = linea[4:].split(',')
            if len(partes) == 2:
                datos['porcentaje_gas'] = int(partes[0])
                datos['estado_aire'] = partes[1].strip()

        elif linea.startswith('LUZ:'):
            datos['luminosidad'] = float(linea[4:])

    return datos


def guardar_sqlite(datos):
    lectura = LecturaSensor(**datos)
    lectura.save()
    print(f"  ✅ SQLite: guardado con ID {lectura.id}")
    return lectura


def guardar_firebase(datos, lectura_id):
    payload = {**datos, 'id': lectura_id, 'timestamp': datetime.now().isoformat()}
    firebase_ref.child('ultima_lectura').set(payload)
    firebase_ref.child('historial').push(payload)
    print(f"  ✅ Firebase: datos enviados")


# ─── Loop principal ───────────────────────────────────────────────────────────

def main():
    puerto = detectar_puerto()
    if not puerto:
        print("❌ No se pudo determinar el puerto. Conecta el Arduino e intenta de nuevo.")
        sys.exit(1)

    print(f"\nConectando al puerto {puerto}...")
    try:
        ser = serial.Serial(puerto, BAUDRATE, timeout=10)
        time.sleep(2)
        print("✅ Conectado al Arduino\n")
    except serial.SerialException as e:
        print(f"❌ Error al abrir el puerto serial: {e}")
        print("Verifica que el Serial Monitor del IDE de Arduino esté cerrado.")
        sys.exit(1)

    buffer = []

    while True:
        try:
            if ser.in_waiting:
                linea = ser.readline().decode('utf-8', errors='ignore').strip()

                if linea:
                    print(f"  📡 {linea}")
                    buffer.append(linea)

                if len(buffer) >= 5:
                    datos = parsear_datos(buffer)
                    buffer = []

                    if datos:
                        print(f"\n🔄 Procesando lectura...")
                        try:
                            lectura = guardar_sqlite(datos)
                            guardar_firebase(datos, lectura.id)
                        except Exception as e:
                            print(f"  ❌ Error al guardar: {e}")
                        print()

        except KeyboardInterrupt:
            print("\n🛑 Detenido por el usuario")
            ser.close()
            break
        except Exception as e:
            print(f"❌ Error inesperado: {e}")
            time.sleep(1)


if __name__ == '__main__':
    main()