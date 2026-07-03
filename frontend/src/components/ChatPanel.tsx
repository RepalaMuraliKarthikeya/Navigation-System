import React, { useState, useRef, useEffect } from "react";
import { Send, Cpu, MessageSquare, Trash2 } from "lucide-react";
import type { ChatMessage } from "../hooks/useVoiceSocket";

interface ChatPanelProps {
  chatHistory: ChatMessage[];
  transcript: string;
  agentResponse: string;
  agentSteps: string[];
  onSubmitText: (text: string) => void;
  onClearChat: () => void;
  connectionStatus: string;
}

export const ChatPanel: React.FC<ChatPanelProps> = ({
  chatHistory,
  transcript,
  agentResponse,
  agentSteps,
  onSubmitText,
  onClearChat,
  connectionStatus,
}) => {
  const [inputText, setInputText] = useState("");
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  // Auto-scroll chat to latest messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [chatHistory, transcript, agentResponse]);

  const handleSend = (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputText.trim()) return;
    onSubmitText(inputText);
    setInputText("");
  };

  // Humanize intermediate LangGraph steps
  const formatStepName = (step: string) => {
    return step
      .split("_")
      .map(word => word.charAt(0).toUpperCase() + word.slice(1))
      .join(" ");
  };

  return (
    <div className="bg-brand-surface border border-brand-card/50 rounded-2xl p-6 shadow-xl backdrop-blur-md flex flex-col h-[580px]">
      {/* Header */}
      <div className="flex items-center justify-between mb-4 border-b border-gray-800 pb-3">
        <h2 className="text-lg font-semibold text-white flex items-center gap-2">
          <MessageSquare className="w-5 h-5 text-brand-purple" />
          Interactive Session
        </h2>
        <button
          onClick={onClearChat}
          className="text-xs text-gray-500 hover:text-rose-400 flex items-center gap-1 py-1 px-2 hover:bg-rose-950/20 rounded-md transition-all"
        >
          <Trash2 className="w-3.5 h-3.5" />
          Clear
        </button>
      </div>

      {/* Message List */}
      <div className="flex-1 overflow-y-auto pr-2 space-y-4 mb-4 scrollbar-thin scrollbar-thumb-gray-800">
        {chatHistory.length === 0 && !transcript && !agentResponse && (
          <div className="flex flex-col items-center justify-center h-full text-center text-gray-500 space-y-2">
            <Cpu className="w-8 h-8 text-gray-700 animate-pulse-slow" />
            <p className="text-sm">Session is idle. Click "Start Session" and begin speaking.</p>
          </div>
        )}

        {chatHistory.map((msg, idx) => (
          <div
            key={idx}
            className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm shadow-md leading-relaxed ${
                msg.role === "user"
                  ? "bg-brand-purple text-white rounded-br-none"
                  : "bg-brand-card text-gray-100 border border-gray-800 rounded-bl-none"
              }`}
            >
              {msg.content}
            </div>
          </div>
        ))}

        {/* Live Transcription / Processing */}
        {transcript && (
          <div className="flex justify-end">
            <div className="max-w-[85%] bg-brand-purple/40 text-gray-300 rounded-2xl rounded-br-none px-4 py-3 text-sm italic animate-pulse border border-brand-purple/20">
              {transcript}
            </div>
          </div>
        )}

        {/* Streaming AI Draft Response */}
        {agentResponse && !chatHistory.some(m => m.content === agentResponse) && (
          <div className="flex justify-start">
            <div className="max-w-[85%] bg-brand-card border border-brand-cyan/20 text-brand-cyan rounded-2xl rounded-bl-none px-4 py-3 text-sm animate-pulse">
              {agentResponse}
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Agent Reasoning Progress */}
      {agentSteps.length > 0 && (
        <div className="mb-4 bg-brand-dark/50 border border-gray-800/80 rounded-xl p-3">
          <div className="flex items-center gap-1.5 text-xs text-brand-cyan font-semibold mb-2">
            <Cpu className="w-3.5 h-3.5 animate-spin" />
            LangGraph Multi-Agent Steps:
          </div>
          <div className="flex flex-wrap gap-1.5">
            {agentSteps.map((step, idx) => (
              <span
                key={idx}
                className="text-[10px] py-1 px-2 bg-brand-card text-gray-300 border border-gray-800 rounded-md font-medium flex items-center gap-1"
              >
                <span className="w-1.5 h-1.5 rounded-full bg-brand-cyan animate-pulse-slow" />
                {formatStepName(step)}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Input Box */}
      <form onSubmit={handleSend} className="flex gap-2">
        <input
          type="text"
          value={inputText}
          onChange={(e) => setInputText(e.target.value)}
          disabled={connectionStatus !== "connected"}
          placeholder={
            connectionStatus === "connected"
              ? "Type query here or start voice recording..."
              : "Establish session connection first..."
          }
          className="flex-1 bg-brand-dark border border-gray-800 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-brand-purple/70 transition-all placeholder-gray-600 disabled:opacity-40"
        />
        <button
          type="submit"
          disabled={!inputText.trim() || connectionStatus !== "connected"}
          className="p-3 bg-brand-purple hover:bg-brand-purple/90 disabled:opacity-40 disabled:pointer-events-none text-white rounded-xl transition-all shadow-lg shadow-brand-purple/10 flex items-center justify-center"
        >
          <Send className="w-5 h-5" />
        </button>
      </form>
    </div>
  );
};
