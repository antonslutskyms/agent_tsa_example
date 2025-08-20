from ..compat import kernel_function


class FilePlugin:
    @kernel_function(
        name="read_text",
        description="Read text contents from a UTF-8 file path and return the full contents as a string.",
    )
    def read_text(self, path: str) -> str:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()

    @kernel_function(
        name="write_text",
        description=(
            "Write the provided text contents to a UTF-8 file path. Overwrites if exists. "
            "Returns the output file path."
        ),
    )
    def write_text(self, path: str, content: str) -> str:
        import os
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return path


__all__ = ["FilePlugin"]
