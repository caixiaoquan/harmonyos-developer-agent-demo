import { useState } from 'react';
import { User, Bot, Database, Calculator, Globe, ChevronDown, ChevronRight, Loader2, CheckCircle, XCircle, Wrench, Brain } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

const skillIcons = {
  'knowledge-search': Database,
  'calculator': Calculator,
  'web-search': Globe,
  'search_knowledge': Database,
  'search_web': Globe,
  'search_web_aliyun': Globe,
  'activate_skill': Wrench,
};

const skillNames = {
  'knowledge-search': '知识库检索',
  'calculator': '数学计算',
  'web-search': '联网搜索',
  'search_knowledge': '知识库检索',
  'search_web': '联网搜索(华为)',
  'search_web_aliyun': '联网搜索(阿里云)',
  'activate_skill': '激活技能',
};

/**
 * Message list component
 */
export function MessageList({ messages }) {
  return (
    <div className="message-list">
      {messages.length === 0 && (
        <div className="empty-state">
          <Bot size={48} className="empty-icon" />
          <h3>知识问答助手</h3>
          <p>您可以向我提问，我会从知识库中检索信息，或使用工具来帮助您。</p>
        </div>
      )}

      {messages.map((message) => (
        <MessageItem key={message.id} message={message} />
      ))}
    </div>
  );
}

function mergeToolEvents(toolEvents) {
  if (!toolEvents || toolEvents.length === 0) return [];

  const toolMap = new Map();

  toolEvents.forEach((event) => {
    const toolName = event.tool_name;
    if (!toolMap.has(toolName)) {
      toolMap.set(toolName, {
        tool_name: toolName,
        status: 'pending',
        calls: [],
        currentCall: null,
      });
    }
    const tool = toolMap.get(toolName);
    if (event.type === 'tool_call_start') {
      tool.status = 'running';
      tool.currentCall = {
        input: event.input,
        output: null,
        success: null,
      };
    } else if (event.type === 'tool_call_end') {
      if (tool.currentCall) {
        tool.currentCall.output = event.output;
        tool.currentCall.success = event.success;
        tool.calls.push(tool.currentCall);
        tool.currentCall = null;
      }
      tool.status = tool.calls.every(c => c.success) ? 'success' : 'error';
    }
  });

  return Array.from(toolMap.values());
}

