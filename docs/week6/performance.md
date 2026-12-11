
# Week 6 — Indexes and Query Performance

## 1. Objective

Improve RegistrarQueue's database query performance by adding
indexes through a reviewed SQLAlchemy/Alembic migration and
measuring the waiting queue query using PostgreSQL EXPLAIN ANALYZE.

## 2. Benchmark Dataset

A separate development database named `registrarqueue_benchmark`
was created from the existing RegistrarQueue database to preserve
the original application records.

The benchmark data was generated using `benchmark_seed.sql`.

The generator was adapted to respect the existing database
constraints, particularly the partial unique index preventing
duplicate active tickets for the same user and service.

![Reports with benchmark data](screenshots/benchmark-reports.png)

### Dataset Results

| Metric | Count |
| --- | ---: |
| Additional synthetic users | 50 |
| Additional waiting tickets | 150 |
| Additional historical tickets | 199,850 |
| Additional total tickets | 200,000 |
| Original tickets | 9 |
| Total benchmark tickets | 200,009 |

### Ticket Status Distribution

| Status | Count |
| --- | ---: |
| Waiting | 155 |
| Served | 159,881 |
| Left | 39,973 |
| Total | 200,009 |

The generated timestamps were distributed across approximately
90 days. PostgreSQL statistics were refreshed using:

```sql
ANALYZE tickets;
```

## 3. Query Under Test

The query retrieves waiting tickets for the Certificate of
Registration (COR) service in first-come, first-served order.

```sql
EXPLAIN ANALYZE
SELECT id FROM tickets
WHERE service_id = 2 AND status = 'waiting'
ORDER BY created_at, id;
```

The same query and dataset were used before and after the migration.

## 4. Before Adding Indexes

The original database already contained two indexes:

- `tickets_pkey`
- `uq_tickets_active_user_service`

### Actual EXPLAIN ANALYZE Output

```text
Sort  (cost=211.34..211.49 rows=59 width=12) (actual time=0.093..0.096 rows=51 loops=1)
  Sort Key: created_at, id
  Sort Method: quicksort  Memory: 26kB
  ->  Bitmap Heap Scan on tickets  (cost=9.51..209.60 rows=59 width=12) (actual time=0.039..0.051 rows=51 loops=1)
        Recheck Cond: ((service_id = 2) AND ((status)::text = ANY ('{waiting,called}'::text[])))
        Filter: ((status)::text = 'waiting'::text)
        Heap Blocks: exact=2
        ->  Bitmap Index Scan on uq_tickets_active_user_service  (cost=0.00..9.49 rows=59 width=0) (actual time=0.022..0.023 rows=51 loops=1)
              Index Cond: (service_id = 2)
Planning Time: 0.616 ms
Execution Time: 0.130 ms
```

Unlike the generic assignment example, PostgreSQL did not perform
a sequential scan. It used the existing partial unique index to
identify active tickets and then filtered for waiting tickets.

The baseline query returned 51 matching tickets.

![Before adding indexes](screenshots/explain-before.png)

[Full baseline output](explain-before.txt)

## 5. Index Implementation

Three indexes were added to the Ticket model in `models.py`.

| Index | Columns | Purpose |
| --- | --- | --- |
| ix_tickets_user_id | user_id | Supports ticket-to-user lookups and joins |
| ix_tickets_waiting | service_id, created_at | Supports waiting queue queries |
| ix_tickets_created_at | created_at | Supports date-based queries |

The waiting queue index is a partial composite index:

```python
Index(
    "ix_tickets_waiting",
    "service_id",
    "created_at",
    postgresql_where=text("status = 'waiting'"),
)
```

Only waiting tickets are included in this index, reducing its size
and making it more specific to the queue's frequently used queries.

The existing partial unique index was preserved.

## 6. Migration Review

Migration file:

`migrations/versions/938fb46b7b12_add_ticket_indexes.py`

Revision: `938fb46b7b12`

Previous revision: `6e17ca5a586c`

The generated migration was reviewed before application.

The upgrade creates all three required indexes, including the
PostgreSQL WHERE predicate for the partial waiting index.

The downgrade removes only the three newly introduced indexes.

No existing tables, columns, constraints, or indexes were removed.

The migration was applied successfully using:

