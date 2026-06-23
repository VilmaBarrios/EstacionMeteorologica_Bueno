# 🌦️ VILDAY CLIMATE

## Descripción

**VILDAY CLIMATE** es una estación meteorológica desarrollada utilizando **Arduino** y **Raspberry Pi 5**.

El sistema recopila datos ambientales mediante diferentes sensores, procesa la información y la muestra en una aplicación web desarrollada con **Django**. Además, las lecturas se almacenan tanto de forma local como en la nube mediante **Firebase**.

### Funcionalidades

* Medición de temperatura ambiente.
* Medición de humedad relativa.
* Medición de presión atmosférica.
* Cálculo de presión corregida al nivel del mar.
* Medición de luminosidad ambiental.
* Detección de lluvia.
* Almacenamiento local de datos.
* Almacenamiento en Firebase.
* Visualización de datos en una página web desarrollada con Django.

---

# Requisitos

## Hardware

* Raspberry Pi 5
* Arduino
* Sensor DHT11
* Sensor BMP180
* Sensor BH1750
* Sensor de lluvia FC-37

## Software

* Python 3
* Django
* Firebase Admin SDK
* Arduino IDE

---

# Instalación del Proyecto

## 1. Clonar el repositorio

```bash
git clone <url-del-repositorio>
cd VILDAY-CLIMATE
```

## 2. Instalar dependencias de Python

```bash
pip install pyserial
python -m pip install django
python -m pip install firebase-admin
```

---

# Ejecución del Sistema

## Iniciar el lector serial

```bash
python lector_serial.py
```

## Ejecutar el servidor Django

```bash
python manage.py runserver
```

Luego abrir el navegador en:

```text
http://127.0.0.1:8000/
```

---

# Configuración de Arduino

## Librerías necesarias

Instalar las siguientes librerías desde el Administrador de Bibliotecas de Arduino IDE:

* SensorHub
* BH1750
* BMP180
* DHT Sensor Library (DHT.h)

---

# Sensores Utilizados

| Sensor | Función               |
| ------ | --------------------- |
| DHT11  | Temperatura y humedad |
| BMP180 | Presión atmosférica   |
| BH1750 | Intensidad luminosa   |
| FC-37  | Detección de lluvia   |

---

# Funcionamiento del Sistema

## Sensor DHT11

Obtiene:

* Temperatura ambiental (°C)
* Humedad relativa (%)

## Sensor BMP180

Obtiene:

* Presión atmosférica local (hPa)
* Presión corregida al nivel del mar

La presión al nivel del mar se calcula mediante la ecuación barométrica:

```cpp
P_nivel_mar = P_local / (1 - (altitud / 44330.0))^5.255
```

## Sensor FC-37

Clasificación de lluvia:

| Valor Analógico | Estado        |
| --------------- | ------------- |
| < 250           | Tormenta      |
| < 500           | Lluvia Fuerte |
| < 750           | Lluvia        |
| < 950           | Llovizna      |
| ≥ 950           | Seco          |

## Sensor BH1750

Obtiene la intensidad luminosa ambiental en:

```text
Lux (lx)
```

---

# Comunicación Serial

El Arduino envía los datos mediante puerto serial utilizando etiquetas específicas para facilitar su procesamiento desde Python.

### Ejemplo de salida

```text
DHT11:29.50,70.00
BMP180:1005.50,129.00,1020.20
LLUVIA:Llovizna
LUZ:350.25
```

---

# Flujo General del Proyecto

```text
Sensores
   │
   ▼
Arduino
   │
   ▼
Puerto Serial
   │
   ▼
Python (lector_serial.py)
   │
   ├──► Firebase
   │
   └──► Django
             │
             ▼
       Página Web
```

---

# Estructura General del Proyecto

```text
VILDAY-CLIMATE/
│
├── lector_serial.py
├── manage.py
├── db.sqlite3
│
├── app/
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   └── templates/
│
├── static/
│
├── firebase/
│   └── credenciales.json
│
└── README.md
```

---

# Tecnologías Utilizadas

* Arduino IDE
* Arduino Uno
* Raspberry Pi 5
* Python 3
* Django
* Firebase
* PySerial
* HTML
* CSS
* JavaScript

---

# Autores

Proyecto desarrollado como parte del sistema de monitoreo meteorológico **VILDAY CLIMATE**.
Vilma Barrios-BR21039
Dayna Moreno-MS21017
