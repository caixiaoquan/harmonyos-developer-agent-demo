import { useState, useEffect } from 'react';
import { MessageSquare, Plus, Trash2, FileUp } from 'lucide-react';
import * as api from '../services/api';

/**
 * Sidebar component for conversation history
 */
export function Sidebar({
  currentConversationId,
  onSelectConversation,
  onNewChat,
  onUploadClick,
}) {
  const [conversations, setConversations] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadConversations();
  }, [currentConversationId]);

  const loadConversations = async () => {
    try {
      const data = await api.getConversations();
      setConversations(data);
    } catch (err) {
      console.error('Failed to load conversations:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (e, id) => {
    e.stopPropagation();
    if (confirm('确定要删除这个对话吗？')) {
      try {
        await api.deleteConversation(id);
        setConversations(prev => prev.filter(c => c.id !== id));
        if (currentConversationId === id) {
          onNewChat();
        }
      } catch (err) {
        console.error('Failed to delete conversation:', err);
      }
    }
  };

  const formatDate = (dateStr) => {
    const date = new Date(dateStr);
    const now = new Date();
    const diffMs = now - date;
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

    if (diffDays === 0) return '今天';
    if (diffDays === 1) return '昨天';
    if (diffDays < 7) return `${diffDays}天前`;
    return date.toLocaleDateString('zh-CN');
  };

  return (
    <div className="sidebar">
      <div className="sidebar-header">
        <button className="new-chat-btn" onClick={onNewChat}>
          <Plus size={18} /> 新对话
        </button>
        <button className="upload-btn" onClick={onUploadClick} title="上传文档">
          <FileUp size={18} />
        </button>
      </div>

      <div className="sidebar-title">历史记录</div>

      <div className="conversation-list">
        {loading ? (
          <div className="loading">加载中...</div>
        ) : conversations.length === 0 ? (
          <div className="empty">暂无对话记录</div>
        ) : (
          conversations.map((conv) => (
            <div
              key={conv.id}
              className={`conversation-item ${
                conv.id === currentConversationId ? 'active' : ''
              }`}
              onClick={() => onSelectConversation(conv.id)}
            >
              <MessageSquare size={16} className="conv-icon" />
              <div className="conv-info">
                <div className="conv-title">{conv.title}</div>
                <div className="conv-meta">
                  {formatDate(conv.updated_at)} · {conv.message_count}条消息
                </div>
              </div>
              <button
                className="delete-btn"
                onClick={(e) => handleDelete(e, conv.id)}
                title="删除"
              >
                <Trash2 size={14} />
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
