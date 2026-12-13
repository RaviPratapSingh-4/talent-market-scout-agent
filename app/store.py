"""Long-term memory (LangGraph Store): Postgres if DATABASE_URL is set, otherwise a local SQLite file.
MemorySaver (graph.py) is separate: it only keeps a paused run alive, the Store keeps preferences across runs."""
import atexit
import contextlib
import os

from dotenv import load_dotenv

load_dotenv()
BACKEND = "unset"            # "postgres" or "sqlite"; shown in logs and the README
_stack = contextlib.ExitStack()
atexit.register(_stack.close)

def _sqlite(stack):
    from langgraph.store.sqlite import SqliteStore
    path = os.getenv("PREFS_DB", ".data/prefs.sqlite")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    store = stack.enter_context(SqliteStore.from_conn_string(path))
    store.setup()
    return store

def _build(stack):
    global BACKEND
    url = os.getenv("DATABASE_URL")
    if url:
        try:
            from langgraph.store.postgres import PostgresStore
            store = stack.enter_context(PostgresStore.from_conn_string(url))
            store.setup()
            BACKEND = "postgres"
            return store
        except Exception as e:                       # bad URL, network, missing driver...
            print(f"[store] Postgres unavailable ({type(e).__name__}); using local SQLite instead")
    BACKEND = "sqlite"
    return _sqlite(stack)

def get_store():
    return _build(_stack)
