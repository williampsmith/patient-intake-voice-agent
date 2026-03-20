"use client";

import { useEffect, useState } from "react";
import { api, type KnowledgeDocument } from "../../lib/api";
import { Badge } from "../../components/ui/badge";

export default function KnowledgePage() {
  const [documents, setDocuments] = useState<KnowledgeDocument[]>([]);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<any[]>([]);

  useEffect(() => {
    api.getDocuments().then(setDocuments).catch(() => {});
  }, []);

  const handleSearch = async () => {
    if (!query.trim()) return;
    const r = await api.searchKnowledge(query);
    setResults(r);
  };

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Knowledge Base</h1>

      <div className="grid grid-cols-2 gap-6">
        <div className="bg-white rounded-lg p-4 shadow-sm border">
          <h2 className="font-bold mb-3">Indexed Documents</h2>
          {documents.length === 0 ? (
            <p className="text-slate-500 text-sm">
              No documents indexed. Upload documents via the API.
            </p>
          ) : (
            <div className="divide-y">
              {documents.map((doc) => (
                <div key={doc.id} className="py-2 flex justify-between">
                  <div>
                    <div className="text-sm font-medium">{doc.filename}</div>
                    <div className="text-xs text-slate-500">
                      {doc.chunk_count} chunks
                    </div>
                  </div>
                  <Badge variant="outline">{doc.doc_type}</Badge>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="bg-white rounded-lg p-4 shadow-sm border">
          <h2 className="font-bold mb-3">Test Search</h2>
          <div className="flex gap-2 mb-4">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSearch()}
              placeholder="Search knowledge base..."
              className="flex-1 border rounded-md px-3 py-1.5 text-sm"
            />
            <button
              onClick={handleSearch}
              className="bg-slate-900 text-white px-4 py-1.5 rounded-md text-sm hover:bg-slate-800"
            >
              Search
            </button>
          </div>
          <div className="space-y-3">
            {results.map((r, i) => (
              <div key={i} className="border rounded-md p-3 text-sm">
                <div className="flex justify-between mb-1">
                  <span className="text-xs text-slate-500">{r.source}</span>
                  <span className="text-xs text-slate-400">
                    Score: {r.score?.toFixed(2)}
                  </span>
                </div>
                <div className="text-slate-700">{r.content}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
