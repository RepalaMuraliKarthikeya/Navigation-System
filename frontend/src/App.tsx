import React from "react";
import { Mic, MicOff, Wifi, WifiOff, Volume2, Activity, ShieldCheck } from "lucide-react";
import { useVoiceSocket } from "./hooks/useVoiceSocket";
import { DocumentIngester } from "./components/DocumentIngester";
import { ChatPanel } from "./components/ChatPanel";

const App: React.FC = () => {
  const {
    connectionStatus,
    isRecording,
    isPlaying,
    transcript,
    agentResponse,
    agentSteps,
    chatHistory,
    mode,
    startSession,
    stopSession,
    startRecording,
    stopRecording,
    submitTextQuery,
    clearChat,
  } = useVoiceSocket();

  return (
    <div className="min-h-screen bg-brand-dark flex flex-col antialiased">
      {/* Header Navigation */}
      <header className="border-b border-brand-card/50 bg-brand-surface/40 backdrop-blur-md sticky top-0 z-50 px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-gradient-to-tr from-brand-cyan to-brand-purple rounded-xl text-white shadow-md shadow-brand-cyan/20">
            <Activity className="w-6 h-6 animate-pulse-slow" />
          </div>
          <div>
            <h1 className="text-lg font-bold text-white tracking-wide">ANTIGRAVITY</h1>
            <p className="text-xs text-gray-500 font-medium">Enterprise Voice Intelligence Platform</p>
          </div>
        </div>

        {/* System Connection State Badges */}
        <div className="flex items-center gap-3">
          {/* Mode Flag */}
          <div className="flex items-center gap-1.5 px-3 py-1.5 bg-brand-card border border-gray-800 rounded-full text-xs font-semibold text-gray-300">
            <ShieldCheck className={`w-3.5 h-3.5 ${mode === "live" ? "text-emerald-400" : "text-amber-400"}`} />
            {mode === "live" ? "Production Live" : "Sandbox Sandbox"}
          </div>

          {/* Connection Trigger */}
          {connectionStatus === "disconnected" ? (
            <button
              onClick={startSession}
              className="flex items-center gap-2 px-4 py-2 bg-brand-card hover:bg-brand-card/90 text-sm font-semibold text-white border border-gray-800 rounded-xl transition-all shadow-md cursor-pointer"
            >
              <WifiOff className="w-4 h-4 text-gray-400" />
              Connect Socket
            </button>
          ) : (
            <button
              onClick={stopSession}
              className={`flex items-center gap-2 px-4 py-2 text-sm font-semibold text-white border rounded-xl transition-all shadow-md cursor-pointer ${
                connectionStatus === "connecting"
                  ? "bg-brand-card border-gray-800 animate-pulse"
                  : "bg-brand-purple/20 border-brand-purple hover:bg-brand-purple/35"
              }`}
            >
              <Wifi className={`w-4 h-4 ${connectionStatus === "connected" ? "text-brand-cyan animate-pulse" : "text-gray-400"}`} />
              {connectionStatus === "connecting" ? "Connecting..." : "Disconnect"}
            </button>
          )}
        </div>
      </header>

      {/* Main Content Body */}
      <main className="flex-1 max-w-7xl w-full mx-auto p-6 md:p-8 grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        
        {/* Left Column: Recording Node & RAG Uplink */}
        <div className="lg:col-span-5 space-y-8 flex flex-col justify-between">
          
          {/* Main Voice Control Center */}
          <div className="bg-brand-surface border border-brand-card/50 rounded-2xl p-8 shadow-xl backdrop-blur-md text-center flex flex-col items-center justify-center relative overflow-hidden">
            
            {/* Ambient Background Wave effect when active */}
            {isRecording && (
              <div className="absolute inset-0 bg-brand-cyan/5 animate-pulse-slow pointer-events-none z-0" />
            )}
            {isPlaying && (
              <div className="absolute inset-0 bg-brand-purple/5 animate-pulse-slow pointer-events-none z-0" />
            )}

            <h2 className="text-gray-400 font-semibold tracking-wider text-xs uppercase mb-8 z-10">
              Interactive Speech Control
            </h2>

            {/* Circular Pulse Microphone Button */}
            <div className="relative mb-8 z-10">
              {isRecording && (
                <div className="absolute inset-0 rounded-full animate-pulse-ring bg-brand-cyan/20" />
              )}
              <button
                disabled={connectionStatus !== "connected"}
                onClick={isRecording ? stopRecording : startRecording}
                className={`w-28 h-28 rounded-full flex items-center justify-center transition-all duration-300 shadow-2xl relative cursor-pointer disabled:opacity-40 disabled:pointer-events-none ${
                  isRecording
                    ? "bg-gradient-to-br from-red-500 to-rose-600 shadow-rose-500/20 text-white"
                    : "bg-gradient-to-br from-brand-cyan to-brand-blue hover:scale-105 shadow-brand-cyan/15 text-white"
                }`}
              >
                {isRecording ? (
                  <MicOff className="w-10 h-10 animate-bounce" />
                ) : (
                  <Mic className="w-10 h-10" />
                )}
              </button>
            </div>

            {/* Text description states */}
            <div className="z-10 mb-6">
              {connectionStatus !== "connected" && (
                <span className="text-gray-500 text-sm font-medium">Connect session to activate mic</span>
              )}
              {connectionStatus === "connected" && !isRecording && !isPlaying && (
                <span className="text-gray-300 text-sm font-medium">Click microphone button and speak</span>
              )}
              {isRecording && (
                <div className="flex flex-col items-center gap-1.5">
                  <span className="text-brand-cyan text-sm font-semibold animate-pulse">Streaming Microphone Stream...</span>
                  <span className="text-xs text-gray-500">Click to stop and submit response</span>
                </div>
              )}
              {isPlaying && (
                <div className="flex items-center gap-2 justify-center text-brand-purple text-sm font-semibold">
                  <Volume2 className="w-4 h-4 animate-bounce" />
                  <span>Streaming Synthesized Output...</span>
                </div>
              )}
            </div>

            {/* Real-time wave graphics simulation */}
            {(isRecording || isPlaying) && (
              <div className="flex items-center justify-center gap-1 h-6 w-full z-10">
                {[...Array(9)].map((_, i) => (
                  <div
                    key={i}
                    style={{
                      animationDelay: `${i * 0.15}s`,
                      height: `${10 + Math.random() * 90}%`
                    }}
                    className={`w-1.5 rounded-full transition-all duration-150 ${
                      isRecording ? "bg-brand-cyan animate-bounce" : "bg-brand-purple animate-bounce"
                    }`}
                  />
                ))}
              </div>
            )}
          </div>

          {/* Document ingester */}
          <DocumentIngester />
        </div>

        {/* Right Column: Chat Dialog Box & Logs */}
        <div className="lg:col-span-7">
          <ChatPanel
            chatHistory={chatHistory}
            transcript={transcript}
            agentResponse={agentResponse}
            agentSteps={agentSteps}
            onSubmitText={submitTextQuery}
            onClearChat={clearChat}
            connectionStatus={connectionStatus}
          />
        </div>
      </main>
    </div>
  );
};

export default App;
