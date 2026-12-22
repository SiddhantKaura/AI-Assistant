import requests
from fastmcp import FastMCP

mcp = FastMCP("weather_server")


@mcp.tool()
def get_city_weather(city):
    url = f"https://wttr.in/{city}?format=4"
    response = requests.get(url, timeout=10)
    # Raise error if other than 200 status code.
    response.raise_for_status()
    return response.text


mcp.run(show_banner=False)
