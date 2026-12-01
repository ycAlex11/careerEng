"""Runtime-host transport errors without workflow or site policy."""

from __future__ import annotations


class RuntimeHostError(RuntimeError):
    error_code = "runtime_host_error"


class RuntimeHostUnavailableError(RuntimeHostError):
    error_code = "runtime_host_unavailable"


class RuntimeHostRequestError(RuntimeHostError):
    error_code = "runtime_host_request_failed"

    def __init__(self, response: dict):
        self.response = dict(response)
        super().__init__(str(response.get("error") or "runtime host request failed"))


class RuntimeHostAccessDeniedError(RuntimeHostError):
    """The caller cannot inspect an otherwise unknown local host socket."""

    error_code = "runtime_host_access_denied"


class RuntimeHostProtocolMismatchError(RuntimeHostError):
    error_code = "runtime_host_protocol_mismatch"
