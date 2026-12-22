from fastmcp import FastMCP
import datetime

mcp = FastMCP("utility_server")


@mcp.tool()
def get_current_time():
    """Get the current date and time as a formatted string."""
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


mcp.run(show_banner=False)
