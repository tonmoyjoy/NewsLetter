import { Navbar } from "@/components/shared/Navbar";

export default function MarketingLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="relative flex min-h-screen flex-col">
      <Navbar />
      <main className="flex-1">{children}</main>
      <footer className="py-6 md:px-8 md:py-0 border-t border-border/40">
        <div className="container flex flex-col items-center justify-between gap-4 md:h-24 md:flex-row px-8">
          <p className="text-balance text-center text-sm leading-loose text-muted-foreground md:text-left">
            Built by SignalStack Inc. The Next-Gen AI Newsletter Platform.
          </p>
        </div>
      </footer>
    </div>
  );
}
