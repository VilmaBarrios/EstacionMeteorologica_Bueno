from django.contrib import admin
from .models import LecturaSensor


@admin.register(LecturaSensor)
class LecturaSensorAdmin(admin.ModelAdmin):
    list_display = [
        'timestamp', 'temperatura', 'humedad',
        'presion_local', 'luminosidad',
        'estado_aire', 'estado_lluvia'
    ]
    list_filter = ['estado_aire', 'estado_lluvia']
    readonly_fields = ['timestamp']
    ordering = ['-timestamp']