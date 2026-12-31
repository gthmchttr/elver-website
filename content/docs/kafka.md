title: Kafka
description: Read topics of Apache Kafka into tables, and write tables into topics, with Elver: offsets, JSON, Avro, changes, transactions and every setting.
kind: docs
lead: Reads topics of Apache Kafka into tables, and writes tables into topics.
about: also Apache Kafka, Redpanda, streaming, topics, events, schema registry, Avro, compaction
---
> **Consumers need `isolation.level=read_committed`.** This goes for everyone who reads topics that Elver writes. Kafka's own default is `read_uncommitted`. Such a consumer also gets rows of loads that failed, and gets them again when the load is repeated. The writer cannot prevent that.

## Settings at a glance

Each name leads to what it does, what it accepts and an example.

@glance kafka

## What it can do

@support kafka

Kafka 3.9 and newer. Tested with Apache Kafka 3.9 and 4.4, and Redpanda by hand. A run reads what is in the topics when it begins, and ends. Run it as often as you need new rows, or [keep it running](follow.html).

## From a topic to a table

```yaml title="orders.yaml"
from:
  kafka:
    brokers: kafka1:9092,kafka2:9092
    user: elver
    password: ${KAFKA_PASSWORD}
    value: json
to: { postgres: { url: "${PG_URL}" } }
streams:
  - orders: { read: resume, write: append }
```

Each topic is a stream. `read: full` loads all messages that the topic has. `read: resume` loads those that came since the last run.

## From a table to a topic

```yaml title="orders.yaml"
from: { postgres: { url: "${PG_URL}" } }
to: { kafka: { brokers: "kafka1:9092", partitions: 6, replication: 3 } }
streams:
  - public.orders: { as: orders, key: id, read: full, write: append }
```

Each row is a message with a JSON object as its value. Its key is a JSON object of the key columns, if the stream has a key.

## Read: full or resume

- **The position is the offsets.** The destination keeps them with the rows. Nothing is stored in Kafka, and no consumer group is used.
- **Each partition is read** up to the last offset that no open transaction holds back. Rows of transactions that were aborted are never read.
- **There is no cursor and no `where`.**
- **`resume` asks for a full load again** if rows expired that were never loaded, if the topic was deleted and made anew or belongs to another cluster, and, with `changes`, if partitions were added. Load more often than the topic forgets.

## What a value is

| `value` | The columns |
|---|---|
| `raw`, the default | `key`, `value`, `headers` (JSON), `partition`, `offset`, `timestamp`. `key` and `value` are binary, or `text` or `json` with `types` |
| `json` | One for each field of the object. Worked out from the first and last rows of each partition, or set in `types`. With `resume`, they stay, and only get wider types or new ones beside them. The key of the message is not loaded |
| `avro`, `json_schema` | From the newest schema of `<topic>-value` in the registry. Older schemas of it may have written values |
| `protobuf` | Refused. `raw` loads the bytes |

A message that does not fit is a [bad row](bad-rows.html), with its partition and offset. Schemas that refer to others are refused.

## Topics that are tables

With `changes: true`, the key of a message is the key of a row, its value is the row as it is now, and a message without a value deletes the row. This is what a compacted topic holds.

- **`read: resume` with `write: merge`** keeps the destination like the topic, deletions included.
- **`read: resume` with `write: append`** makes a row of every change, with `_elver_deleted` and `_elver_seq`.
- **`read: full`** gives the rows as they are now. It reads the topic twice, and needs memory for the keys.
- **The columns of the key** come from the key if it is an object. A single value needs a name in `key`.
- **A key must always be in the same partition,** which is so with every usual client.

## How rows are written

- **`append`** adds messages.
- **`merge`** needs a topic with `cleanup.policy=compact`, and writes the last row of each key in the load. A deleted row is a message without a value. A merge replaces whole rows, so it is refused if the topic has columns that are not loaded any more.
- **`replace`** is refused. A topic is a log: it cannot be emptied and filled in one step. So name `write` in each pipeline into Kafka.
- **A topic that does not exist is created,** compacted if you merge. One that exists is left as it is.
- **Avro is not written.**

## What is guaranteed

Each commit is one transaction, together with its receipt in the topic `_elver_<topic>`. So for a consumer with `read_committed`, no row is there twice and none is missing. Elver creates that topic. Do not write to it, and do not delete it.

- **One run at a time.** A second run of the same pipeline shuts out the first, which then fails.
- **A run that is killed** leaves its transaction open. Until the next run of the pipeline, or until `transaction_timeout` is over, consumers with `read_committed` wait at that place, also for the rows of others.
- **A commit must fit into `transaction_timeout`.**
- **Streams are committed one by one,** so `together: true` is refused.

## Rights

The user needs the rights to read, write, describe and create the topics and those named `_elver_…`, to describe the configuration of the topics, and to write and describe the transactional ids that begin with `elver.`.

## Speed

@speed kafka

[kcat](https://github.com/edenhill/kcat) writes faster than Elver. Elver writes in transactions, with a receipt, so that a repeated load adds no row twice. [How it was measured](speed.html).

## Settings for both sides

They go under `from: { kafka: … }` or `to: { kafka: … }`.

@settings kafka both

## Settings of the source

@settings kafka read

## Settings of the destination

@settings kafka write

## With other connectors

{{routes}}
