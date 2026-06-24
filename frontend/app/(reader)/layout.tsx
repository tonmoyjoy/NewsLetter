import Link from "next/link";
import { UserButton } from "@clerk/nextjs";
import { BookOpen, Compass, LayoutDashboard, Settings, Bookmark, History } from "lucide-react";

export default function ReaderLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="flex min-h-screen bg-background">
      {/* Sidebar */}
      <aside className="w-64 border-r border-border bg-muted/20 hidden md:block">
        <div className="flex h-full flex-col">
          <div className="h-14 border-b border-border/40 flex items-center px-6">
            <Link href="/" className="font-bold">SignalStack</Link>
          </div>
          <div className="flex-1 overflow-auto py-6">
            <nav className="grid items-start px-4 text-sm font-medium gap-2">
              <Link href="/reader" className="flex items-center gap-3 rounded-lg px-3 py-2 text-primary bg-primary/10 transition-all hover:text-primary">
                <LayoutDashboard className="h-4 w-4" />
                Feed
              </Link>
              <Link href="/reader/library" className="flex items-center gap-3 rounded-lg px-3 py-2 text-muted-foreground transition-all hover:text-primary">
                <BookOpen className="h-4 w-4" />
                Newsletters
              </Link>
              <Link href="/reader/saved" className="flex items-center gap-3 rounded-lg px-3 py-2 text-muted-foreground transition-all hover:text-primary">
                <Bookmark className="h-4 w-4" />
                Saved
              </Link>
              <Link href="/reader/history" className="flex items-center gap-3 rounded-lg px-3 py-2 text-muted-foreground transition-all hover:text-primary">
                <History className="h-4 w-4" />
                History
              </Link>
            </nav>
            
            <div className="mt-8 px-4">
              <h4 className="mb-2 px-3 text-xs font-semibold tracking-tight text-muted-foreground uppercase">
                Settings
              </h4>
              <nav className="grid gap-1">
                <Link href="/reader/settings" className="flex items-center gap-3 rounded-lg px-3 py-2 text-muted-foreground transition-all hover:text-primary text-sm font-medium">
                  <Settings className="h-4 w-4" />
                  Preferences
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
            {/* Mobile Nav toggle could go here */}
          </div>
          <div className="flex items-center gap-4">
            <UserButton />
          </div>
        </header>
        <main className="flex-1 overflow-auto p-6 lg:p-10">
          {children}
        </main>
      </div>
    </div>
  );
}
