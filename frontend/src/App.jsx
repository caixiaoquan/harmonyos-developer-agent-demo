import { useState } from 'react';
import { ChatWindow } from './components/ChatWindow';
import { Sidebar } from './components/Sidebar';
import { UploadModal } from './components/UploadModal';
import { useChat } from './hooks/useChat';

function App() {
  const {
    messages,
    conversationId,
    isLoading,
    error,
    sendMessage,
    loadConversation,
    clearConversation,
  } = useChat();

  const [showUpload, setShowUpload] = useState(false);

  const handleSelectConversation = (id) => {
    loadConversation(id);
  };

  const handleNewChat = () => {
    clearConversation();
  };

  const handleUploadComplete = () => {
    // Refresh if needed
    setTimeout(() => setShowUpload(false), 2000);
  };

  return (
    <div className="app">
      <Sidebar
        currentConversationId={conversationId}
        onSelectConversation={handleSelectConversation}
        onNewChat={handleNewChat}
        onUploadClick={() => setShowUpload(true)}
      />
      <main className="main-content">
        <ChatWindow
          messages={messages}
          onSend={sendMessage}
          isLoading={isLoading}
          error={error}
        />
      </main>
      <UploadModal
        isOpen={showUpload}
        onClose={() => setShowUpload(false)}
        onUploadComplete={handleUploadComplete}
      />
    </div>
  );
}

export default App;
