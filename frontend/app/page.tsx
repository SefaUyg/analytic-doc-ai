"use client";

import { useState, useEffect } from "react";
import { Shield, ShieldOff, Info } from "lucide-react";
import type { DocumentMeta } from "@/types";
import { Sidebar } from "@/components/Sidebar";
import { ChatInterface } from "@/components/ChatInterface";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { checkHealth } from "@/lib/api";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";

export default function HomePage() {
  const [documents, setDocuments] = useState<DocumentMeta[]>([]);
  const [selectedDocIds, setSelectedDocIds] = useState<string[]>([]);
  const [piiFilterEnabled, setPiiFilterEnabled] = useState(true);
  const [totalChunks, setTotalChunks] = useState(0);
  const [backendStatus, setBackendStatus] = useState<"online" | "offline" | "checking">("checking");

  useEffect(() => {
    checkHealth()
      .then((h) => {
        setTotalChunks(h.faiss_docs);
        setBackendStatus("online");
      })
      .catch(() => setBackendStatus("offline"));
  }, []);

  const handleDocumentAdded = (doc: DocumentMeta) => {
    setDocuments((prev) => {
      if (prev.some((d) => d.doc_id === doc.doc_id)) return prev;
      return [...prev, doc];
    });
    setTotalChunks((prev) => prev + doc.chunk_count);
  };

  const handleDocumentDeleted = (docId: string) => {
    const doc = documents.find((d) => d.doc_id === docId);
    setDocuments((prev) => prev.filter((d) => d.doc_id !== docId));
    setSelectedDocIds((prev) => prev.filter((id) => id !== docId));
    if (doc) setTotalChunks((prev) => Math.max(0, prev - doc.chunk_count));
  };

  return (
    <TooltipProvider>
      <div className="flex h-screen overflow-hidden bg-background">
        <Sidebar
          documents={documents}
          selectedDocIds={selectedDocIds}
          onSelectionChange={setSelectedDocIds}
          onDocumentAdded={handleDocumentAdded}
          onDocumentDeleted={handleDocumentDeleted}
          totalChunks={totalChunks}
        />

        <main className="flex flex-1 flex-col overflow-hidden">
          {/* Top bar */}
          <header className="flex items-center justify-between border-b border-border bg-card/50 backdrop-blur-sm px-6 py-3">
            <div className="flex items-center gap-3">
              <h2 className="text-sm font-semibold text-foreground">Document Chat</h2>
              <div
                className={`flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[10px] font-medium ${
                  backendStatus === "online"
                    ? "bg-green-500/10 text-green-500"
                    : backendStatus === "offline"
                    ? "bg-destructive/10 text-destructive"
                    : "bg-muted text-muted-foreground"
                }`}
              >
                <span
                  className={`h-1.5 w-1.5 rounded-full ${
                    backendStatus === "online"
                      ? "bg-green-500 animate-pulse"
                      : backendStatus === "offline"
                      ? "bg-destructive"
                      : "bg-muted-foreground"
                  }`}
                />
                {backendStatus === "online" ? "Backend Online" : backendStatus === "offline" ? "Backend Offline" : "Connecting…"}
              </div>
            </div>

            <div className="flex items-center gap-3">
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button
                    variant="ghost"
                    size="sm"
                    className={`gap-2 text-xs ${piiFilterEnabled ? "text-green-500 hover:text-green-400" : "text-muted-foreground"}`}
                    onClick={() => setPiiFilterEnabled((v) => !v)}
                  >
                    {piiFilterEnabled ? (
                      <Shield className="h-3.5 w-3.5" />
                    ) : (
                      <ShieldOff className="h-3.5 w-3.5" />
                    )}
                    PII Filter {piiFilterEnabled ? "ON" : "OFF"}
                  </Button>
                </TooltipTrigger>
                <TooltipContent side="bottom">
                  <p className="text-xs max-w-48">
                    When ON, personal data (names, emails, phone numbers) in your queries is masked before
                    sending to the LLM.
                  </p>
                </TooltipContent>
              </Tooltip>

              {selectedDocIds.length > 0 && (
                <Badge variant="secondary" className="text-xs gap-1">
                  <Info className="h-3 w-3" />
                  {selectedDocIds.length} doc{selectedDocIds.length > 1 ? "s" : ""} selected
                </Badge>
              )}
            </div>
          </header>

          <ChatInterface
            selectedDocIds={selectedDocIds}
            piiFilterEnabled={piiFilterEnabled}
          />
        </main>
      </div>
    </TooltipProvider>
  );
}
