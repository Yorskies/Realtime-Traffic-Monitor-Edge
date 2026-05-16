import threading
from typing import Dict, Any
from time import time


class CameraStateStore:
    def __init__(self):
        self._lock = threading.Lock()
        self._data: Dict[str, Dict[str, Any]] = {}

    def update(self, camera_id: str, payload: Dict[str, Any]) -> None:
        with self._lock:
            self._data[camera_id] = {
                **payload,
                "timestamp": time(),
            }

    def get_all(self) -> Dict[str, Dict[str, Any]]:
        with self._lock:
            return dict(self._data)

    def get(self, camera_id: str) -> Dict[str, Any] | None:
        with self._lock:
            return self._data.get(camera_id)


STATE = CameraStateStore()
