"use client";

import { useEffect, useState } from "react";
import { useUser } from "@clerk/nextjs";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Settings2, Hash, Plus, X, Rss, Clock, Bell, Mail, LayoutDashboard, Target, ZapOff } from "lucide-react";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

type Preferences = {
  topics: string[];
  include_keywords: string[];
  exclude_keywords: string[];
  preferred_sources: string[];
  frequency: string;
  preferred_time: string;
  delivery_email_enabled: boolean;
  delivery_dashboard_enabled: boolean;
};

export default function ReaderSettings() {
  const { user, isLoaded } = useUser();
  const [prefs, setPrefs] = useState<Preferences>({
    topics: [],
    include_keywords: [],
    exclude_keywords: [],
    preferred_sources: [],
    frequency: "daily",
    preferred_time: "08:00",
    delivery_email_enabled: true,
    delivery_dashboard_enabled: true,
  });

  const [inputs, setInputs] = useState({
    topics: "",
    include_keywords: "",
    exclude_keywords: "",
    preferred_sources: "",
  });

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    async function load() {
      if (!isLoaded) return;
      if (!user) {
        setLoading(false);
        return;
      }
      try {
        const res = await fetch(`${API_BASE}/api/preferences/me`, {
          headers: {
            "x-user-id": user.id.replace(/\D/g, "").slice(0, 5) || "1",
          }
        });
        if (res.ok) {
          const data = await res.json();
          setPrefs({
            topics: data.topics || [],
            include_keywords: data.include_keywords || [],
            exclude_keywords: data.exclude_keywords || [],
            preferred_sources: data.preferred_sources || [],
            frequency: data.frequency || "daily",
            preferred_time: data.preferred_time || "08:00",
            delivery_email_enabled: data.delivery_email_enabled ?? true,
            delivery_dashboard_enabled: data.delivery_dashboard_enabled ?? true,
          });
        }
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [user, isLoaded]);

  async function savePreferences() {
    if (!user) return;
    setSaving(true);
    try {
      await fetch(`${API_BASE}/api/preferences/me`, {
        method: "PUT",
        headers: { 
          "Content-Type": "application/json",
          "x-user-id": user.id.replace(/\D/g, "").slice(0, 5) || "1",
        },
        body: JSON.stringify(prefs),
      });
      alert("Preferences saved successfully!");
    } catch (e) {
      alert("Error saving preferences.");
    } finally {
      setSaving(false);
    }
  }

  function handleAddTag(field: keyof typeof inputs, e: React.KeyboardEvent<HTMLInputElement>) {
    if (e.key === "Enter" && inputs[field].trim()) {
      e.preventDefault();
      const val = inputs[field].trim();
      const list = prefs[field as keyof Preferences] as string[];
      if (!list.includes(val)) {
        setPrefs({ ...prefs, [field]: [...list, val] });
      }
      setInputs({ ...inputs, [field]: "" });
    }
  }

  function handleRemoveTag(field: keyof Preferences, val: string) {
    const list = prefs[field] as string[];
    setPrefs({ ...prefs, [field]: list.filter(item => item !== val) });
  }

  if (!isLoaded || loading) return (
    <div className="flex h-[50vh] items-center justify-center">
      <div className="flex flex-col items-center gap-2 text-muted-foreground">
        <Settings2 className="h-8 w-8 animate-spin" />
        <p>Loading your preferences...</p>
      </div>
    </div>
  );

  return (
    <div className="max-w-5xl mx-auto space-y-8 pb-24 animate-in fade-in duration-500">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Feed Preferences</h1>
          <p className="text-muted-foreground mt-1 text-sm">Fine-tune your personal news pipeline algorithm and delivery schedules.</p>
        </div>
        <Button onClick={savePreferences} size="lg" disabled={saving} className="w-full md:w-auto shadow-md">
          {saving ? (
            <><Settings2 className="mr-2 h-4 w-4 animate-spin" /> Saving Changes...</>
          ) : (
            "Save Preferences"
          )}
        </Button>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        {/* Content Curation Column */}
        <div className="space-y-6">
          <Card className="border-border/50 shadow-sm hover:shadow-md transition-shadow">
            <CardHeader className="pb-3 border-b border-border/20">
              <div className="flex items-center gap-2">
                <div className="p-1.5 rounded-md bg-primary/10">
                  <Hash className="h-4 w-4 text-primary" />
                </div>
                <CardTitle className="text-lg">Content Topics</CardTitle>
              </div>
              <CardDescription>Broad categories you are interested in tracking.</CardDescription>
            </CardHeader>
            <CardContent className="pt-4 space-y-4">
              <div className="flex flex-wrap gap-2 min-h-[32px]">
                {prefs.topics.length === 0 && <span className="text-xs text-muted-foreground italic flex items-center">No topics added yet.</span>}
                {prefs.topics.map((t) => (
                  <Badge key={t} variant="secondary" className="px-3 py-1.5 text-xs font-medium flex items-center gap-1.5 bg-secondary/60 hover:bg-secondary border border-border/50 transition-colors">
                    {t}
                    <button onClick={() => handleRemoveTag("topics", t)} className="text-muted-foreground hover:text-foreground hover:bg-background/50 rounded-full p-0.5"><X className="h-3 w-3" /></button>
                  </Badge>
                ))}
              </div>
              <div className="relative">
                <Plus className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <Input 
                  className="pl-9 bg-muted/20 border-border/50 focus-visible:ring-primary/50"
                  placeholder="Add topic (e.g. AI, Startups) & press Enter..." 
                  value={inputs.topics}
                  onChange={(e) => setInputs({ ...inputs, topics: e.target.value })}
                  onKeyDown={(e) => handleAddTag("topics", e)}
                />
              </div>
            </CardContent>
          </Card>

          <Card className="border-border/50 shadow-sm hover:shadow-md transition-shadow">
            <CardHeader className="pb-3 border-b border-green-500/10">
              <div className="flex items-center gap-2">
                <div className="p-1.5 rounded-md bg-green-500/10">
                  <Target className="h-4 w-4 text-green-600" />
                </div>
                <CardTitle className="text-lg">Include Keywords</CardTitle>
              </div>
              <CardDescription>Articles containing these exact words will be prioritized.</CardDescription>
            </CardHeader>
            <CardContent className="pt-4 space-y-4">
              <div className="flex flex-wrap gap-2 min-h-[32px]">
                {prefs.include_keywords.length === 0 && <span className="text-xs text-muted-foreground italic flex items-center">No priority keywords added.</span>}
                {prefs.include_keywords.map((t) => (
                  <Badge key={t} className="bg-green-500/10 text-green-600 hover:bg-green-500/20 border border-green-500/20 px-3 py-1.5 text-xs font-medium flex items-center gap-1.5 transition-colors">
                    {t}
                    <button onClick={() => handleRemoveTag("include_keywords", t)} className="text-green-600/70 hover:text-green-700 hover:bg-green-500/20 rounded-full p-0.5"><X className="h-3 w-3" /></button>
                  </Badge>
                ))}
              </div>
              <div className="relative">
                <Plus className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <Input 
                  className="pl-9 bg-muted/20 border-border/50 focus-visible:ring-green-500/50"
                  placeholder="Add priority keyword & press Enter..." 
                  value={inputs.include_keywords}
                  onChange={(e) => setInputs({ ...inputs, include_keywords: e.target.value })}
                  onKeyDown={(e) => handleAddTag("include_keywords", e)}
                />
              </div>
            </CardContent>
          </Card>

          <Card className="border-border/50 shadow-sm hover:shadow-md transition-shadow">
            <CardHeader className="pb-3 border-b border-destructive/10">
              <div className="flex items-center gap-2">
                <div className="p-1.5 rounded-md bg-destructive/10">
                  <ZapOff className="h-4 w-4 text-destructive" />
                </div>
                <CardTitle className="text-lg">Exclude Keywords</CardTitle>
              </div>
              <CardDescription>Articles containing these exact words will be hidden.</CardDescription>
            </CardHeader>
            <CardContent className="pt-4 space-y-4">
              <div className="flex flex-wrap gap-2 min-h-[32px]">
                {prefs.exclude_keywords.length === 0 && <span className="text-xs text-muted-foreground italic flex items-center">No exclusion keywords added.</span>}
                {prefs.exclude_keywords.map((t) => (
                  <Badge key={t} variant="destructive" className="bg-destructive/10 text-destructive hover:bg-destructive/20 border border-destructive/20 px-3 py-1.5 text-xs font-medium flex items-center gap-1.5 transition-colors">
                    {t}
                    <button onClick={() => handleRemoveTag("exclude_keywords", t)} className="text-destructive/70 hover:text-destructive hover:bg-destructive/20 rounded-full p-0.5"><X className="h-3 w-3" /></button>
                  </Badge>
                ))}
              </div>
              <div className="relative">
                <Plus className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <Input 
                  className="pl-9 bg-muted/20 border-border/50 focus-visible:ring-destructive/50"
                  placeholder="Add exclusion keyword & press Enter..." 
                  value={inputs.exclude_keywords}
                  onChange={(e) => setInputs({ ...inputs, exclude_keywords: e.target.value })}
                  onKeyDown={(e) => handleAddTag("exclude_keywords", e)}
                />
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Sources & Delivery Column */}
        <div className="space-y-6">
          <Card className="border-border/50 shadow-sm hover:shadow-md transition-shadow">
            <CardHeader className="pb-3 border-b border-border/20">
              <div className="flex items-center gap-2">
                <div className="p-1.5 rounded-md bg-blue-500/10">
                  <Rss className="h-4 w-4 text-blue-500" />
                </div>
                <CardTitle className="text-lg">Preferred Sources</CardTitle>
              </div>
              <CardDescription>News outlets you want to see more often.</CardDescription>
            </CardHeader>
            <CardContent className="pt-4 space-y-4">
              <div className="flex flex-wrap gap-2 min-h-[32px]">
                {prefs.preferred_sources.length === 0 && <span className="text-xs text-muted-foreground italic flex items-center">No preferred sources added.</span>}
                {prefs.preferred_sources.map((t) => (
                  <Badge key={t} variant="outline" className="px-3 py-1.5 text-xs font-medium flex items-center gap-1.5 border-border/60 bg-muted/30 transition-colors">
                    {t}
                    <button onClick={() => handleRemoveTag("preferred_sources", t)} className="text-muted-foreground hover:text-foreground hover:bg-background rounded-full p-0.5"><X className="h-3 w-3" /></button>
                  </Badge>
                ))}
              </div>
              <div className="relative">
                <Plus className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <Input 
                  className="pl-9 bg-muted/20 border-border/50 focus-visible:ring-blue-500/50"
                  placeholder="Add source (e.g. TechCrunch) & press Enter..." 
                  value={inputs.preferred_sources}
                  onChange={(e) => setInputs({ ...inputs, preferred_sources: e.target.value })}
                  onKeyDown={(e) => handleAddTag("preferred_sources", e)}
                />
              </div>
            </CardContent>
          </Card>

          <Card className="border-border/50 shadow-sm hover:shadow-md transition-shadow">
            <CardHeader className="pb-3 border-b border-border/20">
              <div className="flex items-center gap-2">
                <div className="p-1.5 rounded-md bg-purple-500/10">
                  <Bell className="h-4 w-4 text-purple-500" />
                </div>
                <CardTitle className="text-lg">Delivery Settings</CardTitle>
              </div>
              <CardDescription>Configure how and when you receive your curated news.</CardDescription>
            </CardHeader>
            <CardContent className="pt-5 space-y-6">
              
              <div className="space-y-4">
                <label className="text-sm font-medium flex items-center gap-2 mb-2">
                  <Mail className="h-4 w-4 text-muted-foreground" /> Active Channels
                </label>
                
                <div 
                  className={`flex items-center justify-between cursor-pointer p-3 rounded-lg border transition-all ${prefs.delivery_email_enabled ? 'bg-primary/5 border-primary/20' : 'bg-muted/20 border-border/40 opacity-70 hover:opacity-100'}`}
                  onClick={() => setPrefs({...prefs, delivery_email_enabled: !prefs.delivery_email_enabled})}
                >
                  <div className="flex flex-col">
                    <span className={`text-sm font-semibold ${prefs.delivery_email_enabled ? 'text-primary' : 'text-muted-foreground'}`}>Email Newsletter</span>
                    <span className="text-xs text-muted-foreground mt-0.5">Receive compiled editions to your inbox.</span>
                  </div>
                  <div className={`relative inline-flex h-5 w-9 shrink-0 cursor-pointer items-center justify-center rounded-full transition-colors duration-200 ease-in-out focus:outline-none ${prefs.delivery_email_enabled ? 'bg-primary' : 'bg-muted-foreground/30'}`}>
                    <span className={`pointer-events-none inline-block h-4 w-4 transform rounded-full bg-white shadow ring-0 transition duration-200 ease-in-out ${prefs.delivery_email_enabled ? 'translate-x-2' : '-translate-x-2'}`} />
                  </div>
                </div>

                <div 
                  className={`flex items-center justify-between cursor-pointer p-3 rounded-lg border transition-all ${prefs.delivery_dashboard_enabled ? 'bg-primary/5 border-primary/20' : 'bg-muted/20 border-border/40 opacity-70 hover:opacity-100'}`}
                  onClick={() => setPrefs({...prefs, delivery_dashboard_enabled: !prefs.delivery_dashboard_enabled})}
                >
                  <div className="flex flex-col">
                    <span className={`text-sm font-semibold ${prefs.delivery_dashboard_enabled ? 'text-primary' : 'text-muted-foreground'}`}>Dashboard Feed</span>
                    <span className="text-xs text-muted-foreground mt-0.5">Show curated articles in Reader Portal.</span>
                  </div>
                  <div className={`relative inline-flex h-5 w-9 shrink-0 cursor-pointer items-center justify-center rounded-full transition-colors duration-200 ease-in-out focus:outline-none ${prefs.delivery_dashboard_enabled ? 'bg-primary' : 'bg-muted-foreground/30'}`}>
                    <span className={`pointer-events-none inline-block h-4 w-4 transform rounded-full bg-white shadow ring-0 transition duration-200 ease-in-out ${prefs.delivery_dashboard_enabled ? 'translate-x-2' : '-translate-x-2'}`} />
                  </div>
                </div>
              </div>

              <div className="grid gap-2 border-t border-border/30 pt-5">
                <label className="text-sm font-medium flex items-center gap-2">
                  <Clock className="h-4 w-4 text-muted-foreground" /> Delivery Schedule
                </label>
                <div className="grid grid-cols-2 gap-3 mt-1">
                  <select 
                    className="flex h-10 w-full rounded-md border border-border/50 bg-background px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary shadow-sm"
                    value={prefs.frequency}
                    onChange={(e) => setPrefs({...prefs, frequency: e.target.value})}
                  >
                    <option value="every 10m">Every 10 minutes</option>
                    <option value="every 30m">Every 30 minutes</option>
                    <option value="hourly">Hourly</option>
                    <option value="daily">Daily</option>
                    <option value="weekly">Weekly</option>
                    <option value="never">Never</option>
                  </select>
                  
                  <Input 
                    type="time" 
                    className="border-border/50 shadow-sm focus-visible:ring-primary focus-visible:ring-1"
                    value={prefs.preferred_time}
                    onChange={(e) => setPrefs({...prefs, preferred_time: e.target.value})}
                  />
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
