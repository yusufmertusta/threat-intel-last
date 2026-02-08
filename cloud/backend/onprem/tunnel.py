import logging
import threading
import time
from typing import Optional
from sqlmodel import Session, select
from backend.onprem.database import engine
from backend.shared.models import Settings

logger = logging.getLogger(__name__)

import paramiko
# Monkeypatch for sshtunnel compatibility with paramiko 3+
if not hasattr(paramiko, 'DSSKey'):
    class DSSKey:
        pass
    paramiko.DSSKey = DSSKey

try:
    from sshtunnel import SSHTunnelForwarder
except ImportError:
    logger.warning("sshtunnel module not found. SSH Tunneling will be disabled.")
    SSHTunnelForwarder = None

class SSHTunnelManager:
    _instance = None
    _tunnel: Optional['SSHTunnelForwarder'] = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(SSHTunnelManager, cls).__new__(cls)
        return cls._instance

    def start(self):
        if not SSHTunnelForwarder:
            logger.error("Cannot start SSH Tunnel: sshtunnel library is missing.")
            return

        with self._lock:
            if self._tunnel and self._tunnel.is_active:
                logger.info("SSH Tunnel is already active.")
                return

            self._connect()

    def _connect(self):
        with Session(engine) as session:
            settings = session.exec(select(Settings)).first()
            if not settings:
                logger.warning("No settings found. Cannot start SSH Tunnel.")
                return

            if not settings.ssh_host or not settings.ssh_username:
                logger.warning("SSH Host or Username not configured.")
                return

            try:
                logger.info(f"Starting SSH Tunnel to {settings.ssh_host}...")
                
                # Determine auth method
                ssh_pkey = settings.ssh_key_path if settings.ssh_key_path else None
                ssh_password = settings.ssh_password if not ssh_pkey else None

                # Quick fix for potential DB misconfiguration (9001 vs 9000)
                cloud_port = settings.cloud_api_port
                if cloud_port == 9001:
                    cloud_port = 9000

                self._tunnel = SSHTunnelForwarder(
                    (settings.ssh_host, settings.ssh_port),
                    ssh_username=settings.ssh_username,
                    ssh_password=ssh_password,
                    ssh_pkey=ssh_pkey,
                    remote_bind_address=('localhost', cloud_port),
                    local_bind_address=('127.0.0.1', 0), # Bind to 0 for random free port
                    set_keepalive=30.0
                )
                
                self._tunnel.start()
                logger.info(f"SSH Tunnel established! Local port {self._tunnel.local_bind_port} -> Remote {settings.cloud_api_port}")
                
            except Exception as e:
                logger.error(f"Failed to start SSH Tunnel: {e}")
                self._tunnel = None

    def stop(self):
        with self._lock:
            if self._tunnel:
                logger.info("Stopping SSH Tunnel...")
                try:
                    self._tunnel.stop()
                except Exception as e:
                    logger.error(f"Error stopping tunnel: {e}")
                self._tunnel = None
                logger.info("SSH Tunnel stopped.")

    def restart(self):
        logger.info("Restarting SSH Tunnel...")
        self.stop()
        time.sleep(1) # Give it a moment to release ports
        self.start()

    def get_local_bind_port(self):
        with self._lock:
            if self._tunnel and self._tunnel.is_active:
                return self._tunnel.local_bind_port
            return None

tunnel_manager = SSHTunnelManager()
