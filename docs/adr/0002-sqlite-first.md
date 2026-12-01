# ADR 2: SQLite now, PostgreSQL next
Status: accepted

## Context
One server, small data, zero budget, students must run it on a laptop.

## Options
SQLite; PostgreSQL with pgvector; a separate vector database.

## Decision
SQLite behind repository functions. A tested PostgreSQL Row Level Security script shows the next step.

## Consequences
No database server to run. One writer at a time, one machine, vector search by full scan. Free hosts with temporary disks lose the data on restart.

## Revisit when
A second app server is needed, data must survive on a free host, or search exceeds the target.
