import { useEffect, useRef, useState } from "react";

interface SpeechRecognitionLike {
  lang: string;
  interimResults: boolean;
  onresult: ((e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onerror: (() => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

type SpeechRecognitionConstructor = new () => SpeechRecognitionLike;

type SpeechWindow = Window & {
  SpeechRecognition?: SpeechRecognitionConstructor;
  webkitSpeechRecognition?: SpeechRecognitionConstructor;
};

export function useVoiceInput(language: "en" | "hi", onTranscript: (text: string) => void) {
  const [listening, setListening] = useState(false);
  const [speakingId, setSpeakingId] = useState<string | null>(null);
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);
  const speakingIdRef = useRef<string | null>(null);
  const speechTokenRef = useRef(0);

  const browserWindow = typeof window === "undefined" ? undefined : (window as SpeechWindow);
  const SpeechCtor = browserWindow?.SpeechRecognition || browserWindow?.webkitSpeechRecognition;
  const isSupported = Boolean(SpeechCtor);
  const isTtsSupported = Boolean(
    browserWindow && "speechSynthesis" in browserWindow && typeof SpeechSynthesisUtterance !== "undefined",
  );

  const stopSpeaking = () => {
    speechTokenRef.current += 1;
    speakingIdRef.current = null;
    setSpeakingId(null);
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
  };

  const stopListening = () => {
    const recognition = recognitionRef.current;
    if (recognition) {
      recognitionRef.current = null;
      try {
        recognition.stop();
      } catch {
        // Recognition may already have stopped in response to a browser event.
      }
    }
    setListening(false);
  };

  const startListening = () => {
    stopSpeaking();
    if (recognitionRef.current) {
      stopListening();
      return;
    }

    if (!SpeechCtor) return;

    try {
      const recognition = new SpeechCtor();
      recognitionRef.current = recognition;
      recognition.lang = language === "hi" ? "hi-IN" : "en-IN";
      recognition.interimResults = false;
      recognition.onresult = (event) => {
        const transcript = event.results?.[0]?.[0]?.transcript;
        if (transcript) onTranscript(transcript);
      };
      const clearRecognition = () => {
        if (recognitionRef.current === recognition) {
          recognitionRef.current = null;
          setListening(false);
        }
      };
      recognition.onerror = clearRecognition;
      recognition.onend = clearRecognition;
      setListening(true);
      recognition.start();
    } catch {
      recognitionRef.current = null;
      setListening(false);
    }
  };

  const speak = (text: string, id = "default") => {
    if (!isTtsSupported || typeof window === "undefined") return;
    if (speakingIdRef.current === id) {
      stopSpeaking();
      return;
    }

    const speechToken = speechTokenRef.current + 1;
    speechTokenRef.current = speechToken;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = language === "hi" ? "hi-IN" : "en-IN";
    const clearSpeaking = () => {
      if (speechTokenRef.current === speechToken) {
        speakingIdRef.current = null;
        setSpeakingId(null);
      }
    };
    utterance.onend = clearSpeaking;
    utterance.onerror = clearSpeaking;
    speakingIdRef.current = id;
    setSpeakingId(id);
    window.speechSynthesis.speak(utterance);
  };

  useEffect(
    () => () => {
      const recognition = recognitionRef.current;
      recognitionRef.current = null;
      if (recognition) {
        try {
          recognition.stop();
        } catch {
          // The component is unmounting; the browser may have ended recognition already.
        }
      }
      if (typeof window !== "undefined" && "speechSynthesis" in window) {
        speechTokenRef.current += 1;
        window.speechSynthesis.cancel();
      }
    },
    [],
  );

  return {
    isSupported,
    isTtsSupported,
    listening,
    speakingId,
    stopSpeaking,
    stopListening,
    startListening,
    speak,
  };
}
