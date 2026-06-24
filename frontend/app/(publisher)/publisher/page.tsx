"use client";

import { useEffect, useState } from "react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Users, Mail, FileText, Activity } from "lucide-react";
import Link from "next/link";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

type Analytics = {
  total_subscribers: number;
  active_subscribers: number;
  premium_subscribers: number;
  delivered: number;
  opened: number;
  clicked: number;
  open_rate: number;
  click_rate: number;
  articles: number;
};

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

export default function PublisherDashboard() {
  const [analytics, setAnalytics] = useState<Analytics | null>(null);
  const [articles, setArticles] = useState<Article[]>([]);
  const [status, setStatus] = useState("");

  useEffect(() => {
    async function loadStats() {
      try {
        const res = await fetch(`${API_BASE}/api/analytics/summary`);
        const json = await res.json();
        setAnalytics(json);
      } catch (e) {
        console.error(e);
      }
    }
    async function loadArticles() {
      try {
        const res = await fetch(`${API_BASE}/api/articles`);
        const json = await res.json();
        setArticles(json);
      } catch (e) {
        console.error(e);
      }
    }
    loadStats();
    loadArticles();
  }, []);

  async function runBootstrap() {
    setStatus("Bootstrapping pipeline...");
    try {
      const res = await fetch(`${API_BASE}/api/bootstrap`, { method: "POST" });
      await res.json();
      setStatus("Pipeline bootstrap completed.");
      setTimeout(() => setStatus(""), 3000);
    } catch(e) {
      setStatus("Error running bootstrap");
    }
  }

  async function sendDaily() {
    setStatus("Sending daily newsletter...");
    try {
      const res = await fetch(`${API_BASE}/api/newsletters/send/daily`, { method: "POST" });
      await res.json();
      setStatus("Newsletter Sent.");
      setTimeout(() => setStatus(""), 3000);
    } catch(e) {
      setStatus("Error sending newsletter");
    }
  }

  return (
    <div className="space-y-8 max-w-7xl mx-auto">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Overview</h1>
          <p className="text-muted-foreground mt-1">Metrics and operations for your publication.</p>
        </div>
        <div className="flex gap-3">
          <Button variant="outline" onClick={runBootstrap}>Bootstrap Pipeline</Button>
          <Button onClick={sendDaily}>Send Daily Issue</Button>
        </div>
      </div>

      {status && (
        <div className="bg-primary/10 text-primary px-4 py-3 rounded-md text-sm font-medium border border-primary/20">
          {status}
        </div>
      )}

      {/* Metrics Row */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Subscribers</CardTitle>
            <Users className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{analytics?.total_subscribers || 0}</div>
            <p className="text-xs text-muted-foreground">+20% from last month</p>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Avg Open Rate</CardTitle>
            <Mail className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{analytics?.open_rate || 0}%</div>
            <p className="text-xs text-muted-foreground">+4% from last month</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Premium MRR</CardTitle>
            <Activity className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">${(analytics?.premium_subscribers || 0) * 15}</div>
            <p className="text-xs text-muted-foreground">+12% from last month</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Articles Processed</CardTitle>
            <FileText className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{analytics?.articles || 0}</div>
            <p className="text-xs text-muted-foreground">In the database</p>
          </CardContent>
        </Card>
      </div>

      {/* Main Charts & Tables Area */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-7">
        <Card className="col-span-4 overflow-hidden flex flex-col">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle>Collected Articles</CardTitle>
            <Link href="/publisher/articles" className="text-sm font-medium text-primary hover:underline">
              View all
            </Link>
          </CardHeader>
          <CardContent className="flex-1 overflow-auto max-h-[400px] pr-2">
            <div className="space-y-4">
              {articles.length === 0 ? (
                <div className="text-muted-foreground text-sm py-4 text-center">No articles collected yet. Run bootstrap pipeline.</div>
              ) : (
                articles.map(article => (
                  <div key={article.id} className="flex flex-col gap-1 border-b border-border/50 pb-3 last:border-0">
                    <a href={article.url} target="_blank" rel="noreferrer" className="text-sm font-semibold hover:underline">
                      {article.title}
                    </a>
                    <div className="flex items-center gap-3 text-xs text-muted-foreground">
                      <span className="bg-primary/10 text-primary px-2 py-0.5 rounded-full">{article.source_name}</span>
                      <span>Score: {article.score?.toFixed(1)}</span>
                      <span>Status: {article.processing_status}</span>
                      <span>{new Date(article.published_at).toLocaleDateString()}</span>
                    </div>
                  </div>
                ))
              )}
            </div>
          </CardContent>
        </Card>

        <Card className="col-span-3">
          <CardHeader>
            <CardTitle>Recent Pipeline Activity</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex items-center gap-4">
                <div className="h-2 w-2 rounded-full bg-green-500" />
                <div className="flex-1 space-y-1">
                  <p className="text-sm font-medium leading-none">Newsletters Sent</p>
                  <p className="text-xs text-muted-foreground">12 batches processed successfully.</p>
                </div>
                <div className="text-xs text-muted-foreground">10m ago</div>
              </div>
              <div className="flex items-center gap-4">
                <div className="h-2 w-2 rounded-full bg-blue-500" />
                <div className="flex-1 space-y-1">
                  <p className="text-sm font-medium leading-none">AI Summarization</p>
                  <p className="text-xs text-muted-foreground">Generated insights for 45 articles.</p>
                </div>
                <div className="text-xs text-muted-foreground">1h ago</div>
              </div>
              <div className="flex items-center gap-4">
                <div className="h-2 w-2 rounded-full bg-yellow-500" />
                <div className="flex-1 space-y-1">
                  <p className="text-sm font-medium leading-none">RSS Ingestion</p>
                  <p className="text-xs text-muted-foreground">Fetched 120 raw articles from sources.</p>
                </div>
                <div className="text-xs text-muted-foreground">2h ago</div>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

    </div>
  );
}
