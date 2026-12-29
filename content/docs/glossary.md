title: Glossary
description: The words Elver uses, in plain language.
kind: docs
lead: The words Elver uses, in plain language.
about: every term in one line
---
| Word | Meaning |
|---|---|
| Bad row | A row that cannot be loaded without changing it. It stops the load, or is left out or saved if you allow it. |
| CDC (change data capture) | Reading inserts, updates and deletes since the last run from what a database keeps of its changes, with `read: resume` |
| Commit | The one step that makes new data visible. It happens completely or not at all. |
| Connector | The program that knows how to read from and write to one system |
| Cursor | A column that grows as rows are added or changed. Elver uses it to find what is new. |
| Key | The column or columns that identify a row |
| Pipeline | One file that says what to load, from where, to where |
| Position | A bookmark in the source, such as a place in a change log. Elver saves it to continue later. |
| Lane | One of several paths on which rows move at the same time |
| Receipt | The record in the destination that a commit happened |
| Sink | The side that writes: the connector under `to` |
| Source | The side that reads: the connector under `from` |
| Staging | The place in the destination where rows wait, unseen, until the commit |
| Stream | One table, or one set of rows from files |
