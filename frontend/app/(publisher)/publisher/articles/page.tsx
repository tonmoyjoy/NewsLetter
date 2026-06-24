"use client";

import { useEffect, useState, useMemo } from "react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

type Article = {
  id: number;
  title: string;
  url: string;
  source_name: string;
  category: string;
  score: number;
  processing_status: string;
  published_at: string;
};

export default function ArticlesPage() {
  const [articles, setArticles] = useState<Article[]>([]);
  const [selectedSource, setSelectedSource] = useState<string>("All");

  useEffect(() => {
    async function loadArticles() {
      try {
        const res = await fetch(`${API_BASE}/api/articles`);
        const json = await res.json();
        setArticles(json);
      } catch (e) {
        console.error(e);
      }
    }
    loadArticles();
  }, []);

  const sources = useMemo(() => {
    const counts = articles.reduce((acc, curr) => {
      acc[curr.source_name] = (acc[curr.source_name] || 0) + 1;
      return acc;
    }, {} as Record<string, number>);
    
    return [
      { name: "All", count: articles.length },
      ...Object.entries(counts)
        .map(([name, count]) => ({ name, count }))
        .sort((a, b) => b.count - a.count)
    ];
  }, [articles]);

  const filteredArticles = selectedSource === "All" 
    ? articles 
    : articles.filter(a => a.source_name === selectedSource);

  return (
    <div className="space-y-6 max-w-7xl mx-auto h-[calc(100vh-8rem)] flex flex-col">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Collected Articles</h1>
        <p className="text-muted-foreground mt-1">Browse and filter pipelined articles by source.</p>
      </div>

      <div className="flex-1 flex gap-6 overflow-hidden min-h-0">
        {/* Secondary Sidebar for Sources */}
        <Card className="w-64 flex-shrink-0 flex flex-col hidden md:flex">
          <CardHeader className="py-4 border-b border-border/50">
            <CardTitle className="text-sm font-medium">Sources</CardTitle>
          </CardHeader>
          <CardContent className="p-2 flex-1 overflow-y-auto space-y-1">
            {sources.map(source => (
              <button
                key={source.name}
                onClick={() => setSelectedSource(source.name)}
                className={`w-full flex items-center justify-between px-3 py-2 text-sm rounded-md transition-colors ${
                  selectedSource === source.name 
                    ? "bg-secondary text-secondary-foreground font-medium" 
                    : "text-muted-foreground hover:bg-muted hover:text-foreground"
                }`}
              >
                <span className="truncate pr-2 text-left">{source.name}</span>
                <span className="bg-background px-1.5 py-0.5 rounded text-[10px] tabular-nums border border-border/50">
                  {source.count}
                </span>
              </button>
            ))}
          </CardContent>
        </Card>

        {/* Main Articles List */}
        <Card className="flex-1 flex flex-col overflow-hidden">
          <CardHeader className="py-4 border-b border-border/50 bg-muted/20">
            <div className="flex items-center justify-between">
              <CardTitle className="text-base font-medium">
                {selectedSource === "All" ? "All Articles" : `Articles from ${selectedSource}`}
              </CardTitle>
              <span className="text-sm text-muted-foreground">{filteredArticles.length} results</span>
            </div>
          </CardHeader>
          <CardContent className="p-0 flex-1 overflow-y-auto">
            {filteredArticles.length === 0 ? (
              <div className="flex items-center justify-center h-full text-muted-foreground text-sm">
                No articles found.
              </div>
            ) : (
              <div className="divide-y divide-border/50">
                {filteredArticles.map(article => (
                  <div key={article.id} className="p-4 hover:bg-muted/30 transition-colors">
                    <div className="flex flex-col gap-1.5">
                      <a href={article.url} target="_blank" rel="noreferrer" className="font-semibold text-base hover:underline text-foreground/90 leading-tight">
                        {article.title}
                      </a>
                      <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground mt-1">
                        <span className="inline-flex items-center rounded-full bg-primary/10 px-2.5 py-0.5 text-xs font-medium text-primary">
                          {article.source_name}
                        </span>
                        <div className="flex items-center gap-1">
                          <span className="font-medium">Score:</span> 
                          <span className={article.score > 0.8 ? "text-green-500" : ""}>{article.score?.toFixed(2)}</span>
                        </div>
                        <div className="flex items-center gap-1">
                          <span className="font-medium">Status:</span> 
                          <span>{article.processing_status}</span>
                        </div>
                        <div className="flex items-center gap-1 ml-auto">
                          <span>{new Date(article.published_at).toLocaleString()}</span>
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
