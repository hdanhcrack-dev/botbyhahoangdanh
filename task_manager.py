import threading
from datetime import datetime


class TaskManager:
    def __init__(self):
        self.tasks = {}
        self.lock = threading.Lock()
        self.counter = 0

    def add_task(self, bot, thread_id, info):
        with self.lock:
            self.counter += 1
            tid = self.counter
            self.tasks[tid] = {
                "id": tid, "bot": bot, "thread_id": thread_id,
                "info": info,
                "started": datetime.now().strftime("%H:%M:%S"),
                "status": "running",
            }
            return tid

    def list_tasks(self):
        with self.lock:
            return [
                {"id": t["id"], "info": t["info"],
                 "started": t["started"], "status": t["status"]}
                for t in self.tasks.values()
            ]

    def stop_task(self, task_id):
        with self.lock:
            if task_id in self.tasks:
                try:
                    self.tasks[task_id]["bot"].running_flag.clear()
                except Exception:
                    pass
                info = self.tasks[task_id]["info"]
                del self.tasks[task_id]
                return info
            return None

    def stop_all(self):
        with self.lock:
            for tid in list(self.tasks.keys()):
                try:
                    self.tasks[tid]["bot"].running_flag.clear()
                except Exception:
                    pass
            self.tasks.clear()


TASK_MANAGER = TaskManager()