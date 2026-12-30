"""Fills, changes and reads the topics of record.py with librdkafka's Python client, so that another
program than Elver writes what Elver reads, and reads what it writes. record.py runs it with the
Python of ELVER_RECORD_KAFKA_PYTHON, which needs the package confluent-kafka.

    record_kafka.py make|add|count|values|drop BROKERS PREFIX    with what to do as JSON on standard input

A message is a pair of key and value; a value of null deletes the key.
"""

import json
import sys
import uuid

from confluent_kafka import Consumer, Producer, TopicPartition
from confluent_kafka.admin import AdminClient, NewTopic


def produce(brokers, topics):
    producer = Producer({"bootstrap.servers": brokers, "partitioner": "murmur2_random"})
    for topic, messages in topics.items():
        for key, value in messages:
            producer.produce(topic, value=value, key=key)
            producer.poll(0)
    if producer.flush(30):
        raise RuntimeError("not all messages were written")


def read(brokers, topic):
    """Every committed message of a topic."""
    consumer = Consumer({"bootstrap.servers": brokers, "group.id": str(uuid.uuid4()), "enable.auto.commit": False,
                         "isolation.level": "read_committed", "enable.partition.eof": True})
    found = consumer.list_topics(topic, timeout=30).topics[topic].partitions
    consumer.assign([TopicPartition(topic, p, 0) for p in found])
    open_, out = set(found), []
    while open_:
        message = consumer.poll(30)
        if message is None:
            raise RuntimeError(f"no answer for {topic}")
        if message.error():
            if message.error().name() != "_PARTITION_EOF":
                raise RuntimeError(str(message.error()))
            open_.discard(message.partition())
        else:
            out.append(message)
    consumer.close()
    return out


def main(what, brokers, prefix):
    more = json.load(sys.stdin)
    admin = AdminClient({"bootstrap.servers": brokers})
    if what == "make":
        config = {"cleanup.policy": "compact"} if more["compacted"] else {}
        new = [NewTopic(prefix + name, 3, 1, config=config) for name in more["topics"]]
        for done in admin.create_topics(new).values():
            done.result()
    if what in ("make", "add"):
        produce(brokers, {prefix + name: messages for name, messages in more["topics"].items()})
    elif what == "count":
        messages = read(brokers, prefix + more["topic"])
        if more["keys"]:  # The table that a compacted topic holds.
            last = {m.key(): m.value() for m in messages}
            messages = [value for value in last.values() if value is not None]
        print(len(messages))
    elif what == "values":
        print(json.dumps([m.value().decode() for m in read(brokers, prefix + more["topic"])]))
    elif what == "drop":
        mine = [t for t in admin.list_topics(timeout=30).topics
                if t.removeprefix("_elver_").startswith(prefix)]
        for done in admin.delete_topics(mine).values() if mine else ():
            done.result()


if __name__ == "__main__":
    main(*sys.argv[1:])
