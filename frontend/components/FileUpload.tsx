"use client";

import { useState, useCallback } from "react";
import { useDropzone } from "react-dropzone";
import {
  Upload,
  FileText,
  Table2,
  X,
  CheckCircle2,
  AlertCircle,
  Loader2,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { uploadDocument } from "@/lib/api";
import type { DocumentMeta } from "@/types";
import { toast } from "sonner";

interface FileUploadProps {
  onDocumentUploaded: (doc: DocumentMeta) => void;
}

const ACCEPTED_TYPES: Record<string, string[]> = {
  "application/pdf": [".pdf"],
  "text/csv": [".csv"],
  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": [".xlsx"],
  "application/vnd.ms-excel": [".xls"],
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [".docx"],
  "text/plain": [".txt"],
};

interface UploadItem {
  file: File;
  status: "pending" | "uploading" | "success" | "error";
  error?: string;
  doc?: DocumentMeta;
}

export function FileUpload({ onDocumentUploaded }: FileUploadProps) {
  const [items, setItems] = useState<UploadItem[]>([]);

  const processFiles = useCallback(
    async (files: File[]) => {
      const newItems: UploadItem[] = files.map((f) => ({ file: f, status: "pending" }));
      setItems((prev) => [...prev, ...newItems]);

      for (let i = 0; i < newItems.length; i++) {
        const item = newItems[i];
        setItems((prev) =>
          prev.map((it) =>
            it.file === item.file ? { ...it, status: "uploading" } : it
          )
        );

        try {
          const response = await uploadDocument(item.file);
          if (response.success && response.document) {
            setItems((prev) =>
              prev.map((it) =>
                it.file === item.file
                  ? { ...it, status: "success", doc: response.document }
                  : it
              )
            );
            onDocumentUploaded(response.document!);
            toast.success(`"${item.file.name}" uploaded successfully.`);
          }
        } catch (err) {
          const msg = err instanceof Error ? err.message : "Upload failed";
          setItems((prev) =>
            prev.map((it) =>
              it.file === item.file ? { ...it, status: "error", error: msg } : it
            )
          );
          toast.error(`Failed to upload "${item.file.name}": ${msg}`);
        }
      }
    },
    [onDocumentUploaded]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    accept: ACCEPTED_TYPES,
    maxSize: 50 * 1024 * 1024,
    onDrop: processFiles,
    onDropRejected: (rejections) => {
      rejections.forEach((r) => {
        toast.error(`Rejected "${r.file.name}": ${r.errors[0]?.message}`);
      });
    },
  });

  const removeItem = (file: File) => {
    setItems((prev) => prev.filter((it) => it.file !== file));
  };

  return (
    <div className="space-y-3">
      <div
        {...getRootProps()}
        className={cn(
          "relative flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-8 text-center cursor-pointer transition-all duration-200",
          isDragActive
            ? "border-primary bg-primary/10 scale-[1.01]"
            : "border-border hover:border-primary/50 hover:bg-accent/30"
        )}
      >
        <input {...getInputProps()} />
        <div
          className={cn(
            "mb-4 rounded-full p-4 transition-colors",
            isDragActive ? "bg-primary/20" : "bg-muted"
          )}
        >
          <Upload className={cn("h-8 w-8", isDragActive ? "text-primary" : "text-muted-foreground")} />
        </div>
        <p className="font-semibold text-sm text-foreground">
          {isDragActive ? "Drop files here" : "Upload Documents"}
        </p>
        <p className="mt-1 text-xs text-muted-foreground">
          PDF, CSV, Excel, DOCX, TXT &mdash; up to 50 MB each
        </p>
        <div className="mt-3 flex flex-wrap justify-center gap-2">
          {["PDF", "CSV", "XLSX", "DOCX", "TXT"].map((ext) => (
            <span
              key={ext}
              className="rounded px-2 py-0.5 text-[10px] font-medium bg-secondary text-secondary-foreground"
            >
              {ext}
            </span>
          ))}
        </div>
      </div>

      {items.length > 0 && (
        <div className="space-y-2">
          {items.map((item) => (
            <div
              key={item.file.name + item.file.lastModified}
              className={cn(
                "flex items-center gap-3 rounded-lg border p-3 text-sm transition-colors",
                item.status === "success" && "border-green-500/30 bg-green-500/5",
                item.status === "error" && "border-destructive/30 bg-destructive/5",
                item.status === "uploading" && "border-primary/30 bg-primary/5",
                item.status === "pending" && "border-border"
              )}
            >
              {item.doc?.has_tables ? (
                <Table2 className="h-4 w-4 shrink-0 text-muted-foreground" />
              ) : (
                <FileText className="h-4 w-4 shrink-0 text-muted-foreground" />
              )}

              <div className="min-w-0 flex-1">
                <p className="truncate font-medium text-xs text-foreground">{item.file.name}</p>
                {item.status === "success" && item.doc && (
                  <p className="text-[10px] text-muted-foreground">
                    {item.doc.chunk_count} chunks &bull; {item.doc.has_tables ? "Has tables" : "Text only"}
                  </p>
                )}
                {item.status === "error" && (
                  <p className="text-[10px] text-destructive">{item.error}</p>
                )}
              </div>

              <div className="shrink-0">
                {item.status === "uploading" && (
                  <Loader2 className="h-4 w-4 animate-spin text-primary" />
                )}
                {item.status === "success" && (
                  <CheckCircle2 className="h-4 w-4 text-green-500" />
                )}
                {item.status === "error" && (
                  <AlertCircle className="h-4 w-4 text-destructive" />
                )}
                {item.status === "pending" && (
                  <button onClick={() => removeItem(item.file)} className="text-muted-foreground hover:text-foreground">
                    <X className="h-4 w-4" />
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
