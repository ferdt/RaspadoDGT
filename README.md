# Sistema de Monitoreo de Cámaras DGT

Monitor automático de cámaras de tráfico que detecta cambios y guarda imágenes.

## Uso Rápido

```powershell
# Instalar dependencias (solo la primera vez)
pip install -r requirements.txt

# Ejecutar el monitor
python camera_monitor.py

# Detener con Ctrl+C
```

## Configuración

Edita `config.json` para:
- Agregar/quitar cámaras
- Cambiar intervalo de chequeo (default: 30s)
- Ajustar sensibilidad de detección (default: 5.0)

## Estructura de Archivos

```
RaspadoDGT/
├── camera_monitor.py      # Script principal
├── config.json            # Configuración de cámaras
├── requirements.txt       # Dependencias Python
├── camera_monitor.log     # Registro de actividad
└── saved_images/          # Imágenes guardadas
    ├── camera_163996/
    └── camera_161042/
```

## Cómo Funciona

1. **Descarga** imágenes de las URLs configuradas cada X segundos
2. **Compara** con la imagen anterior usando hash perceptual
3. **Guarda** solo cuando detecta cambios significativos
4. **Organiza** por cámara con timestamps: `YYYY-MM-DD_HH-MM-SS.jpg`

## Características

- ✅ Detección inteligente de cambios (no guarda duplicados)
- ✅ Logging completo en archivo y consola
- ✅ Manejo robusto de errores de red
- ✅ Organización automática por cámara
- ✅ Configurable y extensible
