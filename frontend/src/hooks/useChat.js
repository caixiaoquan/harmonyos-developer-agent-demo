import { useState, useCallback } from 'react';
import * as api from '../services/api';

/**
 * Custom hook for chat functionality
 */
export function useChat() {
  const [messages, setMessages] = useState([]);
  const [conversationId, setConversationId] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  const sendMessage = useCallback(async (content) => {
    if (!content.trim() || isLoading) return;

    const userMessage = {
      id: Date.now(),
      role: 'user',
      content: content.trim(),
      timestamp: new Date().toISOString(),
    };
    setMessages(prev => [...prev, userMessage]);
    setIsLoading(true);
    setError(null);

    const assistantId = Date.now() + 1;
    setMessages(prev => [...prev, {
      id: assistantId,
      role: 'assistant',
      content: '',
      timestamp: new Date().toISOString(),
      isStreaming: true,
      toolEvents: [],
      reasoningContent: '',
      reasoningRounds: [],
    }]);

    try {
      const result = await api.sendMessage(
        content.trim(),
        conversationId,
        (chunk) => {
          setMessages(prev => prev.map(msg =>
            msg.id === assistantId
              ? { ...msg, content: msg.content + chunk }
              : msg
          ));
        },
        (toolEvent) => {
          setMessages(prev => prev.map(msg =>
            msg.id === assistantId
              ? { ...msg, toolEvents: [...(msg.toolEvents || []), toolEvent] }
              : msg
          ));
        },
        (reasoning, round, phase) => {
          setMessages(prev => prev.map(msg => {
            if (msg.id !== assistantId) return msg;
            
            const currentRounds = msg.reasoningRounds || [];
            const existingRoundIndex = currentRounds.findIndex(r => r.round === round && r.phase === phase);
            
            let newRounds;
            if (existingRoundIndex >= 0) {
              newRounds = [...currentRounds];
              newRounds[existingRoundIndex] = {
                ...newRounds[existingRoundIndex],
                content: newRounds[existingRoundIndex].content + reasoning
              };
            } else {
              newRounds = [...currentRounds, { round, phase, content: reasoning }];
            }
            
            return {
              ...msg,
              reasoningContent: (msg.reasoningContent || '') + reasoning,
              reasoningRounds: newRounds
            };
          }));
        }
      );

      setConversationId(result.conversationId);
      setMessages(prev => prev.map(msg =>
        msg.id === assistantId
          ? { 
              ...msg, 
              isStreaming: false, 
              skillsUsed: result.skillsUsed, 
              toolEvents: result.toolEvents, 
              reasoningContent: result.reasoningContent || msg.reasoningContent || '',
              reasoningRounds: result.reasoningRounds || msg.reasoningRounds || []
            }
          : msg
      ));

    } catch (err) {
      setError(err.message);
      setMessages(prev => prev.filter(msg => msg.id !== assistantId));
    } finally {
      setIsLoading(false);
    }
  }, [conversationId, isLoading]);

  const loadConversation = useCallback(async (id) => {
    try {
      setIsLoading(true);
      const conversation = await api.getConversation(id);
      setConversationId(id);
      setMessages(conversation.messages.map((msg, index) => ({
        id: `${id}-${index}`,
        role: msg.role,
        content: msg.content,
        timestamp: msg.timestamp,
        toolEvents: msg.tool_events || [],
        reasoningContent: msg.reasoning_content || '',
        reasoningRounds: msg.reasoning_rounds || [],
      })));
    } catch (err) {
      setError(err.message);
    } finally {
      setIsLoading(false);
    }
  }, []);

  const clearConversation = useCallback(() => {
    setMessages([]);
    setConversationId(null);
    setError(null);
  }, []);

  return {
    messages,
    conversationId,
    isLoading,
    error,
    sendMessage,
    loadConversation,
    clearConversation,
  };
}
