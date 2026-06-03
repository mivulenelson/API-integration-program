import asyncio
import httpx
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.live import Live
from rich.panel import Panel
from rich.layout import Layout
from rich.text import Text
from rich.align import Align

# --- CONFIGURATION ---
COINS = ["bitcoin", "ethereum", "solana", "cardano", "polkadot", "dogecoin", "chainlink"]
REFRESH_INTERVAL = 15  # Seconds

class MarketManager:
    """Handles data state and business logic for the dashboard."""
    def __init__(self, coin_ids):
        self.coin_ids = coin_ids
        self.data_cache = {}
        self.last_update = "Never"
        self.client = httpx.AsyncClient()

    async def update_data(self):
        """Asynchronous API fetch with graceful failure."""
        url = "https://api.coingecko.com/api/v3/simple/price"
        params = {
            "ids": ",".join(self.coin_ids),
            "vs_currencies": "usd",
            "include_24hr_change": "true",
            "include_24hr_vol": "true"
        }
        try:
            response = await self.client.get(url, params=params, timeout=10)
            if response.status_code == 200:
                self.data_cache = response.json()
                self.last_update = datetime.now().strftime("%H:%M:%S")
                return True
        except Exception:
            return False
        return False

def make_layout() -> Layout:
    """Defines the TUI (Terminal User Interface) structure."""
    layout = Layout()
    layout.split_column(
        Layout(name="header", size=3),
        Layout(name="body", ratio=1),
        Layout(name="footer", size=3)
    )
    return layout

def generate_header() -> Panel:
    """Generates the top bar with a dynamic clock."""
    grid = Table.grid(expand=True)
    grid.add_column(justify="left", ratio=1)
    grid.add_column(justify="right", ratio=1)
    grid.add_row(
        "[bold magenta]⚡ QUANTUM CRYPTO TERMINAL[/]",
        f"[bold white]{datetime.now().strftime('%b %d, %Y | %H:%M:%S')}[/]"
    )
    return Panel(grid, style="cyan")

def generate_table(manager: MarketManager) -> Table:
    """Creates the data visualization table."""
    table = Table(expand=True, border_style="bright_black", header_style="bold underline magenta")
    table.add_column("Asset", style="bold white")
    table.add_column("Price (USD)", justify="right", style="green")
    table.add_column("24h Change", justify="right")
    table.add_column("24h Volume", justify="right", style="dim")
    table.add_column("Market Sentiment", justify="center")

    for coin in manager.coin_ids:
        info = manager.data_cache.get(coin, {})
        price = info.get("usd", 0)
        change = info.get("usd_24h_change", 0)
        vol = info.get("usd_24h_vol", 0)

        color = "green" if change >= 0 else "red"
        symbol = "▲" if change >= 0 else "▼"
        sentiment = "[bold green]BULLISH[/]" if change > 0 else "[bold red]BEARISH[/]"
        if change == 0: sentiment = "[yellow]NEUTRAL[/]"

        table.add_row(
            coin.upper(),
            f"${price:,.2f}",
            f"[{color}]{symbol} {abs(change):.2f}%[/]",
            f"${vol:,.0f}",
            sentiment
        )
    return table

async def main():
    manager = MarketManager(COINS)
    layout = make_layout()
    console = Console()

    # Initial Fetch
    await manager.update_data()

    with Live(layout, refresh_per_second=4, screen=True) as live:
        counter = 0
        try:
            while True:
                # Update header every tick (for the clock)
                layout["header"].update(generate_header())
                
                # Update data only every REFRESH_INTERVAL
                if counter % (REFRESH_INTERVAL * 4) == 0:
                    await manager.update_data()
                    layout["body"].update(
                        Panel(generate_table(manager), border_style="blue", title="Live Feeds")
                    )
                
                layout["footer"].update(
                    Panel(
                        Align.center(f"[dim]API Status: [green]Active[/][dim] | Last Update: {manager.last_update} | Refreshes every {REFRESH_INTERVAL}s[/]"),
                        style="white"
                    )
                )
                
                await asyncio.sleep(0.25)
                counter += 1
        except KeyboardInterrupt:
            pass

if __name__ == "__main__":
    asyncio.run(main())