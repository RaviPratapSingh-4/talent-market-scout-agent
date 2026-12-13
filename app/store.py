from langgraph.store.memory import InMemoryStore

def get_store():
    return InMemoryStore()   # swapped for a persistent store in a later step