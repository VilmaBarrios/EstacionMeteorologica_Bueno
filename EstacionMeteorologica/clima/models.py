from django.db import models


class LecturaSensor(models.Model):
    timestamp = models.DateTimeField(auto_now_add=True)

    # DHT11
    temperatura = models.FloatField(null=True, blank=True)
    humedad = models.FloatField(null=True, blank=True)

    # BMP180
    presion_local = models.FloatField(null=True, blank=True)
    altitud = models.FloatField(null=True, blank=True)
    presion_nivel_mar = models.FloatField(null=True, blank=True)

    # FC-37
    estado_lluvia = models.CharField(max_length=20, null=True, blank=True)

    # MQ-2
    porcentaje_gas = models.IntegerField(null=True, blank=True)
    estado_aire = models.CharField(max_length=20, null=True, blank=True)

    # BH1750
    luminosidad = models.FloatField(null=True, blank=True)

    class Meta:
        ordering = ['-timestamp']
        verbose_name = 'Lectura de Sensor'
        verbose_name_plural = 'Lecturas de Sensores'

    def __str__(self):
        return f"Lectura {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"