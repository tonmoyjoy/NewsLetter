import Link from "next/link";
import { UserButton } from "@clerk/nextjs";
import { Activity, BarChart3, Users, Settings, Newspaper, Database, Send, FileText } from "lucide-react";

export default function PublisherLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="flex min-h-screen bg-background">
      {/* Sidebar */}
      <aside className="w-64 border-r border-border bg-muted/10 hidden md:block">
        <div className="flex h-full flex-col">
          <div className="h-14 border-b border-border/40 flex items-center px-6">
            <Link href="/" className="font-bold tracking-tight">SignalStack <span className="text-muted-foreground font-normal ml-1">Publisher</span></Link>
          </div>
          <div className="flex-1 overflow-auto py-6">
            <nav className="grid items-start px-4 text-sm font-medium gap-1.5">
              <Link href="/publisher" className="flex items-center gap-3 rounded-md px-3 py-2 bg-secondary text-secondary-foreground transition-all hover:bg-secondary/80">
                <Activity className="h-4 w-4" />
                Overview
              </Link>
              <Link href="/publisher/intelligence" className="flex items-center gap-3 rounded-md px-3 py-2 text-muted-foreground transition-all hover:bg-muted hover:text-foreground">
                <BarChart3 className="h-4 w-4" />
                Intelligence
              </Link>
              <Link href="/publisher/review" className="flex items-center gap-3 rounded-md px-3 py-2 text-muted-foreground transition-all hover:bg-muted hover:text-foreground">
                <Newspaper className="h-4 w-4" />
                Review Center
              </Link>
              <Link href="/publisher/articles" className="flex items-center gap-3 rounded-md px-3 py-2 text-muted-foreground transition-all hover:bg-muted hover:text-foreground">
                <FileText className="h-4 w-4" />
                Articles
              </Link>
              <Link href="/publisher/pipeline" className="flex items-center gap-3 rounded-md px-3 py-2 text-muted-foreground transition-all hover:bg-muted hover:text-foreground">
                <Database className="h-4 w-4" />
                Pipeline Health
              </Link>
              <Link href="/publisher/subscribers" className="flex items-center gap-3 rounded-md px-3 py-2 text-muted-foreground transition-all hover:bg-muted hover:text-foreground">
                <Users className="h-4 w-4" />
                Subscribers
              </Link>
              <Link href="/publisher/automations" className="flex items-center gap-3 rounded-md px-3 py-2 text-muted-foreground transition-all hover:bg-muted hover:text-foreground">
                <Send className="h-4 w-4" />
                Automations
              </Link>
            </nav>
            
            <div className="mt-auto px-4 pt-8">
              <nav className="grid gap-1">
                <Link href="/publisher/settings" className="flex items-center gap-3 rounded-md px-3 py-2 text-muted-foreground transition-all hover:bg-muted hover:text-foreground text-sm font-medium">
                  <Settings className="h-4 w-4" />
                  Settings
                </Link>
              </nav>
            </div>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col">
        <header className="h-14 border-b border-border/40 flex items-center justify-between px-6 bg-background">
          <div className="flex items-center">
             <div className="hidden md:flex text-sm text-muted-foreground">
               Dashboard / <span className="text-foreground font-medium ml-1">Overview</span>
             </div>
          </div>
          <div className="flex items-center gap-4">
            <Link href="/reader" className="text-xs font-medium text-muted-foreground hover:text-foreground mr-4">View Reader Portal</Link>
            <UserButton />
          </div>
        </header>
        <main className="flex-1 overflow-auto bg-muted/10 p-6 lg:p-8">
          {children}
        </main>
      </div>
    </div>
  );
}
