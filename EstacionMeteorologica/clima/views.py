from django.shortcuts import render
from django.http import JsonResponse
from django.core.serializers.json import DjangoJSONEncoder
from .models import LecturaSensor
import json


def dashboard(request):
    """Vista principal del dashboard"""
    ultima = LecturaSensor.objects.first()
    lecturas = LecturaSensor.objects.all()[:50]

    # Datos para gráficas (últimas 20 lecturas, orden cronológico)
    historico = list(
        LecturaSensor.objects.all()[:20].values(
            'timestamp', 'temperatura', 'humedad',
            'presion_local', 'luminosidad', 'porcentaje_gas'
        )
    )
    historico.reverse()

    context = {
        'ultima': ultima,
        'lecturas': lecturas,
        'historico_json': json.dumps(historico, cls=DjangoJSONEncoder),
    }
    return render(request, 'clima/dashboard.html', context)


def api_ultima_lectura(request):
    """API para obtener la última lectura en JSON"""
    ultima = LecturaSensor.objects.first()
    if not ultima:
        return JsonResponse({'error': 'Sin datos'}, status=404)

    data = {
        'timestamp': ultima.timestamp.isoformat(),
        'temperatura': ultima.temperatura,
        'humedad': ultima.humedad,
        'presion_local': ultima.presion_local,
        'altitud': ultima.altitud,
        'presion_nivel_mar': ultima.presion_nivel_mar,
        'estado_lluvia': ultima.estado_lluvia,
        'porcentaje_gas': ultima.porcentaje_gas,
        'estado_aire': ultima.estado_aire,
        'luminosidad': ultima.luminosidad,
    }
    return JsonResponse(data)


def api_historico(request):
    """API para obtener historial en JSON"""
    limite = int(request.GET.get('limite', 50))
    lecturas = LecturaSensor.objects.all()[:limite].values(
        'timestamp', 'temperatura', 'humedad',
        'presion_local', 'luminosidad', 'porcentaje_gas',
        'estado_lluvia', 'estado_aire'
    )
    return JsonResponse(list(lecturas), safe=False, encoder=DjangoJSONEncoder)