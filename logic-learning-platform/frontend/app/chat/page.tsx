'use client';

import { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Send, Bot, User, Sparkles, Lightbulb, BookOpen, Loader2, AlertCircle } from 'lucide-react';
import { InlineLogicKeyboard } from '@/components/logic-keyboard/LogicKeyboard';
import { chatApi } from '@/lib/api';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  hints?: string[];
  relatedConcepts?: string[];
}

interface ChatContext {
  current_problem?: string;
  current_proof?: string;
  logic_type?: string;
  chapter?: number;
  topic?: string;
}

const suggestedQuestions = [
  "What is modus ponens?",
  "How do I prove P → Q?",
  "Explain the difference between validity and soundness",
  "What are the rules for existential quantifier?",
  "How do truth trees work?",
  "Give me a practice problem for ∧I",
];

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      role: 'assistant',
      content: `Hello! I'm your AI logic tutor. I can help you with:

- **Proof strategies** - How to approach different types of proofs
- **Inference rules** - Explaining when and how to use rules like MP, MT, ∧I, →I, etc.
- **Concept explanations** - Validity, soundness, semantic vs syntactic approaches
- **Practice problems** - I can give you exercises and check your work
- **forallx Cambridge** - Questions about specific chapters or exercises

What would you like to learn about today?`,
      timestamp: new Date(),
    },
  ]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [useStreaming, setUseStreaming] = useState(true);
  const [context, setContext] = useState<ChatContext>({ logic_type: 'TFL' });
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const abortControllerRef = useRef<AbortController | null>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleInsertSymbol = (symbol: string) => {
    setInput((prev) => prev + symbol);
    inputRef.current?.focus();
  };

  // Build conversation history for API
  const getConversationHistory = () => {
    return messages
      .filter((m) => m.id !== '1') // Exclude initial greeting
      .map((m) => ({
        role: m.role,
        content: m.content,
      }));
  };

  // Stream response from API
  const streamResponse = async (userMessage: string): Promise<string> => {
    const token = typeof window !== 'undefined' ? localStorage.getItem('token') : null;

    if (!token) {
      throw new Error('Please log in to use the chat feature.');
    }

    abortControllerRef.current = new AbortController();

    const response = await fetch(`${API_URL}/api/chat/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
      },
      body: JSON.stringify({
        message: userMessage,
        conversation_history: getConversationHistory(),
        context: context,
      }),
      signal: abortControllerRef.current.signal,
    });

    if (!response.ok) {
      if (response.status === 401) {
        throw new Error('Session expired. Please log in again.');
      } else if (response.status === 503) {
        throw new Error('AI service is not available. Please check server configuration.');
      }
      throw new Error(`Server error: ${response.statusText}`);
    }

    const reader = response.body?.getReader();
    if (!reader) throw new Error('No response body');

    const decoder = new TextDecoder();
    let fullContent = '';
    const assistantMessageId = (Date.now() + 1).toString();

    // Add empty assistant message that we'll update
    setMessages((prev) => [
      ...prev,
      {
        id: assistantMessageId,
        role: 'assistant',
        content: '',
        timestamp: new Date(),
      },
    ]);

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const chunk = decoder.decode(value);
      const lines = chunk.split('\n');

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const data = line.slice(6);
          if (data === '[DONE]') break;
          if (data.startsWith('[ERROR:')) {
            throw new Error(data.slice(7, -1));
          }
          fullContent += data;

          // Update the assistant message with streamed content
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantMessageId
                ? { ...m, content: fullContent }
                : m
            )
          );
        }
      }
    }

    return fullContent;
  };

  // Regular (non-streaming) response
  const sendRegularMessage = async (userMessage: string): Promise<void> => {
    const history = getConversationHistory();
    const response = await chatApi.sendMessage(userMessage, history, context);

    const assistantMessage: Message = {
      id: (Date.now() + 1).toString(),
      role: 'assistant',
      content: response.message,
      hints: response.hints || [],
      relatedConcepts: response.related_concepts || [],
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, assistantMessage]);
  };

  const handleSend = async () => {
    if (!input.trim() || isLoading) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: input.trim(),
      timestamp: new Date(),
    };

    const messageText = input.trim();
    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);
    setError(null);

    try {
      if (useStreaming) {
        await streamResponse(messageText);
      } else {
        await sendRegularMessage(messageText);
      }
    } catch (err: any) {
      console.error('Chat error:', err);
      setError(err.message || 'Failed to get response. Please try again.');

      // Remove the empty assistant message if streaming failed mid-way
      setMessages((prev) => prev.filter((m) => m.content !== ''));
    } finally {
      setIsLoading(false);
      abortControllerRef.current = null;
    }
  };

  // Cancel ongoing request
  const handleCancel = () => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleSuggestedQuestion = (question: string) => {
    setInput(question);
    inputRef.current?.focus();
  };

  return (
    <div className="min-h-screen flex flex-col">
      <div className="flex-1 max-w-4xl mx-auto w-full px-4 py-8">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-accent-100 dark:bg-accent-900/30 text-accent-700 dark:text-accent-300 text-sm font-medium mb-4">
            <Sparkles className="w-4 h-4" />
            AI-Powered Logic Tutor
          </div>
          <h1 className="text-3xl font-bold mb-2">Chat with Your Logic Tutor</h1>
          <p className="text-gray-600 dark:text-gray-400">
            Ask questions about proofs, inference rules, or logic concepts
          </p>
        </div>

        {/* Suggested Questions */}
        {messages.length <= 1 && (
          <div className="mb-8">
            <p className="text-sm text-gray-500 dark:text-gray-400 mb-3">
              Try asking:
            </p>
            <div className="flex flex-wrap gap-2">
              {suggestedQuestions.map((q, i) => (
                <button
                  key={i}
                  onClick={() => handleSuggestedQuestion(q)}
                  className="px-3 py-2 text-sm rounded-lg bg-gray-100 dark:bg-gray-800 hover:bg-primary-100 dark:hover:bg-primary-900/30 transition-colors"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Error Display */}
        {error && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-4 p-4 rounded-lg bg-red-100 dark:bg-red-900/30 border border-red-300 dark:border-red-700"
          >
            <div className="flex items-center gap-2 text-red-700 dark:text-red-300">
              <AlertCircle className="w-5 h-5" />
              <span>{error}</span>
            </div>
          </motion.div>
        )}

        {/* Messages */}
        <div className="space-y-6 mb-6">
          <AnimatePresence>
            {messages.map((message) => (
              <motion.div
                key={message.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                className={`flex gap-4 ${message.role === 'user' ? 'flex-row-reverse' : ''}`}
              >
                {/* Avatar */}
                <div className={`
                  flex-shrink-0 w-10 h-10 rounded-full flex items-center justify-center
                  ${message.role === 'user'
                    ? 'bg-primary-500 text-white'
                    : 'bg-accent-500 text-white'
                  }
                `}>
                  {message.role === 'user' ? (
                    <User className="w-5 h-5" />
                  ) : (
                    <Bot className="w-5 h-5" />
                  )}
                </div>

                {/* Message Content */}
                <div className={`
                  flex-1 max-w-[80%] rounded-2xl px-4 py-3
                  ${message.role === 'user'
                    ? 'bg-primary-500 text-white'
                    : 'glass-card'
                  }
                `}>
                  <div className="prose prose-sm dark:prose-invert max-w-none">
                    {message.content.split('\n').map((line, i) => (
                      <p key={i} className={`${i > 0 ? 'mt-2' : ''} ${message.role === 'user' ? 'text-white' : ''}`}>
                        {line.split('**').map((part, j) =>
                          j % 2 === 1 ? <strong key={j}>{part}</strong> : part
                        )}
                      </p>
                    ))}
                  </div>

                  {/* Show hints and related concepts for assistant messages */}
                  {message.role === 'assistant' && (message.hints?.length || message.relatedConcepts?.length) && (
                    <div className="mt-3 pt-3 border-t border-gray-200 dark:border-gray-700">
                      {message.hints && message.hints.length > 0 && (
                        <div className="mb-2">
                          <div className="flex items-center gap-1 text-xs text-gray-500 dark:text-gray-400 mb-1">
                            <Lightbulb className="w-3 h-3" />
                            <span>Hints</span>
                          </div>
                          <div className="flex flex-wrap gap-1">
                            {message.hints.map((hint, i) => (
                              <span key={i} className="text-xs px-2 py-1 rounded bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700 dark:text-yellow-300">
                                {hint}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}
                      {message.relatedConcepts && message.relatedConcepts.length > 0 && (
                        <div>
                          <div className="flex items-center gap-1 text-xs text-gray-500 dark:text-gray-400 mb-1">
                            <BookOpen className="w-3 h-3" />
                            <span>Related Concepts</span>
                          </div>
                          <div className="flex flex-wrap gap-1">
                            {message.relatedConcepts.map((concept, i) => (
                              <span key={i} className="text-xs px-2 py-1 rounded bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300">
                                {concept}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </motion.div>
            ))}
          </AnimatePresence>

          {/* Loading indicator with cancel button */}
          {isLoading && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="flex gap-4"
            >
              <div className="w-10 h-10 rounded-full bg-accent-500 flex items-center justify-center">
                <Bot className="w-5 h-5 text-white" />
              </div>
              <div className="glass-card rounded-2xl px-4 py-3 flex items-center gap-3">
                <Loader2 className="w-5 h-5 animate-spin text-gray-500" />
                <span className="text-sm text-gray-500">Thinking...</span>
                <button
                  onClick={handleCancel}
                  className="text-xs px-2 py-1 rounded bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 transition-colors"
                >
                  Cancel
                </button>
              </div>
            </motion.div>
          )}

          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Input Area - Fixed at bottom */}
      <div className="sticky bottom-0 bg-gradient-to-t from-gray-50 dark:from-gray-950 to-transparent pt-8 pb-4">
        <div className="max-w-4xl mx-auto px-4">
          <div className="glass-card rounded-2xl p-4">
            {/* Logic keyboard and options */}
            <div className="flex items-center justify-between mb-3">
              <InlineLogicKeyboard onInsert={handleInsertSymbol} />
              <label className="flex items-center gap-2 text-xs text-gray-500 dark:text-gray-400 cursor-pointer">
                <input
                  type="checkbox"
                  checked={useStreaming}
                  onChange={(e) => setUseStreaming(e.target.checked)}
                  className="rounded border-gray-300 dark:border-gray-600"
                />
                <span>Stream response</span>
              </label>
            </div>

            {/* Input */}
            <div className="flex gap-3">
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask about logic, proofs, or inference rules..."
                className="flex-1 px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700
                         bg-white dark:bg-gray-800 resize-none
                         focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                rows={2}
              />
              <button
                onClick={handleSend}
                disabled={!input.trim() || isLoading}
                className="px-6 rounded-xl bg-gradient-to-r from-primary-500 to-accent-500 text-white
                         hover:from-primary-600 hover:to-accent-600 transition-all
                         disabled:opacity-50 disabled:cursor-not-allowed
                         shadow-lg shadow-primary-500/25"
              >
                <Send className="w-5 h-5" />
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
