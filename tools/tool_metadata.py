from typing import Callable, Any

from dataclasses import dataclass

@dataclass(frozen=True)
class ToolMetadata():
    func : Callable[..., Any]
    idempotent: bool = False


    def __post_init__(self):
        if not callable(self.func):
            raise TypeError(f"Function passed is not Callable. Got {self.func}")

        if not isinstance(self.idempotent, bool):
            raise TypeError(f"Idempotent passed is not boolean. Got {self.idempotent}")


if __name__ == "__main__":
    def sample_tool():
        print("Sample tool execution..")

    tm = ToolMetadata(func = sample_tool, idempotent=True)

    print(tm.func())

    tm.idempotent=False