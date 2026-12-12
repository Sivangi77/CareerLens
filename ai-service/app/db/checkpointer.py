from typing import Any, Iterator, Optional, Sequence, Tuple
from bson import Binary
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import (
    BaseCheckpointSaver,
    ChannelVersions,
    Checkpoint,
    CheckpointMetadata,
    CheckpointTuple,
)
from app.db.mongo_tools import get_mongo_db


class MongoCheckpointer(BaseCheckpointSaver):
    """
    Persists LangGraph checkpoints and pending writes in MongoDB (`langgraph_checkpoints`).
    """

    def __init__(self) -> None:
        super().__init__()
        db = get_mongo_db()
        self.checkpoints = db["langgraph_checkpoints"]
        self.writes = db["langgraph_checkpoint_writes"]
        self.checkpoints.create_index([("thread_id", 1), ("checkpoint_ns", 1), ("checkpoint_id", -1)])

    def get_tuple(self, config: RunnableConfig) -> Optional[CheckpointTuple]:
        thread_id = config["configurable"]["thread_id"]
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "")
        checkpoint_id = config["configurable"].get("checkpoint_id")

        query: dict[str, Any] = {"thread_id": thread_id, "checkpoint_ns": checkpoint_ns}
        if checkpoint_id:
            query["checkpoint_id"] = checkpoint_id

        doc = self.checkpoints.find_one(query, sort=[("checkpoint_id", -1)])
        if not doc:
            return None

        cp: Checkpoint = self.serde.loads_typed((doc["type"], bytes(doc["checkpoint"])))
        meta: CheckpointMetadata = self.serde.loads_typed((doc["meta_type"], bytes(doc["metadata"])))

        parent_config = (
            {
                "configurable": {
                    "thread_id": thread_id,
                    "checkpoint_ns": checkpoint_ns,
                    "checkpoint_id": doc["parent_checkpoint_id"],
                }
            }
            if doc.get("parent_checkpoint_id")
            else None
        )

        write_docs = list(
            self.writes.find(
                {
                    "thread_id": thread_id,
                    "checkpoint_ns": checkpoint_ns,
                    "checkpoint_id": doc["checkpoint_id"],
                }
            )
        )
        pending_writes = [
            (
                w["task_id"],
                w["channel"],
                self.serde.loads_typed((w["type"], bytes(w["value"]))),
            )
            for w in write_docs
        ]

        return CheckpointTuple(
            config={
                "configurable": {
                    "thread_id": thread_id,
                    "checkpoint_ns": checkpoint_ns,
                    "checkpoint_id": doc["checkpoint_id"],
                }
            },
            checkpoint=cp,
            metadata=meta,
            parent_config=parent_config,
            pending_writes=pending_writes,
        )

    def list(
        self,
        config: Optional[RunnableConfig],
        *,
        filter: Optional[dict[str, Any]] = None,
        before: Optional[RunnableConfig] = None,
        limit: Optional[int] = None,
    ) -> Iterator[CheckpointTuple]:
        query: dict[str, Any] = {}
        if config:
            query["thread_id"] = config["configurable"]["thread_id"]
            query["checkpoint_ns"] = config["configurable"].get("checkpoint_ns", "")
        if before:
            query["checkpoint_id"] = {"$lt": before["configurable"]["checkpoint_id"]}

        cursor = self.checkpoints.find(query).sort("checkpoint_id", -1)
        if limit:
            cursor = cursor.limit(limit)

        for doc in cursor:
            yield CheckpointTuple(
                config={
                    "configurable": {
                        "thread_id": doc["thread_id"],
                        "checkpoint_ns": doc["checkpoint_ns"],
                        "checkpoint_id": doc["checkpoint_id"],
                    }
                },
                checkpoint=self.serde.loads_typed((doc["type"], bytes(doc["checkpoint"]))),
                metadata=self.serde.loads_typed((doc["meta_type"], bytes(doc["metadata"]))),
            )

    def put(
        self,
        config: RunnableConfig,
        checkpoint: Checkpoint,
        metadata: CheckpointMetadata,
        new_versions: ChannelVersions,
    ) -> RunnableConfig:
        thread_id = config["configurable"]["thread_id"]
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "")
        parent_id = config["configurable"].get("checkpoint_id")

        cp_type, cp_bytes = self.serde.dumps_typed(checkpoint)
        meta_type, meta_bytes = self.serde.dumps_typed(metadata)

        self.checkpoints.update_one(
            {
                "thread_id": thread_id,
                "checkpoint_ns": checkpoint_ns,
                "checkpoint_id": checkpoint["id"],
            },
            {
                "$set": {
                    "parent_checkpoint_id": parent_id,
                    "type": cp_type,
                    "checkpoint": Binary(cp_bytes),
                    "meta_type": meta_type,
                    "metadata": Binary(meta_bytes),
                }
            },
            upsert=True,
        )
        return {
            "configurable": {
                "thread_id": thread_id,
                "checkpoint_ns": checkpoint_ns,
                "checkpoint_id": checkpoint["id"],
            }
        }

    def put_writes(
        self,
        config: RunnableConfig,
        writes: Sequence[Tuple[str, Any]],
        task_id: str,
        task_path: str = "",
    ) -> None:
        thread_id = config["configurable"]["thread_id"]
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "")
        checkpoint_id = config["configurable"]["checkpoint_id"]

        for idx, (channel, value) in enumerate(writes):
            val_type, val_bytes = self.serde.dumps_typed(value)
            self.writes.update_one(
                {
                    "thread_id": thread_id,
                    "checkpoint_ns": checkpoint_ns,
                    "checkpoint_id": checkpoint_id,
                    "task_id": task_id,
                    "idx": idx,
                },
                {
                    "$set": {
                        "channel": channel,
                        "type": val_type,
                        "value": Binary(val_bytes),
                    }
                },
                upsert=True,
            )