"""A small in-memory stand-in for the Supabase client, so tests need no network or database.

Rows live in plain lists per table. Queries support the filters the app uses most
(eq, neq, in_, is_, contains, order, limit, range, single); others are accepted and ignored.
"""
import copy
import uuid


class Result:
    def __init__(self, data, count=None):
        self.data = data
        self.count = count


class Query:
    def __init__(self, db, table):
        self.db, self.table, self.filters = db, table, []
        self.action, self.payload = "select", None
        self._single = self._order = self._limit = self._range = None

    # ---- building ---------------------------------------------------------
    def select(self, *args, **kwargs):
        return self

    def insert(self, payload, **kwargs):
        self.action, self.payload = "insert", payload
        return self

    def upsert(self, payload, on_conflict=None, **kwargs):
        self.action, self.payload = "upsert", payload
        self.on_conflict = [c.strip() for c in on_conflict.split(",")] if on_conflict else None
        return self

    def update(self, payload, **kwargs):
        self.action, self.payload = "update", payload
        return self

    def delete(self, **kwargs):
        self.action = "delete"
        return self

    def eq(self, col, val):
        self.filters.append(lambda r: str(r.get(col)) == str(val))
        return self

    def neq(self, col, val):
        self.filters.append(lambda r: str(r.get(col)) != str(val))
        return self

    def in_(self, col, vals):
        vals = {str(v) for v in vals}
        self.filters.append(lambda r: str(r.get(col)) in vals)
        return self

    def is_(self, col, val):
        want = None if val in (None, "null") else val
        self.filters.append(lambda r: r.get(col) is want if want is None else r.get(col) == want)
        return self

    def contains(self, col, vals):
        self.filters.append(lambda r: all(v in (r.get(col) or []) for v in vals))
        return self

    def order(self, col, desc=False, **kwargs):
        self._order = (col, desc)
        return self

    def limit(self, n, **kwargs):
        self._limit = n
        return self

    def range(self, start, end, **kwargs):
        self._range = (start, end)
        return self

    def single(self):
        self._single = True
        return self

    maybe_single = single

    def __getattr__(self, name):  # or_, gte, lte, ilike, not_ ... accepted, not applied
        return lambda *a, **k: self

    # ---- running ----------------------------------------------------------
    def _matches(self):
        return [r for r in self.db.rows(self.table) if all(f(r) for f in self.filters)]

    def execute(self):
        if self.action in ("insert", "upsert"):
            items = self.payload if isinstance(self.payload, list) else [self.payload]
            out = []
            keys = getattr(self, "on_conflict", None) if self.action == "upsert" else None
            for item in items:
                if keys:
                    same = [r for r in self.db.rows(self.table) if all(str(r.get(k)) == str(item.get(k)) for k in keys)]
                    if same:
                        same[0].update(copy.deepcopy(item))
                        out.append(same[0])
                        continue
                row = {"id": str(uuid.uuid4()), **copy.deepcopy(item)}
                self.db.rows(self.table).append(row)
                out.append(row)
            return Result(out)
        rows = self._matches()
        if self.action == "update":
            for r in rows:
                r.update(copy.deepcopy(self.payload))
            return Result(rows)
        if self.action == "delete":
            table = self.db.rows(self.table)
            table[:] = [r for r in table if r not in rows]
            return Result(rows)
        if self._order:
            col, desc = self._order
            rows = sorted(rows, key=lambda r: (r.get(col) is None, str(r.get(col))), reverse=desc)
        if self._range:
            rows = rows[self._range[0]:self._range[1] + 1]
        if self._limit is not None:
            rows = rows[:self._limit]
        rows = copy.deepcopy(rows)
        if self._single:
            return Result(rows[0] if rows else None)
        return Result(rows, count=len(rows))


class FakeSupabase:
    def __init__(self):
        self.tables = {}
        self.rpc_results = {}
        self.rpc_calls = []

    def rows(self, table):
        return self.tables.setdefault(table, [])

    def table(self, name):
        return Query(self, name)

    def rpc(self, name, params=None):
        self.rpc_calls.append((name, params))
        if isinstance(self.rpc_results.get(name), Exception):
            raise self.rpc_results[name]
        return _Run(Result(self.rpc_results.get(name, [])))

    def __getattr__(self, name):  # auth, storage: not used by the tested pages
        raise AttributeError(f"FakeSupabase has no {name}")


class _Run:
    def __init__(self, result):
        self.result = result

    def execute(self):
        return self.result
