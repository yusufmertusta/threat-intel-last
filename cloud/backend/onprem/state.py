from datetime import datetime
from typing import Dict
from backend.shared.utils import get_istanbul_time

class SystemStatus:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SystemStatus, cls).__new__(cls)
            cls._instance.last_log_time = get_istanbul_time()
            cls._instance.integration_status: Dict[str, datetime] = {} # IP -> Last Seen
            cls._instance.last_cloud_sync = None
            cls._instance.last_cloud_download = None
            cls._instance.trigger_download = False
            cls._instance.active_warnings = []
        return cls._instance

system_status = SystemStatus()
