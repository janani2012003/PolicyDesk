# ADR 1: Modular monolith
Status: accepted

## Context
Four-person team, one product, about 2 requests per second at peak.

## Options
Modular monolith; microservices; serverless functions.

## Decision
One deployable app with clear modules and ports, plus a worker process.

## Consequences
Simple to test and deploy. One part failing can affect others. All parts scale together.

## Revisit when
Several teams block each other, or one part needs very different scaling.
