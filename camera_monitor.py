#!/usr/bin/env python3
"""
Sistema de Monitoreo de Cámaras de Tráfico DGT
Descarga imágenes de cámaras de tráfico, detecta cambios y las guarda automáticamente.
"""

import os
import json
import time
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

import requests
from PIL import Image
import imagehash
from io import BytesIO


# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('camera_monitor.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class CameraMonitor:
    """Monitor para cámaras de tráfico DGT."""
    
    def __init__(self, config_file: str = 'config.json'):
        """
        Inicializar el monitor.
        
        Args:
            config_file: Ruta al archivo de configuración JSON
        """
        self.config = self._load_config(config_file)
        self.output_dir = Path(self.config['output_directory'])
        self.check_interval = self.config['check_interval_seconds']
        self.change_threshold = self.config['change_threshold']
        
        # Almacenar el último hash de cada cámara
        self.last_hashes: Dict[str, Optional[imagehash.ImageHash]] = {
            camera['id']: None for camera in self.config['cameras']
        }
        
        # Crear directorios de salida
        self._setup_directories()
        
        logger.info(f"Monitor inicializado con {len(self.config['cameras'])} cámaras")
        logger.info(f"Intervalo de chequeo: {self.check_interval} segundos")
        logger.info(f"Umbral de cambio: {self.change_threshold}")
    
    def _load_config(self, config_file: str) -> dict:
        """Cargar configuración desde archivo JSON."""
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.error(f"Archivo de configuración no encontrado: {config_file}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Error al parsear JSON: {e}")
            raise
    
    def _setup_directories(self):
        """Crear directorios para guardar imágenes."""
        self.output_dir.mkdir(exist_ok=True)
        
        for camera in self.config['cameras']:
            camera_dir = self.output_dir / f"camera_{camera['id']}"
            camera_dir.mkdir(exist_ok=True)
        
        logger.info(f"Directorios de salida creados en: {self.output_dir.absolute()}")
    
    def _download_image(self, url: str) -> Optional[Image.Image]:
        """
        Descargar imagen desde URL.
        
        Args:
            url: URL de la imagen
            
        Returns:
            Objeto PIL Image o None si falla
        """
        try:
            # Agregar timestamp a la URL para evitar caché
            timestamp = int(time.time() * 1000)
            url_with_timestamp = f"{url.split('?')[0]}?t={timestamp}"
            
            response = requests.get(url_with_timestamp, timeout=10)
            response.raise_for_status()
            
            image = Image.open(BytesIO(response.content))
            return image
            
        except requests.RequestException as e:
            logger.error(f"Error al descargar imagen de {url}: {e}")
            return None
        except Exception as e:
            logger.error(f"Error al procesar imagen: {e}")
            return None
    
    def _calculate_hash(self, image: Image.Image) -> imagehash.ImageHash:
        """
        Calcular hash perceptual de la imagen.
        
        Args:
            image: Imagen PIL
            
        Returns:
            Hash de la imagen
        """
        return imagehash.average_hash(image)
    
    def _has_changed(self, camera_id: str, current_hash: imagehash.ImageHash) -> bool:
        """
        Verificar si la imagen ha cambiado.
        
        Args:
            camera_id: ID de la cámara
            current_hash: Hash actual de la imagen
            
        Returns:
            True si ha cambiado significativamente
        """
        last_hash = self.last_hashes.get(camera_id)
        
        if last_hash is None:
            # Primera vez que vemos esta cámara
            return True
        
        # Calcular diferencia entre hashes
        difference = abs(current_hash - last_hash)
        
        return difference >= self.change_threshold
    
    def _save_image(self, image: Image.Image, camera_id: str, camera_name: str):
        """
        Guardar imagen con timestamp.
        
        Args:
            image: Imagen PIL a guardar
            camera_id: ID de la cámara
            camera_name: Nombre de la cámara
        """
        timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
        filename = f"{timestamp}.jpg"
        
        camera_dir = self.output_dir / f"camera_{camera_id}"
        filepath = camera_dir / filename
        
        try:
            image.save(filepath, 'JPEG', quality=95)
            logger.info(f"[OK] Imagen guardada: {camera_name} -> {filename}")
        except Exception as e:
            logger.error(f"Error al guardar imagen: {e}")
    
    def check_camera(self, camera: dict) -> bool:
        """
        Verificar una cámara específica.
        
        Args:
            camera: Diccionario con información de la cámara
            
        Returns:
            True si se guardó una imagen nueva
        """
        camera_id = camera['id']
        camera_name = camera['name']
        url = camera['url']
        
        logger.debug(f"Verificando {camera_name}...")
        
        # Descargar imagen
        image = self._download_image(url)
        if image is None:
            return False
        
        # Calcular hash
        current_hash = self._calculate_hash(image)
        
        # Verificar si ha cambiado
        if self._has_changed(camera_id, current_hash):
            logger.info(f"[OK] Cambio detectado en {camera_name}")
            self._save_image(image, camera_id, camera_name)
            self.last_hashes[camera_id] = current_hash
            return True
        else:
            logger.debug(f"  Sin cambios en {camera_name}")
            return False
    
    def run(self):
        """Ejecutar el monitor continuamente."""
        logger.info("=" * 60)
        logger.info("Monitor de Cámaras DGT iniciado")
        logger.info("Presiona Ctrl+C para detener")
        logger.info("=" * 60)
        
        try:
            iteration = 0
            while True:
                iteration += 1
                logger.info(f"\n--- Iteración #{iteration} - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---")
                
                saved_count = 0
                for camera in self.config['cameras']:
                    if self.check_camera(camera):
                        saved_count += 1
                
                if saved_count > 0:
                    logger.info(f"[OK] Imágenes guardadas en esta iteracion: {saved_count}")
                else:
                    logger.info("  No se detectaron cambios en ninguna cámara")
                
                # Esperar antes del próximo chequeo
                logger.info(f"Esperando {self.check_interval} segundos...")
                time.sleep(self.check_interval)
                
        except KeyboardInterrupt:
            logger.info("\n" + "=" * 60)
            logger.info("Monitor detenido por el usuario")
            logger.info("=" * 60)
        except Exception as e:
            logger.error(f"Error inesperado: {e}", exc_info=True)


def main():
    """Función principal."""
    monitor = CameraMonitor()
    monitor.run()


if __name__ == '__main__':
    main()