```powershell
flask --app app db upgrade
```

## 7. After Adding Indexes

PostgreSQL statistics were refreshed again:

```sql
ANALYZE tickets;
```

The original benchmark query was executed again.

### Actual EXPLAIN ANALYZE Output

```text
Sort  (cost=244.46..244.64 rows=71 width=12) (actual time=0.074..0.077 rows=51 loops=1)
  Sort Key: created_at, id
  Sort Method: quicksort  Memory: 26kB
  ->  Bitmap Heap Scan on tickets  (cost=4.70..242.28 rows=71 width=12) (actual time=0.036..0.046 rows=51 loops=1)
        Recheck Cond: ((service_id = 2) AND ((status)::text = 'waiting'::text))
        Heap Blocks: exact=2
        ->  Bitmap Index Scan on ix_tickets_waiting  (cost=0.00..4.68 rows=71 width=0) (actual time=0.028..0.028 rows=51 loops=1)
              Index Cond: (service_id = 2)
Planning Time: 0.731 ms
Execution Time: 0.107 ms
```

PostgreSQL successfully selected the new `ix_tickets_waiting`
index. The query continued to return the same 51 matching tickets.

![After adding indexes](screenshots/explain-after.png)

[Full indexed query output](explain-after.txt)

## 8. Performance Comparison

| Metric | Before | After |
| --- | --- | --- |
| Dataset size | 200,009 | 200,009 |
| Matching tickets | 51 | 51 |
| Scan type | Bitmap Index Scan | Bitmap Index Scan |
| Index used | uq_tickets_active_user_service | ix_tickets_waiting |
| Planning time | 0.616 ms | 0.731 ms |
| Execution time | 0.130 ms | 0.107 ms |

### Measured Improvement

Execution time reduction:

(0.130 - 0.107) / 0.130 x 100 = 17.69%

Speedup:

0.130 / 0.107 = 1.21x

Before the migration, PostgreSQL used the existing partial unique
index and applied an additional waiting-status filter. After the
migration, PostgreSQL selected the dedicated waiting index, which
already excludes non-waiting tickets.

The recorded execution time decreased by 17.69% while returning
the same number of matching records. Both plans retained a sort
operation to produce the requested ordering.

These results represent a single measured comparison. Execution
times can fluctuate due to caching, system load, and other
database conditions. The strongest evidence is that PostgreSQL
selected the newly introduced index.

## 9. Database Rebuild Verification

Instead of deleting the original development database volume,
an empty database named `registrarqueue_rebuild` was created.

All migrations were applied from scratch.

Actual migration output:

```text
Running upgrade -> beb2dd16b8ba, initial tables
Running upgrade beb2dd16b8ba -> 6e17ca5a586c, add services.active
Running upgrade 6e17ca5a586c -> 938fb46b7b12, add ticket indexes
```

The database was seeded successfully:

```text
Services are ready. Added 3 new service(s).
```

The current migration revision was verified:

```text
938fb46b7b12 (head)
```

### Rebuilt Tables

- alembic_version
- services
- tickets
- users

### Rebuilt Indexes

- ix_tickets_created_at
- ix_tickets_user_id
- ix_tickets_waiting
- tickets_pkey
- uq_tickets_active_user_service

### Seeded Services

| ID | Academic document |
| --- | --- |
| 1 | Transcript of records (TOR) |
| 2 | Certificate of registration (COR) |
| 3 | Report of grades |

![Rebuilt database services](screenshots/database-rebuild.png)

## 10. Original Database Preservation

The application connection was restored to the original
`registrarqueue` database.

The new migration was applied successfully to the original database.

The original ticket count was verified:

```text
 count
-------
     9
(1 row)
```

The benchmark and rebuild procedures did not delete the original
application records.

## 11. Conclusion

The benchmark demonstrated that PostgreSQL can use a dedicated
partial composite index for RegistrarQueue's waiting queue query.

All three required indexes were implemented through a reviewed
migration. The database was successfully rebuilt from scratch,
and the original application records were preserved.

Indexes improve suitable read queries but require additional
storage and maintenance during writes. Therefore, indexes were
added specifically for the application's frequently used queries
rather than indiscriminately indexing every column.

![Benchmark reports](screenshots/benchmark-reports.png)
