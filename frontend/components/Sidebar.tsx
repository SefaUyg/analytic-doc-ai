"use client";

import { useState } from "react";
import {
  Brain,
  FileText,
  Table2,
  Trash2,
  ChevronDown,
  ChevronRight,
  Database,
  Sun,
  Moon,
} from "lucide-react";
import { useTheme } from "next-themes";
import { cn } from "@/lib/utils";
import { deleteDocument } from "@/lib/api";
import type { DocumentMeta } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { ScrollArea } from "@/components/ui/scroll-area";
import { FileUpload } from "@/components/FileUpload";
import { toast } from "sonner";

interface SidebarProps {
  documents: DocumentMeta[];
  selectedDocIds: string[];
  onSelectionChange: (ids: string[]) => void;
  onDocumentAdded: (doc: DocumentMeta) => void;
  onDocumentDeleted: (docId: string) => void;
  totalChunks: number;
}

export function Sidebar({
  documents,
  selectedDocIds,
  onSelectionChange,
  onDocumentAdded,
  onDocumentDeleted,
  totalChunks,
}: SidebarProps) {
  const { theme, setTheme } = useTheme();
  const [uploadOpen, setUploadOpen] = useState(true);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const toggleDocSelection = (docId: string) => {
    if (selectedDocIds.includes(docId)) {
      onSelectionChange(selectedDocIds.filter((id) => id !== docId));
    } else {
      onSelectionChange([...selectedDocIds, docId]);
    }
  };

  const handleDelete = async (docId: string, filename: string) => {
    setDeletingId(docId);
    try {
      await deleteDocument(docId);
      onDocumentDeleted(docId);
      toast.success(`"${filename}" removed.`);
    } catch {
      toast.error("Failed to delete document.");
    } finally {
      setDeletingId(null);
    }
  };

  const formatBytes = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  return (
    <aside className="flex h-full w-72 flex-col border-r border-border bg-card">
      {/* Logo */}
      <div className="flex items-center gap-2.5 px-5 py-4">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary">
          <Brain className="h-4 w-4 text-primary-foreground" />
        </div>
        <div>
          <h1 className="text-sm font-bold tracking-tight text-foreground">AnalyticDoc AI</h1>
          <p className="text-[10px] text-muted-foreground">Hybrid Agentic RAG</p>
        </div>
        <Button
          variant="ghost"
          size="icon"
          className="ml-auto h-7 w-7"
          onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
        >
          <Sun className="h-4 w-4 rotate-0 scale-100 transition-all dark:-rotate-90 dark:scale-0" />
          <Moon className="absolute h-4 w-4 rotate-90 scale-0 transition-all dark:rotate-0 dark:scale-100" />
        </Button>
      </div>

      <Separator />

      {/* Stats */}
      <div className="flex items-center gap-3 px-5 py-3">
        <Database className="h-3.5 w-3.5 text-muted-foreground" />
        <span className="text-xs text-muted-foreground">
          {totalChunks.toLocaleString()} chunks indexed
        </span>
        <Badge variant="secondary" className="ml-auto text-[10px]">
          {documents.length} docs
        </Badge>
      </div>

      <Separator />

      <ScrollArea className="flex-1 overflow-y-auto">
        {/* Upload section */}
        <div className="px-3 py-3">
          <button
            onClick={() => setUploadOpen((v) => !v)}
            className="flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-xs font-semibold text-muted-foreground hover:text-foreground transition-colors"
          >
            {uploadOpen ? <ChevronDown className="h-3 w-3" /> : <ChevronRight className="h-3 w-3" />}
            UPLOAD DOCUMENTS
          </button>

          {uploadOpen && (
            <div className="mt-3">
              <FileUpload onDocumentUploaded={onDocumentAdded} />
            </div>
          )}
        </div>

        <Separator />

        {/* Documents list */}
        <div className="px-3 py-3">
          <p className="mb-2 px-2 text-xs font-semibold text-muted-foreground">
            INDEXED DOCUMENTS
          </p>

          {documents.length === 0 ? (
            <p className="px-2 py-4 text-center text-xs text-muted-foreground">
              No documents yet. Upload files above to get started.
            </p>
          ) : (
            <div className="space-y-1">
              {documents.map((doc) => {
                const isSelected = selectedDocIds.includes(doc.doc_id);
                return (
                  <div
                    key={doc.doc_id}
                    className={cn(
                      "group flex items-center gap-2 rounded-lg px-2 py-2.5 cursor-pointer transition-colors text-xs",
                      isSelected
                        ? "bg-primary/15 text-foreground"
                        : "hover:bg-accent text-muted-foreground hover:text-foreground"
                    )}
                    onClick={() => toggleDocSelection(doc.doc_id)}
                  >
                    {doc.has_tables ? (
                      <Table2
                        className={cn(
                          "h-4 w-4 shrink-0",
                          isSelected ? "text-primary" : "text-muted-foreground"
                        )}
                      />
                    ) : (
                      <FileText
                        className={cn(
                          "h-4 w-4 shrink-0",
                          isSelected ? "text-primary" : "text-muted-foreground"
                        )}
                      />
                    )}

                    <div className="min-w-0 flex-1">
                      <p className="truncate font-medium">{doc.filename}</p>
                      <p className="text-[10px] text-muted-foreground">
                        {doc.chunk_count} chunks &bull; {formatBytes(doc.size_bytes)}
                        {doc.has_tables && " · Tables"}
                      </p>
                    </div>

                    {isSelected && (
                      <div className="h-1.5 w-1.5 shrink-0 rounded-full bg-primary" />
                    )}

                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        handleDelete(doc.doc_id, doc.filename);
                      }}
                      disabled={deletingId === doc.doc_id}
                      className="ml-1 shrink-0 rounded p-0.5 text-muted-foreground opacity-0 group-hover:opacity-100 hover:text-destructive transition-all"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </ScrollArea>

      {/* Footer */}
      <Separator />
      <div className="px-5 py-3 text-[10px] text-muted-foreground">
        <p>
          {selectedDocIds.length > 0
            ? `Querying ${selectedDocIds.length} selected doc${selectedDocIds.length > 1 ? "s" : ""}`
            : "Querying all documents"}
        </p>
      </div>
    </aside>
  );
}
