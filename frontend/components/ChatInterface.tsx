"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import {
  Send,
  Bot,
  User,
  BarChart3,
  BookOpen,
  ChevronDown,
  ChevronUp,
  Copy,
  Check,
  Shield,
  Sparkles,
  AlertTriangle,
} from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { cn } from "@/lib/utils";
import { sendChatMessage } from "@/lib/api";
import type { ChatMessage } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { ChartRenderer } from "@/components/ChartRenderer";
import { toast } from "sonner";

const WELCOME_SUGGESTIONS = [
  "Summarize the main findings from the uploaded documents",
  "What are the top 5 error types in the report?",
  "Show a bar chart of defect counts by component",
  "Compare performance metrics across the last 3 months",
];

interface ChatInterfaceProps {
  selectedDocIds: string[];
  piiFilterEnabled: boolean;
}

function TypingIndicator() {
  return (
    <div className="flex items-center gap-1.5 py-2">
      {[0, 1, 2].map((i) => (
        <span
          key={i}
          className="h-2 w-2 rounded-full bg-primary/60 animate-bounce"
          style={{ animationDelay: `${i * 0.15}s` }}
        />
      ))}
    </div>
  );
}

function MessageBubble({ message }: { message: ChatMessage }) {
  const [sourcesOpen, setSourcesOpen] = useState(false);
  const [codeOpen, setCodeOpen] = useState(false);
  const [copied, setCopied] = useState(false);

  const copyToClipboard = async (text: string) => {
    await navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  if (message.role === "user") {
    return (
      <div className="flex items-start justify-end gap-3 animate-fade-in">
        <div className="max-w-[75%] rounded-2xl rounded-tr-sm bg-primary px-4 py-3 text-sm text-primary-foreground shadow-sm">
          {message.content}
        </div>
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-secondary border border-border">
          <User className="h-4 w-4 text-muted-foreground" />
        </div>
      </div>
    );
  }

  return (
    <div className="flex items-start gap-3 animate-fade-in">
      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary/10 border border-primary/20">
        {message.isLoading ? (
          <Sparkles className="h-4 w-4 text-primary animate-pulse" />
        ) : (
          <Bot className="h-4 w-4 text-primary" />
        )}
      </div>

      <div className="max-w-[80%] space-y-3">
        {/* Query type badge */}
        {message.query_type && (
          <div className="flex items-center gap-2">
            {message.query_type === "analytics" ? (
              <Badge variant="default" className="text-[10px] gap-1">
                <BarChart3 className="h-2.5 w-2.5" />
                Analytics Mode
              </Badge>
            ) : (
              <Badge variant="secondary" className="text-[10px] gap-1">
                <BookOpen className="h-2.5 w-2.5" />
                RAG Mode
              </Badge>
            )}
          </div>
        )}

        {/* Main content */}
        <div className="rounded-2xl rounded-tl-sm border border-border bg-card px-4 py-3 shadow-sm">
          {message.isLoading ? (
            <TypingIndicator />
          ) : (
            <div className="prose-chat">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown>
            </div>
          )}
        </div>

        {/* Chart */}
        {message.chart && <ChartRenderer chart={message.chart} />}

        {/* Sources */}
        {message.sources && message.sources.length > 0 && (
          <div className="rounded-xl border border-border bg-card/50 text-xs overflow-hidden">
            <button
              onClick={() => setSourcesOpen((v) => !v)}
              className="flex w-full items-center gap-2 px-3 py-2 text-muted-foreground hover:text-foreground transition-colors"
            >
              <BookOpen className="h-3.5 w-3.5" />
              <span className="font-medium">{message.sources.length} source{message.sources.length > 1 ? "s" : ""}</span>
              {sourcesOpen ? <ChevronUp className="ml-auto h-3 w-3" /> : <ChevronDown className="ml-auto h-3 w-3" />}
            </button>
            {sourcesOpen && (
              <div className="border-t border-border divide-y divide-border">
                {message.sources.map((src, i) => (
                  <div key={i} className="px-3 py-2 space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-foreground truncate">{src.filename}</span>
                      {src.page && (
                        <Badge variant="outline" className="text-[9px] px-1 py-0">p.{src.page}</Badge>
                      )}
                      {src.score !== undefined && (
                        <span className="ml-auto text-[10px] text-muted-foreground">
                          {(src.score * 100).toFixed(0)}% match
                        </span>
                      )}
                    </div>
                    <p className="text-muted-foreground line-clamp-2 text-[11px] leading-relaxed">
                      {src.excerpt}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Analysis code */}
        {message.analysis_code && (
          <div className="rounded-xl border border-border bg-card/50 text-xs overflow-hidden">
            <button
              onClick={() => setCodeOpen((v) => !v)}
              className="flex w-full items-center gap-2 px-3 py-2 text-muted-foreground hover:text-foreground transition-colors"
            >
              <BarChart3 className="h-3.5 w-3.5" />
              <span className="font-medium">Generated analysis code</span>
              {codeOpen ? <ChevronUp className="ml-auto h-3 w-3" /> : <ChevronDown className="ml-auto h-3 w-3" />}
            </button>
            {codeOpen && (
              <div className="border-t border-border">
                <div className="relative">
                  <button
                    onClick={() => copyToClipboard(message.analysis_code!)}
                    className="absolute right-2 top-2 rounded p-1 text-muted-foreground hover:text-foreground transition-colors"
                  >
                    {copied ? <Check className="h-3.5 w-3.5 text-green-500" /> : <Copy className="h-3.5 w-3.5" />}
                  </button>
                  <pre className="overflow-x-auto bg-muted/50 p-4 text-[11px] font-mono leading-relaxed text-foreground">
                    <code>{message.analysis_code}</code>
                  </pre>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export function ChatInterface({ selectedDocIds, piiFilterEnabled }: ChatInterfaceProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const scrollToBottom = useCallback(() => {
    setTimeout(() => {
      scrollRef.current?.scrollIntoView({ behavior: "smooth" });
    }, 50);
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, scrollToBottom]);

  const sendMessage = async (text: string) => {
    if (!text.trim() || isLoading) return;

    const userMsg: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: text.trim(),
      timestamp: new Date(),
    };
    const loadingMsg: ChatMessage = {
      id: crypto.randomUUID(),
      role: "assistant",
      content: "",
      timestamp: new Date(),
      isLoading: true,
    };

    setMessages((prev) => [...prev, userMsg, loadingMsg]);
    setInput("");
    setIsLoading(true);

    try {
      const response = await sendChatMessage({
        message: text.trim(),
        doc_ids: selectedDocIds.length > 0 ? selectedDocIds : undefined,
        pii_filter: piiFilterEnabled,
      });

      setMessages((prev) =>
        prev.map((m) =>
          m.id === loadingMsg.id
            ? {
                ...m,
                content: response.answer,
                query_type: response.query_type,
                sources: response.sources,
                chart: response.chart,
                analysis_code: response.analysis_code,
                isLoading: false,
              }
            : m
        )
      );
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : "Failed to get a response.";
      setMessages((prev) =>
        prev.map((m) =>
          m.id === loadingMsg.id
            ? {
                ...m,
                content: `**Error:** ${errorMsg}`,
                isLoading: false,
              }
            : m
        )
      );
      toast.error(errorMsg);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage(input);
    }
  };

  const handleTextareaInput = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInput(e.target.value);
    const textarea = textareaRef.current;
    if (textarea) {
      textarea.style.height = "auto";
      textarea.style.height = `${Math.min(textarea.scrollHeight, 160)}px`;
    }
  };

  return (
    <div className="flex h-full flex-col">
      {/* Chat messages */}
      <ScrollArea className="flex-1 px-6 py-6">
        {messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full min-h-[400px] text-center">
            <div className="mb-6 flex h-16 w-16 items-center justify-center rounded-2xl bg-primary/10 border border-primary/20">
              <Sparkles className="h-8 w-8 text-primary" />
            </div>
            <h2 className="mb-2 text-xl font-bold text-foreground">
              Ask Anything About Your Documents
            </h2>
            <p className="mb-8 max-w-md text-sm text-muted-foreground">
              The AI automatically switches between semantic search (RAG) and numerical analytics,
              delivering both answers and charts.
            </p>
            <div className="grid grid-cols-2 gap-2 w-full max-w-lg">
              {WELCOME_SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  onClick={() => sendMessage(s)}
                  className="rounded-xl border border-border bg-card/50 px-4 py-3 text-left text-xs text-muted-foreground hover:text-foreground hover:border-primary/40 hover:bg-accent/40 transition-all"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="space-y-6 max-w-3xl mx-auto">
            {messages.map((msg) => (
              <MessageBubble key={msg.id} message={msg} />
            ))}
            <div ref={scrollRef} />
          </div>
        )}
      </ScrollArea>

      {/* Input area */}
      <div className="border-t border-border bg-background/80 backdrop-blur-sm px-6 py-4">
        <div className="max-w-3xl mx-auto">
          {piiFilterEnabled && (
            <div className="mb-2 flex items-center gap-1.5 text-[10px] text-muted-foreground">
              <Shield className="h-3 w-3 text-green-500" />
              PII filtering active — personal data will be masked before processing
            </div>
          )}
          <div className="flex items-end gap-3 rounded-xl border border-border bg-card shadow-sm focus-within:border-primary/50 focus-within:ring-1 focus-within:ring-primary/20 transition-all">
            <textarea
              ref={textareaRef}
              value={input}
              onChange={handleTextareaInput}
              onKeyDown={handleKeyDown}
              placeholder="Ask about your documents... (Shift+Enter for new line)"
              rows={1}
              disabled={isLoading}
              className="flex-1 resize-none bg-transparent px-4 py-3 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none disabled:opacity-50 min-h-[44px] max-h-[160px]"
            />
            <div className="flex items-center gap-2 pr-3 pb-3">
              <Button
                size="icon"
                onClick={() => sendMessage(input)}
                disabled={!input.trim() || isLoading}
                className="h-8 w-8 shrink-0"
              >
                <Send className="h-4 w-4" />
              </Button>
            </div>
          </div>
          <p className="mt-2 text-center text-[10px] text-muted-foreground">
            Press Enter to send &bull; Shift+Enter for new line &bull; AI may produce inaccuracies
          </p>
        </div>
      </div>
    </div>
  );
}
