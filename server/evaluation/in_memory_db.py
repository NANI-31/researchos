from copy import deepcopy


class InMemoryCursor:
    """Async cursor mock supporting sort and to_list for evaluation runs."""

    def __init__(self, docs: list[dict]):
        self.docs = list(docs)

    def sort(self, key: str, direction: int):
        """Sort matching documents by field name and direction."""
        self.docs.sort(key=lambda d: d.get(key) or "", reverse=(direction == -1))
        return self

    async def to_list(self, length: int = 100) -> list[dict]:
        """Return deep copies of up to length documents."""
        return [deepcopy(d) for d in self.docs[:length]]


class InMemoryCollection:
    """Async MongoDB collection mock for offline tests and evaluations."""

    def __init__(self):
        self.docs: list[dict] = []

    def _matches(self, doc: dict, query: dict) -> bool:
        for key, value in query.items():
            if doc.get(key) != value:
                return False
        return True

    async def find_one(self, query: dict) -> dict | None:
        """Return the first matching document or None."""
        for doc in self.docs:
            if self._matches(doc, query):
                return deepcopy(doc)
        return None

    async def insert_one(self, doc: dict):
        """Insert a single document into the collection."""
        self.docs.append(deepcopy(doc))

    async def insert_many(self, docs: list[dict]):
        """Insert multiple documents into the collection."""
        for doc in docs:
            self.docs.append(deepcopy(doc))

    async def update_one(self, query: dict, update: dict):
        """Apply $set updates to the first matching document."""
        for doc in self.docs:
            if self._matches(doc, query):
                if "$set" in update:
                    doc.update(deepcopy(update["$set"]))
                return

    async def delete_one(self, query: dict):
        """Delete the first matching document."""
        for idx, doc in enumerate(self.docs):
            if self._matches(doc, query):
                self.docs.pop(idx)
                return

    async def delete_many(self, query: dict):
        """Delete all matching documents."""
        self.docs = [d for d in self.docs if not self._matches(d, query)]

    async def count_documents(self, query: dict) -> int:
        """Count matching documents."""
        return sum(1 for d in self.docs if self._matches(d, query))

    def find(self, query: dict) -> InMemoryCursor:
        """Return an async cursor over matching documents."""
        return InMemoryCursor([d for d in self.docs if self._matches(d, query)])

    def aggregate(self, pipeline: list[dict]):
        """Trigger local cosine fallback in vector_store.py."""
        del pipeline
        raise NotImplementedError("Atlas $vectorSearch is unavailable in InMemoryDatabase.")


class InMemoryDatabase:
    """Container of named InMemoryCollection instances."""

    def __init__(self):
        self._collections: dict[str, InMemoryCollection] = {}

    def __getitem__(self, name: str) -> InMemoryCollection:
        return self._collections.setdefault(name, InMemoryCollection())
