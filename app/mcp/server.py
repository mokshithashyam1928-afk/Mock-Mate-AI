from __future__ import annotations

from app.services.session_service import SessionService


def run_code(code: str, language: str = "python") -> dict[str, str | int]:
    if language.lower() != "python":
        return {"stdout": "", "stderr": "Only Python is currently supported.", "exit_code": 1}
    result = SessionService.run_code(code)
    exit_line = result.splitlines()[0]
    exit_code = int(exit_line.split("=", 1)[1]) if "=" in exit_line else 1
    body = "\n".join(result.splitlines()[1:])
    return {"stdout": body, "stderr": "", "exit_code": exit_code}


def create_server():
    try:
        from fastmcp import FastMCP  # type: ignore
    except Exception:
        return None

    mcp = FastMCP("mock-interviewer")

    @mcp.tool()
    def execute_python(code: str, language: str = "python") -> dict[str, str | int]:
        """Execute candidate code for coding interview evaluation."""
        return run_code(code=code, language=language)

    return mcp


if __name__ == "__main__":
    server = create_server()
    if server is None:
        print("FastMCP is not installed. Install requirements.txt to run the MCP server.")
    else:
        server.run()
