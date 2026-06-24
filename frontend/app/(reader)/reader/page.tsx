"use client";

import { useEffect, useState } from "react";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { BookmarkPlus, Share, ExternalLink } from "lucide-react";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

type Article = {
  id: number;
  title: string;
  url: string;
  source_name: string;
  category: string;
  summary?: string;
  insight?: string;
  headline?: string;
  score: number;
};

export default function ReaderPage() {
  const [articles, setArticles] = useState<Article[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadFeed() {
      try {
        const res = await fetch(`${API_BASE}/api/articles`);
        const json = await res.json();
        setArticles(Array.isArray(json) ? json : []);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    }
    loadFeed();
  }, []);

  return (
    <div className="max-w-5xl mx-auto space-y-8">
      {/* Hero Greeting */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Good Morning 👋</h1>
        <p className="text-muted-foreground mt-2">Here is your curated AI newspaper for today.</p>
      </div>

      {/* Trending Topics (Placeholder) */}
      <div className="flex gap-2 overflow-x-auto pb-2 scrollbar-hide">
        <Badge variant="secondary" className="px-4 py-1.5 cursor-pointer hover:bg-secondary/80"># Artificial Intelligence</Badge>
        <Badge variant="secondary" className="px-4 py-1.5 cursor-pointer hover:bg-secondary/80"># Startups</Badge>
        <Badge variant="secondary" className="px-4 py-1.5 cursor-pointer hover:bg-secondary/80"># Technology</Badge>
        <Badge variant="secondary" className="px-4 py-1.5 cursor-pointer hover:bg-secondary/80"># Agents</Badge>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        
        {/* Main Feed */}
        <div className="lg:col-span-2 space-y-6">
          <h2 className="text-xl font-semibold border-b pb-2">Your Feed</h2>
          
          {loading ? (
            <p className="text-sm text-muted-foreground">Loading intelligence...</p>
          ) : (
            <div className="space-y-6">
              {articles.slice(0, 10).map((a) => (
                <Card key={a.id} className="group hover:border-border/80 transition-colors">
                  <CardHeader className="pb-3">
                    <div className="flex justify-between items-start mb-2">
                      <div className="flex gap-2 items-center">
                        <span className="text-xs font-medium text-muted-foreground">{a.source_name}</span>
                        <span className="text-xs text-muted-foreground">•</span>
                        <Badge variant="outline" className="text-[10px] uppercase tracking-wider">{a.category}</Badge>
                      </div>
                      <Badge variant="secondary" className="bg-blue-500/10 text-blue-500 hover:bg-blue-500/20">
                        Score {a.score.toFixed(1)}
                      </Badge>
                    </div>
                    <CardTitle className="text-xl leading-tight group-hover:text-primary transition-colors">
                      {a.headline || a.title}
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    {a.summary && <p className="text-sm text-muted-foreground leading-relaxed">{a.summary}</p>}
                    {a.insight && (
                      <div className="bg-muted/50 rounded-lg p-3 border border-border/50">
                        <p className="text-sm text-foreground/90 font-medium">✨ AI Insight</p>
                        <p className="text-sm text-muted-foreground mt-1">{a.insight}</p>
                      </div>
                    )}
                    <div className="flex gap-2 pt-2">
                      <Button variant="outline" size="sm" className="h-8 gap-2">
                        <BookmarkPlus className="h-3.5 w-3.5" /> Save
                      </Button>
                      <Button variant="outline" size="sm" className="h-8 gap-2">
                        <Share className="h-3.5 w-3.5" /> Share
                      </Button>
                      <Button variant="secondary" size="sm" className="h-8 gap-2 ml-auto" asChild>
                        <a href={a.url} target="_blank" rel="noreferrer">
                          Read Original <ExternalLink className="h-3.5 w-3.5 ml-1" />
                        </a>
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </div>

        {/* Right Sidebar - Newsletter & Stats */}
        <div className="space-y-6">
          <Card className="bg-gradient-to-br from-indigo-500/10 via-purple-500/10 to-pink-500/10 border-purple-500/20">
            <CardHeader>
              <Badge className="w-fit mb-2 bg-purple-500/20 text-purple-300 hover:bg-purple-500/30">New Edition</Badge>
              <CardTitle>Today's Briefing</CardTitle>
              <CardDescription>Generated just for you, featuring 12 hand-picked stories.</CardDescription>
            </CardHeader>
            <CardContent>
              <Button className="w-full bg-purple-600 hover:bg-purple-700 text-white">Read Newsletter</Button>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-sm font-medium">Reading Stats</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex justify-between items-center border-b border-border/50 pb-2">
                <span className="text-sm text-muted-foreground">Streak</span>
                <span className="font-medium">12 Days</span>
              </div>
              <div className="flex justify-between items-center border-b border-border/50 pb-2">
                <span className="text-sm text-muted-foreground">Articles Read</span>
                <span className="font-medium">145</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-sm text-muted-foreground">Top Topic</span>
                <Badge variant="outline">AI</Badge>
              </div>
            </CardContent>
          </Card>
        </div>

      </div>
    </div>
  );
}
