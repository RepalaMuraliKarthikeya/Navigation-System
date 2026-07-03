import { useState, useRef, useEffect, useCallback } from "react";

export type ConnectionStatus = "disconnected" | "connecting" | "connected";

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

export const useVoiceSocket = () => {
  const [connectionStatus, setConnectionStatus] = useState<ConnectionStatus>("disconnected");
  const [isRecording, setIsRecording] = useState(false);
  const [isPlaying, setIsPlaying] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [agentResponse, setAgentResponse] = useState("");
  const [agentSteps, setAgentSteps] = useState<string[]>([]);
  const [chatHistory, setChatHistory] = useState<ChatMessage[]>([]);
  const [mode, setMode] = useState<"live" | "mock">("mock");

  const socketRef = useRef<WebSocket | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const audioPlayerRef = useRef<HTMLAudioElement | null>(null);

  // Initialize central audio player
  useEffect(() => {
    const audio = new Audio();
    audio.onplay = () => setIsPlaying(true);
    audio.onended = () => setIsPlaying(false);
    audio.onpause = () => setIsPlaying(false);
    audioPlayerRef.current = audio;

    return () => {
      audio.pause();
      if (audioPlayerRef.current) {
        audioPlayerRef.current.src = "";
      }
    };
  }, []);

  // Connect to the WebSocket backend
  const startSession = useCallback(() => {
    if (socketRef.current) return;

    setConnectionStatus("connecting");
    setAgentSteps([]);
    setTranscript("");
    setAgentResponse("");

    // Point to our FastAPI WS route
    const wsUrl = "ws://127.0.0.1:8000/api/ws/voice";
    const socket = new WebSocket(wsUrl);
    socketRef.current = socket;

    socket.onopen = () => {
      setConnectionStatus("connected");
      // Notify server to bootstrap session
      socket.send(JSON.stringify({ type: "start_session" }));
    };

    socket.onmessage = async (event) => {
      // 1. Handle incoming binary voice chunks (MPEG audio stream)
      if (event.data instanceof Blob) {
        audioChunksRef.current.push(event.data);
        return;
      }

      // 2. Handle incoming JSON metadata events
      try {
        const data = JSON.parse(event.data);
        const msgType = data.type;

        switch (msgType) {
          case "status":
            setMode(data.mode || "mock");
            break;
          case "transcript":
            setTranscript(data.text);
            if (data.is_final) {
              setChatHistory(prev => [...prev, { role: "user", content: data.text }]);
            }
            break;
          case "agent_start":
            setAgentSteps([]);
            setAgentResponse("");
            break;
          case "agent_update":
            setAgentSteps(prev => [...prev, data.step]);
            break;
          case "agent_response":
            setAgentResponse(data.text);
            setChatHistory(prev => [...prev, { role: "assistant", content: data.text }]);
            break;
          case "audio_start":
            // Clear prior buffer
            audioChunksRef.current = [];
            if (audioPlayerRef.current) {
              audioPlayerRef.current.pause();
              audioPlayerRef.current.src = "";
            }
            break;
          case "audio_end":
            // Stitch audio segments together and play
            if (audioChunksRef.current.length > 0 && audioPlayerRef.current) {
              const audioBlob = new Blob(audioChunksRef.current, { type: "audio/mpeg" });
              const audioUrl = URL.createObjectURL(audioBlob);
              audioPlayerRef.current.src = audioUrl;
              audioPlayerRef.current.play().catch(e => {
                console.error("Audio playback error:", e);
                setIsPlaying(false);
              });
            }
            break;
          case "error":
            console.error("Server Socket error:", data.message);
            break;
          default:
            break;
        }
      } catch (err) {
        console.error("Failed to parse WebSocket message:", err);
      }
    };

    socket.onerror = (err) => {
      console.error("WebSocket connection failure:", err);
      setConnectionStatus("disconnected");
    };

    socket.onclose = () => {
      setConnectionStatus("disconnected");
      socketRef.current = null;
    };
  }, []);

  // Close the WebSocket session
  const stopSession = useCallback(() => {
    if (socketRef.current) {
      socketRef.current.close();
      socketRef.current = null;
    }
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== "inactive") {
      mediaRecorderRef.current.stop();
    }
    setIsRecording(false);
  }, []);

  // Request microphone permission and start streaming raw bytes
  const startRecording = useCallback(async () => {
    if (connectionStatus !== "connected" || !socketRef.current) {
      alert("Please connect/start session before recording.");
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      audioChunksRef.current = [];
      setIsRecording(true);
      setTranscript("");
      setAgentResponse("");
      setAgentSteps([]);

      // Create browser media recorder
      const mediaRecorder = new MediaRecorder(stream, { mimeType: "audio/webm" });
      mediaRecorderRef.current = mediaRecorder;

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0 && socketRef.current && socketRef.current.readyState === WebSocket.OPEN) {
          // Stream raw microphone frame over WebSocket
          socketRef.current.send(event.data);
        }
      };

      // Feed frames in small chunks (250ms) to simulate streaming
      mediaRecorder.start(250);
    } catch (err) {
      console.error("Microphone capture failed:", err);
      alert("Microphone permission denied or unsupported device.");
      setIsRecording(false);
    }
  }, [connectionStatus]);

  // Stop recording and signal backend to execute LLM agent flow
  const stopRecording = useCallback(() => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== "inactive") {
      mediaRecorderRef.current.stop();
      // Cleanly stop microphone tracks
      if (mediaRecorderRef.current.stream) {
        mediaRecorderRef.current.stream.getTracks().forEach(track => track.stop());
      }
    }
    
    setIsRecording(false);
    
    // Send stop control message to trigger LangGraph reasoning loop
    if (socketRef.current && socketRef.current.readyState === WebSocket.OPEN) {
      // In mock/test environments, we send a default prompt to trigger response.
      // In production, the backend handles real STT audio buffer completion.
      socketRef.current.send(JSON.stringify({ 
        type: "stop_speaking",
        text: "What does this platform do?" // Default trigger text
      }));
    }
  }, []);

  // Submit text queries directly (fallback/dev typing input)
  const submitTextQuery = useCallback((text: string) => {
    if (!text.trim()) return;

    setTranscript(text);
    setAgentSteps([]);
    setAgentResponse("");
    setChatHistory(prev => [...prev, { role: "user", content: text }]);

    if (socketRef.current && socketRef.current.readyState === WebSocket.OPEN) {
      socketRef.current.send(JSON.stringify({
        type: "stop_speaking",
        text: text
      }));
    } else {
      alert("Session is not active. Click 'Start Session' first.");
    }
  }, []);

  const clearChat = useCallback(() => {
    setChatHistory([]);
    setTranscript("");
    setAgentResponse("");
    setAgentSteps([]);
  }, []);

  return {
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
    clearChat
  };
};
