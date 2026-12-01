"""Worker observations of guidance delivered by Desktop."""

from pathlib import Path

from careereng.utils import now_iso, read_json, write_json
from .commands import WorkerCommandKind, WorkerCommandStatus
from .inbox import WorkerCommandInbox
from .registry import NativeWorkerRegistry
from .actions import WorkerActionStore


class WorkerCommandBoundary:
    def __init__(self, workspace: Path | str):
        self.registry = NativeWorkerRegistry(workspace)
        self.inbox = WorkerCommandInbox(workspace)
        self.actions = WorkerActionStore(workspace)
        self.path = Path(workspace) / "sessions" / "worker_commands" / "receipts.json"

    def receipt(self, command_id: str) -> dict:
        with self.inbox._lock:
            return (read_json(self.path) or {}).get(command_id, {})

    def _worker(self, work_item_id: str, control_epoch: int) -> dict:
        worker = self.registry.get(work_item_id=work_item_id)
        if not worker or int(worker.get("control_epoch") or 0) != control_epoch:
            raise ValueError("obsolete control epoch")
        if worker.get("desired_state") != "running" or worker.get("work_state") not in {"queued", "running"}:
            raise ValueError("worker is not executing")
        return worker

    def acknowledge(self, work_item_id: str, control_epoch: int, command_id: str,
                    status: str, summary: str) -> dict:
        if status not in {"received", "applied", "failed"} or not summary.strip():
            raise ValueError("a receipt status and non-empty summary are required")
        with self.registry._lock, self.inbox._lock:
            worker = self._worker(work_item_id, control_epoch)
            command = self.inbox.get(command_id)
            if (command.work_item_id != work_item_id or command.batch_id != worker["batch_id"]
                    or command.expected_control_epoch != control_epoch or command.kind != WorkerCommandKind.GUIDANCE):
                raise ValueError("guidance receipt scope mismatch")
            receipts = read_json(self.path) or {}
            previous = receipts.get(command_id, {})
            if command.status != WorkerCommandStatus.SUPERSEDED and previous and (
                previous.get("status") == status or status == "received"
            ):
                return previous
            if command.status == WorkerCommandStatus.SUPERSEDED:
                raise ValueError("guidance is obsolete")
            if previous.get("status") in {"applied", "failed"}:
                raise ValueError("guidance already has a terminal worker receipt")
            if status != "received" and previous.get("status") != "received":
                raise ValueError("acknowledge received before applying guidance")
            receipt = {"command_id": command_id, "work_item_id": work_item_id,
                       "control_epoch": control_epoch, "status": status, "summary": summary.strip(),
                       "received_at": previous.get("received_at") or now_iso(), "updated_at": now_iso()}
            receipts[command_id] = receipt
            write_json(self.path, receipts)
            return receipt
