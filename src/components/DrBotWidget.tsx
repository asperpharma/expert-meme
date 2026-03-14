import { useEffect, useRef, useState } from "react";
import { Loader2, Send, X, Bot, MessageCircle } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ScrollArea } from "@/components/ui/scroll-area";
import { supabase } from "@/integrations/supabase/client";
import { cn } from "@/lib/utils";

interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

const WELCOME_MESSAGE: ChatMessage = {
  role: "assistant",
  content:
    "Hello! I'm Dr. Bot, your personal skincare advisor. I'm here to help you find the perfect dermo-cosmetic products tailored to your skin's unique needs. Tell me about your skin concerns — whether it's hydration, acne, anti-aging, or sun protection — and I'll guide you to pharmacist-vetted recommendations. How can I help you today?",
};

const LUXURY_EASE = [0.19, 1, 0.22, 1] as const;

export const DrBotWidget = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([WELCOME_MESSAGE]);
  const [inputValue, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  const handleSend = async () => {
    if (!inputValue.trim() || isLoading) return;
    const userMsg: ChatMessage = { role: "user", content: inputValue.trim() };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setIsLoading(true);

    try {
      const { data, error } = await supabase.functions.invoke(
        "beauty-assistant",
        { body: { messages: [...messages, userMsg], language: "en" } },
      );
      if (error) throw error;
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: data.reply ?? "I'm sorry, I couldn't process that. Please try again." },
      ]);
    } catch {
      toast.error("Dr. Bot is temporarily unavailable. Please try again shortly.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <>
      {/* Floating toggle button */}
      <AnimatePresence>
        {!isOpen && (
          <motion.button
            initial={{ y: 80, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            exit={{ y: 80, opacity: 0, transition: { duration: 0.25 } }}
            transition={{ type: "spring", stiffness: 280, damping: 24, delay: 1.4 }}
            onClick={() => setIsOpen(true)}
            aria-label="Open Dr. Bot skincare advisor"
            className="fixed bottom-28 right-4 sm:right-8 z-[98] w-14 h-14 rounded-full shadow-[0_8px_32px_-4px_rgba(128,0,32,0.4)] flex items-center justify-center cursor-pointer group focus:outline-none focus-visible:ring-2 focus-visible:ring-[#D4AF37] focus-visible:ring-offset-2"
            style={{ backgroundColor: "#800020" }}
          >
            <Bot className="w-6 h-6 text-white transition-transform duration-300 group-hover:scale-110" />
            {/* Pulse ring */}
            <span className="absolute inset-0 rounded-full animate-ping opacity-30" style={{ backgroundColor: "#800020" }} />
            {/* Hover tooltip */}
            <span className="absolute bottom-full mb-2 right-0 bg-[#4A0E19] text-white text-xs font-sans px-3 py-1.5 rounded-lg whitespace-nowrap opacity-0 group-hover:opacity-100 transition-opacity duration-200 pointer-events-none shadow-lg">
              Chat with Dr. Bot
            </span>
          </motion.button>
        )}
      </AnimatePresence>

      {/* Chat window */}
      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0, y: 40, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 40, scale: 0.96 }}
            transition={{ duration: 0.35, ease: LUXURY_EASE }}
            className="fixed bottom-0 right-0 sm:bottom-6 sm:right-6 z-[99] w-full sm:w-[400px] h-[100dvh] sm:h-[620px] flex flex-col overflow-hidden sm:rounded-2xl shadow-[0_32px_64px_-12px_rgba(74,14,25,0.35)] border border-[#D4AF37]/30"
            style={{ backgroundColor: "#F8F8FF" }}
          >
            {/* ── Header ── */}
            <div
              className="flex items-center justify-between px-5 py-4 shrink-0 relative overflow-hidden"
              style={{ backgroundColor: "#800020" }}
            >
              {/* Subtle gold shimmer sweep */}
              <div className="absolute inset-0 bg-gradient-to-r from-transparent via-[#D4AF37]/10 to-transparent -skew-x-12 translate-x-[-100%] animate-[shimmer_4s_ease-in-out_infinite] pointer-events-none" />

              <div className="flex items-center gap-3 relative z-10">
                {/* Avatar */}
                <div
                  className="w-10 h-10 rounded-full flex items-center justify-center border-2 shrink-0"
                  style={{ borderColor: "#D4AF37", backgroundColor: "#4A0E19" }}
                >
                  <Bot className="w-5 h-5 text-white" />
                </div>

                <div>
                  <h3 className="text-white font-sans font-semibold text-sm tracking-wide leading-none">
                    Dr. Bot
                  </h3>
                  <span className="flex items-center gap-1.5 mt-1">
                    <span className="relative flex h-1.5 w-1.5">
                      <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75" />
                      <span className="relative inline-flex rounded-full h-1.5 w-1.5 bg-green-400" />
                    </span>
                    <span className="text-[#D4AF37]/90 text-[10px] uppercase tracking-widest font-sans">
                      Skincare Advisor · Online
                    </span>
                  </span>
                </div>
              </div>

              <button
                onClick={() => setIsOpen(false)}
                aria-label="Close Dr. Bot"
                className="relative z-10 w-8 h-8 rounded-full flex items-center justify-center text-white/70 hover:text-white hover:bg-white/10 transition-colors duration-200 focus:outline-none focus-visible:ring-1 focus-visible:ring-[#D4AF37]"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* ── Message History ── */}
            <ScrollArea
              ref={scrollRef}
              className="flex-1 px-4 py-4 space-y-3"
              style={{ backgroundColor: "#F8F8FF" }}
            >
              <div className="flex flex-col gap-3">
                {messages.map((msg, i) => (
                  <motion.div
                    key={i}
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.25 }}
                    className={cn("flex w-full", msg.role === "user" ? "justify-end" : "justify-start")}
                  >
                    {msg.role === "assistant" && (
                      <div
                        className="w-6 h-6 rounded-full flex items-center justify-center shrink-0 mr-2 mt-1"
                        style={{ backgroundColor: "#800020" }}
                      >
                        <Bot className="w-3.5 h-3.5 text-white" />
                      </div>
                    )}
                    <div
                      className={cn(
                        "max-w-[80%] px-4 py-3 text-sm leading-relaxed rounded-2xl shadow-sm",
                        msg.role === "user"
                          ? "rounded-br-sm text-white font-medium"
                          : "rounded-bl-sm text-gray-800 border",
                      )}
                      style={
                        msg.role === "user"
                          ? { backgroundColor: "#800020" }
                          : { backgroundColor: "#FFFFFF", borderColor: "#D4AF3740" }
                      }
                    >
                      {msg.content}
                    </div>
                  </motion.div>
                ))}

                {isLoading && (
                  <div className="flex justify-start items-center gap-2">
                    <div
                      className="w-6 h-6 rounded-full flex items-center justify-center shrink-0"
                      style={{ backgroundColor: "#800020" }}
                    >
                      <Bot className="w-3.5 h-3.5 text-white" />
                    </div>
                    <div
                      className="px-4 py-3 rounded-2xl rounded-bl-sm border shadow-sm flex items-center gap-2"
                      style={{ backgroundColor: "#FFFFFF", borderColor: "#D4AF3740" }}
                    >
                      <Loader2 className="w-4 h-4 animate-spin" style={{ color: "#D4AF37" }} />
                      <span className="text-xs text-gray-500 uppercase tracking-wider">Analyzing…</span>
                    </div>
                  </div>
                )}
              </div>
            </ScrollArea>

            {/* ── Input Area ── */}
            <div
              className="px-4 py-3 shrink-0 border-t"
              style={{ backgroundColor: "#F3E5DC", borderColor: "#D4AF3730" }}
            >
              <div className="flex gap-2 items-center">
                <Input
                  value={inputValue}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={handleKeyDown}
                  placeholder="Ask about skincare, ingredients, concerns…"
                  disabled={isLoading}
                  className="flex-1 rounded-full h-11 px-5 text-sm border bg-white/90 focus:ring-1 placeholder:text-gray-400 disabled:opacity-60"
                  style={{ borderColor: "#D4AF3750", outlineColor: "#800020" }}
                />
                <Button
                  onClick={handleSend}
                  disabled={isLoading || !inputValue.trim()}
                  aria-label="Send message to Dr. Bot"
                  className="w-11 h-11 rounded-full p-0 shrink-0 text-white shadow-md transition-all duration-200 hover:scale-105 disabled:opacity-50 disabled:cursor-not-allowed"
                  style={{ backgroundColor: "#800020" }}
                >
                  <Send className="w-4 h-4 ml-0.5" />
                </Button>
              </div>
              <p className="text-center text-[10px] mt-2 font-sans" style={{ color: "#4A0E1999" }}>
                Pharmacist-vetted advice · Always consult your doctor for medical concerns
              </p>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
};

export default DrBotWidget;