function ReasoningCard({ reasoningContent, reasoningRounds, isStreaming }) {
  const [isExpanded, setIsExpanded] = useState(true);
  const [expandedRounds, setExpandedRounds] = useState({});

  if (!reasoningContent && (!reasoningRounds || reasoningRounds.length === 0)) return null;

  const validRounds = reasoningRounds ? reasoningRounds.filter(r => r.content && r.content.trim()) : [];
  const hasMultipleRounds = validRounds.length > 1;

  const getPhaseLabel = (phase) => {
    switch (phase) {
      case 'tool_check': return '工具决策';
      case 'final': return '生成回答';
      default: return phase;
    }
  };

  const toggleRound = (roundKey) => {
    setExpandedRounds(prev => ({
      ...prev,
      [roundKey]: !prev[roundKey]
    }));
  };

  if (hasMultipleRounds) {
    const currentStreamingRound = isStreaming ? validRounds[validRounds.length - 1] : null;

    return (
      <div className="reasoning-card reasoning-multi-round">
        <div className="reasoning-header" onClick={() => !isStreaming && setIsExpanded(!isExpanded)}>
          {isStreaming ? (
            <Loader2 size={14} className="reasoning-icon spinning" />
          ) : (
            <Brain size={14} className="reasoning-icon" />
          )}
          <span className="reasoning-title">
            <strong>深度思考</strong> {isStreaming ? '思考中...' : `思考完成 (${validRounds.length}轮)`}
          </span>
          {!isStreaming && (
            <button className="reasoning-toggle">
              {isExpanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
            </button>
          )}
        </div>
        {isExpanded && (
          <div className="reasoning-rounds">
            {validRounds.map((round, index) => {
              const roundKey = `${round.round}-${round.phase}`;
              const isRoundExpanded = expandedRounds[roundKey] !== false;
              const isCurrentStreaming = isStreaming && currentStreamingRound === round;

              return (
                <div key={roundKey} className={`reasoning-round ${isCurrentStreaming ? 'reasoning-round-streaming' : ''}`}>
                  <div 
                    className="reasoning-round-header" 
                    onClick={() => !isCurrentStreaming && toggleRound(roundKey)}
                  >
                    {isCurrentStreaming ? (
                      <Loader2 size={12} className="reasoning-round-icon spinning" />
                    ) : (
                      <Brain size={12} className="reasoning-round-icon" />
                    )}
                    <span className="reasoning-round-title">
                      第{round.round}轮 - {getPhaseLabel(round.phase)}
                    </span>
                    {!isCurrentStreaming && (
                      <button className="reasoning-round-toggle">
                        {isRoundExpanded ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
                      </button>
                    )}
                  </div>
                  {isRoundExpanded && (
                    <div className="reasoning-round-content">
                      {round.content}
                      {isCurrentStreaming && <span className="cursor">|</span>}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    );
  }

  return (
    <div className={`reasoning-card ${isStreaming ? 'reasoning-streaming' : 'reasoning-complete'}`}>
      <div className="reasoning-header" onClick={() => !isStreaming && setIsExpanded(!isExpanded)}>
        {isStreaming ? (
          <Loader2 size={14} className="reasoning-icon spinning" />
        ) : (
          <Brain size={14} className="reasoning-icon" />
        )}
        <span className="reasoning-title">
          <strong>深度思考</strong> {isStreaming ? '思考中...' : '思考完成'}
        </span>
        {!isStreaming && (
          <button className="reasoning-toggle">
            {isExpanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
          </button>
        )}
      </div>
      {isExpanded && (
        <div className="reasoning-content">
          {reasoningContent}
          {isStreaming && <span className="cursor">|</span>}
        </div>
      )}
    </div>
  );
}

function ToolEventItem({ tool }) {
  const [isExpanded, setIsExpanded] = useState(false);
  const Icon = skillIcons[tool.tool_name] || Wrench;
  const skillName = skillNames[tool.tool_name] || tool.tool_name;

  const isRunning = tool.status === 'running';
  const isSuccess = tool.status === 'success';
  const isError = tool.status === 'error';
  const callCount = tool.calls.length + (tool.currentCall ? 1 : 0);

  let statusText = '调用中...';
  if (isSuccess) statusText = `执行完成 (${callCount}次调用)`;
  if (isError) statusText = `执行失败 (${callCount}次调用)`;

  const formatInput = (input) => {
    if (!input) return '';
    if (typeof input === 'string') return input;
    if (typeof input === 'object') {
      return Object.entries(input)
        .map(([key, value]) => `${key}: ${value}`)
        .join(', ');
    }
    return String(input);
  };

  const allCalls = [...tool.calls];
  if (tool.currentCall) {
    allCalls.push(tool.currentCall);
  }

  const currentInput = tool.currentCall ? formatInput(tool.currentCall.input) : '';

  return (
    <div className={`tool-event ${isRunning ? 'tool-event-running' : ''} ${isSuccess ? 'tool-event-success' : ''} ${isError ? 'tool-event-error' : ''}`}>
      <div className="tool-event-header" onClick={() => !isRunning && setIsExpanded(!isExpanded)}>
        {isRunning ? (
          <Loader2 size={14} className="tool-event-icon spinning" />
        ) : isSuccess ? (
          <CheckCircle size={14} className="tool-event-icon" />
        ) : (
          <XCircle size={14} className="tool-event-icon" />
        )}
        <span className="tool-event-title">
          <strong>{skillName}</strong> {statusText}
        </span>
        {!isRunning && (
          <button className="tool-event-toggle">
            {isExpanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
          </button>
        )}
      </div>
      {isRunning && currentInput && (
        <div className="tool-event-input">
          <span className="tool-event-label">输入:</span>
          <span className="tool-event-value">{currentInput}</span>
        </div>
      )}
      {!isRunning && isExpanded && allCalls.length > 0 && (
        <div className="tool-event-details">
          {allCalls.map((call, index) => (
            <div key={index} className="tool-event-call">
              <div className="tool-event-call-header">第 {index + 1} 次调用</div>
              {call.input && (
                <div className="tool-event-input">
                  <span className="tool-event-label">输入:</span>
                  <span className="tool-event-value">{formatInput(call.input)}</span>
                </div>
              )}
              {call.output && (
                <div className="tool-event-output">
                  <span className="tool-event-label">输出:</span>
                  <div className="tool-event-output-content">
                    {call.output}
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function MessageItem({ message }) {
  const isUser = message.role === 'user';
  const mergedToolEvents = mergeToolEvents(message.toolEvents);
  const hasToolEvents = mergedToolEvents.length > 0;
  const hasReasoning = (message.reasoningContent && message.reasoningContent.length > 0) || 
                       (message.reasoningRounds && message.reasoningRounds.length > 0);

  return (
    <div className={`message-item ${message.role}`}>
      <div className="message-avatar">
        {isUser ? <User size={20} /> : <Bot size={20} />}
      </div>
      <div className="message-content">
        {hasReasoning && (
          <ReasoningCard 
            reasoningContent={message.reasoningContent} 
            reasoningRounds={message.reasoningRounds}
            isStreaming={message.isStreaming} 
          />
        )}
        {hasToolEvents && (
          <div className="tool-events-container">
            {mergedToolEvents.map((tool, index) => (
              <ToolEventItem key={index} tool={tool} />
            ))}
          </div>
        )}
        <div className="message-text">
          {isUser ? (
            message.content
          ) : (
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {message.content}
            </ReactMarkdown>
          )}
          {message.isStreaming && <span className="cursor">|</span>}
        </div>
        {!isUser && message.skillsUsed?.length > 0 && (
          <div className="skills-used">
            {message.skillsUsed.map((skill) => {
              const Icon = skillIcons[skill] || Database;
              return (
                <span key={skill} className="skill-badge">
                  <Icon size={12} /> {skillNames[skill] || skill}
                </span>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
