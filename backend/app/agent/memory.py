"""Conversation memory management."""

from typing import List, Dict, Optional
from datetime import datetime
import uuid
import json
from pathlib import Path


class MemoryManager:
    """Manages conversation history and memory."""

    def __init__(self, storage_dir: str = "./conversations"):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self._conversations: Dict[str, Dict] = {}

    def create_conversation(self) -> str:
        """Create a new conversation and return its ID."""
        conv_id = str(uuid.uuid4())
        self._conversations[conv_id] = {
            "id": conv_id,
            "title": "新对话",
            "messages": [],
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
        }
        return conv_id

    def get_conversation(self, conv_id: str) -> Optional[Dict]:
        """Get a conversation by ID."""
        if conv_id in self._conversations:
            return self._conversations[conv_id]

        # Try to load from disk
        file_path = self.storage_dir / f"{conv_id}.json"
        if file_path.exists():
            with open(file_path, "r", encoding="utf-8") as f:
                conv = json.load(f)
                self._conversations[conv_id] = conv
                return conv
        return None

    def add_message(
        self,
        conv_id: str,
        role: str,
        content: str,
        tool_events: Optional[List[Dict]] = None,
        reasoning_content: Optional[str] = None,
        reasoning_rounds: Optional[List[Dict]] = None,
    ) -> None:
        """Add a message to a conversation."""
        conv = self.get_conversation(conv_id)
        if not conv:
            raise ValueError(f"Conversation {conv_id} not found")

        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
        }
        
        if tool_events:
            message["tool_events"] = tool_events
        if reasoning_content:
            message["reasoning_content"] = reasoning_content
        if reasoning_rounds:
            message["reasoning_rounds"] = reasoning_rounds
            
        conv["messages"].append(message)
        conv["updated_at"] = datetime.now().isoformat()

        # Update title based on first user message
        if role == "user" and conv["title"] == "新对话":
            conv["title"] = content[:50] + ("..." if len(content) > 50 else "")

        # Save to disk
        self._save_conversation(conv_id)

    def get_messages(self, conv_id: str) -> List[Dict]:
        """Get all messages in a conversation."""
        conv = self.get_conversation(conv_id)
        return conv["messages"] if conv else []

    def list_conversations(self) -> List[Dict]:
        """List all conversations (summary)."""
        conversations = []

        # Include in-memory conversations
        for conv in self._conversations.values():
            conversations.append({
                "id": conv["id"],
                "title": conv["title"],
                "created_at": conv["created_at"],
                "updated_at": conv["updated_at"],
                "message_count": len(conv["messages"]),
            })

        # Also load from disk
        for file_path in self.storage_dir.glob("*.json"):
            conv_id = file_path.stem
            if conv_id not in self._conversations:
                with open(file_path, "r", encoding="utf-8") as f:
                    conv = json.load(f)
                    conversations.append({
                        "id": conv["id"],
                        "title": conv["title"],
                        "created_at": conv["created_at"],
                        "updated_at": conv["updated_at"],
                        "message_count": len(conv["messages"]),
                    })

        # Sort by updated_at descending
        conversations.sort(key=lambda x: x["updated_at"], reverse=True)
        return conversations

    def delete_conversation(self, conv_id: str) -> bool:
        """Delete a conversation."""
        # Remove from memory
        if conv_id in self._conversations:
            del self._conversations[conv_id]

        # Remove from disk
        file_path = self.storage_dir / f"{conv_id}.json"
        if file_path.exists():
            file_path.unlink()
            return True
        return False

    def _save_conversation(self, conv_id: str) -> None:
        """Save conversation to disk."""
        if conv_id not in self._conversations:
            return

        file_path = self.storage_dir / f"{conv_id}.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(self._conversations[conv_id], f, ensure_ascii=False, indent=2)

    def get_context_messages(self, conv_id: str, max_messages: int = 10) -> List[Dict]:
        """Get recent messages for context (limited)."""
        messages = self.get_messages(conv_id)
        if len(messages) > max_messages:
            return messages[-max_messages:]
        return messages


# Global memory manager instance
_memory_manager: Optional[MemoryManager] = None


def get_memory_manager() -> MemoryManager:
    """Get or create the global memory manager instance."""
    global _memory_manager
    if _memory_manager is None:
        _memory_manager = MemoryManager()
    return _memory_manager
