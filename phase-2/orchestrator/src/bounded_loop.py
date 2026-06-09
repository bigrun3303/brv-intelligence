from __future__ import annotations

MODE_BUDGETS = {
    "quick": {"maxRounds": 1, "maxToolRuns": 3, "maxRuntimeSeconds": 60},
    "standard": {"maxRounds": 3, "maxToolRuns": 8, "maxRuntimeSeconds": 180},
    "deep": {"maxRounds": 5, "maxToolRuns": 15, "maxRuntimeSeconds": 420},
}


class BoundedLoop:
    def __init__(self, mode: str = "standard"):
        if mode not in MODE_BUDGETS:
            raise ValueError(f"unknown mode: {mode}")
        self.mode = mode
        self.budget = dict(MODE_BUDGETS[mode])
        self.round = 0
        self.tool_runs = 0
        self.empty_rounds = 0
        self.stop_requested = False
        self.stop_reason = None

    def record_tool_run(self, count: int = 1) -> None:
        self.tool_runs += count
        self._refresh_stop_reason()

    def record_round_result(self, new_signal_count: int) -> None:
        self.round += 1
        if new_signal_count > 0:
            self.empty_rounds = 0
        else:
            self.empty_rounds += 1
        self._refresh_stop_reason()

    def request_stop(self) -> None:
        self.stop_requested = True
        self._refresh_stop_reason()

    def should_stop(self) -> bool:
        self._refresh_stop_reason()
        return self.stop_reason is not None

    def _refresh_stop_reason(self) -> None:
        if self.stop_requested:
            self.stop_reason = "user_stop"
        elif self.tool_runs >= self.budget["maxToolRuns"]:
            self.stop_reason = "max_tool_runs"
        elif self.round >= self.budget["maxRounds"]:
            self.stop_reason = "max_rounds"
        elif self.empty_rounds >= 2:
            self.stop_reason = "no_new_signals"
        else:
            self.stop_reason = None
