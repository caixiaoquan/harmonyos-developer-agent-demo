/**
 * API service for backend communication
 */

const API_BASE = '/api';

/**
 * Send a chat message and get streaming response
 */
export async function sendMessage(message, conversationId = null, onChunk, onToolEvent, onReasoning) {
  const response = await fetch(`${API_BASE}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      message,
      conversation_id: conversationId,
      stream: true,
    }),
  });

  if (!response.ok) {
    throw new Error(`HTTP error! status: ${response.status}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let result = { content: '', conversationId: conversationId, skillsUsed: [], toolEvents: [], reasoningContent: '', reasoningRounds: [] };

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    const chunk = decoder.decode(value);
    const lines = chunk.split('\n');

    for (const line of lines) {
      if (line.startsWith('data: ')) {
        try {
          const data = JSON.parse(line.slice(6));

          if (data.reasoning) {
            result.reasoningContent += data.reasoning;
            if (onReasoning) onReasoning(data.reasoning, data.round, data.phase);
          }

          if (data.content) {
            result.content += data.content;
            if (onChunk) onChunk(data.content);
          }

          if (data.tool_event) {
            result.toolEvents.push(data.tool_event);
            if (onToolEvent) onToolEvent(data.tool_event);
          }

          if (data.done) {
            result.conversationId = data.conversation_id;
            result.skillsUsed = data.skills_used || [];
            result.toolEvents = data.tool_events || result.toolEvents;
            if (data.reasoning_content) {
              result.reasoningContent = data.reasoning_content;
            }
            if (data.reasoning_rounds) {
              result.reasoningRounds = data.reasoning_rounds;
            }
          }

          if (data.error) {
            throw new Error(data.error);
          }
        } catch (e) {
          // Skip unparseable lines
        }
      }
    }
  }

  return result;
}

/**
 * Send a message without streaming
 */
export async function sendMessageSync(message, conversationId = null) {
  const response = await fetch(`${API_BASE}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      message,
      conversation_id: conversationId,
      stream: false,
    }),
  });

  if (!response.ok) {
    throw new Error(`HTTP error! status: ${response.status}`);
  }

  return response.json();
}

/**
 * Get list of conversations
 */
export async function getConversations() {
  const response = await fetch(`${API_BASE}/conversations`);
  if (!response.ok) throw new Error('Failed to fetch conversations');
  return response.json();
}

/**
 * Get a specific conversation
 */
export async function getConversation(conversationId) {
  const response = await fetch(`${API_BASE}/conversations/${conversationId}`);
  if (!response.ok) throw new Error('Failed to fetch conversation');
  return response.json();
}

/**
 * Delete a conversation
 */
export async function deleteConversation(conversationId) {
  const response = await fetch(`${API_BASE}/conversations/${conversationId}`, {
    method: 'DELETE',
  });
  if (!response.ok) throw new Error('Failed to delete conversation');
  return response.json();
}

/**
 * Get available skills
 */
export async function getSkills() {
  const response = await fetch(`${API_BASE}/skills`);
  if (!response.ok) throw new Error('Failed to fetch skills');
  return response.json();
}

/**
 * Upload a document to knowledge base
 */
export async function uploadDocument(file, onProgress) {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetch(`${API_BASE}/knowledge/upload`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Upload failed');
  }

  return response.json();
}

/**
 * Get knowledge base statistics
 */
export async function getKnowledgeStats() {
  const response = await fetch(`${API_BASE}/knowledge/stats`);
  if (!response.ok) throw new Error('Failed to fetch stats');
  return response.json();
}
