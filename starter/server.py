"""
Trip Planner MCP server (STARTER SKELETON).

This is a working Streamable HTTP MCP server you can run and inspect right now.
Two tools and one resource are done as worked examples. The rest are marked
TODO: that is your assignment. Finish them so the server offers full CRUD.

Run it:
    pip install fastmcp
    python server.py            # serves http://127.0.0.1:8000/mcp

Then test it with the Inspector BEFORE writing the agent:
    npx @modelcontextprotocol/inspector
    # choose "Streamable HTTP", url = http://127.0.0.1:8000/mcp
"""

import sqlite3
from pathlib import Path

from fastmcp import Context, FastMCP

DB_PATH = Path(__file__).parent / "trips.sqlite"

mcp = FastMCP(
    name="Trip Planner",
    instructions=(
        "Stores trips, their destinations, and activities. "
        "Create a trip first, then add destinations to it, then add "
        "activities to a destination. Use list_destinations to see ids."
    ),
)


# --------------------------------------------------------------------------
# Tiny database helper. Seeds one sample trip on first run so you have data
# to look at in the Inspector immediately.
# --------------------------------------------------------------------------

def _db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _init_db() -> None:
    conn = _db()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS trips (
            id         INTEGER PRIMARY KEY,
            name       TEXT NOT NULL,
            home_city  TEXT NOT NULL,
            start_date TEXT,
            end_date   TEXT,
            notes      TEXT
        );
        CREATE TABLE IF NOT EXISTS destinations (
            id         INTEGER PRIMARY KEY,
            trip_id    INTEGER NOT NULL REFERENCES trips(id),
            city       TEXT NOT NULL,
            country    TEXT NOT NULL,
            arrival_dt TEXT,
            nights     INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS activities (
            id             INTEGER PRIMARY KEY,
            destination_id INTEGER NOT NULL REFERENCES destinations(id),
            title          TEXT NOT NULL,
            category       TEXT,
            opening_hours  TEXT,
            booked         INTEGER DEFAULT 0,
            cost           REAL DEFAULT 0
        );
        """
    )
    # Seed one sample trip the first time only.
    if conn.execute("SELECT COUNT(*) AS n FROM trips").fetchone()["n"] == 0:
        conn.execute(
            "INSERT INTO trips (name, home_city, start_date, end_date) "
            "VALUES ('Japan 2026', 'Mumbai', '2026-11-10', '2026-11-20')"
        )
    conn.commit()
    conn.close()


# --------------------------------------------------------------------------
# TOOLS. Two are done for you. Finish the rest (the TODOs).
# Remember: your function signature and docstring BECOME the tool's schema.
# --------------------------------------------------------------------------

@mcp.tool
def create_trip(
    name: str, home_city: str, start_date: str = "", end_date: str = ""
) -> dict:
    """Create a new trip. Returns the created trip including its new id.

    Args:
        name: A short name for the trip, e.g. 'Japan 2026'.
        home_city: The city you are travelling from.
        start_date: ISO date the trip starts, e.g. '2026-11-10'.
        end_date: ISO date the trip ends.
    """
    conn = _db()
    cur = conn.execute(
        "INSERT INTO trips (name, home_city, start_date, end_date) "
        "VALUES (?, ?, ?, ?)",
        (name, home_city, start_date, end_date),
    )
    conn.commit()
    row = conn.execute(
        "SELECT * FROM trips WHERE id = ?", (cur.lastrowid,)
    ).fetchone()
    conn.close()
    return dict(row)


@mcp.tool
async def add_destination(
    trip_id: int, city: str, country: str, arrival_dt: str = "", nights: int = 1,
    ctx: Context = None,
) -> dict:
    """Add a destination (a city stop) to an existing trip.

    Args:
        trip_id: The id of the trip to add this stop to.
        city: City name, e.g. 'Kyoto'.
        country: Country name, e.g. 'Japan'.
        arrival_dt: When you arrive, e.g. '2026-11-12 18:00'.
        nights: How many nights you stay.
    """
    conn = _db()
    trip = conn.execute("SELECT id FROM trips WHERE id = ?", (trip_id,)).fetchone()
    if trip is None:
        conn.close()
        raise ValueError(f"No trip with id {trip_id}. Create the trip first.")
    if ctx:
        await ctx.info(f"Adding {city}, {country} to trip {trip_id}")
    cur = conn.execute(
        "INSERT INTO destinations (trip_id, city, country, arrival_dt, nights) "
        "VALUES (?, ?, ?, ?, ?)",
        (trip_id, city, country, arrival_dt, nights),
    )
    conn.commit()
    row = conn.execute(
        "SELECT * FROM destinations WHERE id = ?", (cur.lastrowid,)
    ).fetchone()
    conn.close()
    return dict(row)


@mcp.tool
def list_destinations(trip_id: int) -> list[dict]:
    """List every destination on a trip, in arrival order."""
    conn = _db()
    rows = conn.execute(
        "SELECT * FROM destinations WHERE trip_id = ? ORDER BY arrival_dt",
        (trip_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# TODO 1: add_activity(destination_id, title, category, opening_hours="")
#   Insert a row into `activities` for the given destination. Validate that the
#   destination exists (like add_destination validates the trip). Return the new
#   activity row as a dict.

# TODO 2: toggle_activity_booked(activity_id)
#   Flip the `booked` flag (0 <-> 1) for one activity and return the updated row.

# TODO 3: delete_destination(destination_id)
#   Delete the destination AND its activities (delete the child rows first, or
#   you will hit a foreign-key error). Return how many rows you deleted.


# --------------------------------------------------------------------------
# RESOURCES. One is done. Add the second (the TODO).
# --------------------------------------------------------------------------

@mcp.resource("trips://all")
def all_trips() -> str:
    """A one-line summary of every trip."""
    conn = _db()
    rows = conn.execute("SELECT * FROM trips ORDER BY start_date").fetchall()
    conn.close()
    if not rows:
        return "No trips yet."
    return "\n".join(
        f"#{r['id']} {r['name']} (from {r['home_city']}, "
        f"{r['start_date']} to {r['end_date']})"
        for r in rows
    )


# TODO 4: a resource at "trip://{trip_id}/itinerary" that returns a formatted,
#   day-by-day itinerary: each destination with its activities underneath.
#   URI templates work exactly like the stats://{table}/summary example in the
#   workshop's analytics_server.py.


# --------------------------------------------------------------------------
# PROMPT. One is done for you.
# --------------------------------------------------------------------------

@mcp.prompt
def plan_day(destination_id: int) -> str:
    """Template: turn a destination's saved activities into an hour-by-hour plan."""
    return (
        f"Look at the activities saved for destination {destination_id} "
        "(use list_destinations and the itinerary resource to find them). "
        "Arrange them into a realistic hour-by-hour day plan, respecting each "
        "activity's opening hours, and flag anything not yet booked."
    )


if __name__ == "__main__":
    _init_db()
    # Streamable HTTP: your server is reachable at http://127.0.0.1:8000/mcp
    mcp.run(transport="http", host="127.0.0.1", port=8000)
