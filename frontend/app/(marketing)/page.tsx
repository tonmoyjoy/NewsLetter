"use client";

import Link from "next/link";
import { Button } from "@/components/ui/button";
import { motion } from "framer-motion";

export default function LandingPage() {
  return (
    <div className="flex flex-col items-center justify-center">
      {/* Hero Section */}
      <section className="space-y-6 pb-8 pt-6 md:pb-12 md:pt-10 lg:py-32 w-full max-w-[64rem] mx-auto text-center">
        <div className="container flex max-w-[64rem] flex-col items-center gap-4 text-center">
          <Link
            href="/about"
            className="rounded-2xl bg-muted px-4 py-1.5 text-sm font-medium"
          >
            Follow along on Twitter
          </Link>
          <h1 className="font-heading text-3xl sm:text-5xl md:text-6xl lg:text-7xl font-bold tracking-tight">
            An AI newspaper built <br className="hidden sm:inline" />
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-blue-400 to-violet-600">just for you.</span>
          </h1>
          <p className="max-w-[42rem] leading-normal text-muted-foreground sm:text-xl sm:leading-8">
            Curate, rank, cluster, and send editorial newsletters automatically.
            Stop scrolling through noise. Let our AI read the internet and give you exactly what you need.
          </p>
          <div className="space-x-4 mt-8">
            <Link href="/reader">
              <Button size="lg" className="h-12 px-8">Get Started</Button>
            </Link>
            <Link href="/features">
              <Button size="lg" variant="outline" className="h-12 px-8">How it works</Button>
            </Link>
          </div>
        </div>
      </section>

      {/* Social Proof / Pipeline Viz Placeholder */}
      <section className="container space-y-6 py-8 md:py-12 lg:py-24 max-w-[64rem] mx-auto">
        <div className="mx-auto flex max-w-[58rem] flex-col items-center space-y-4 text-center">
          <h2 className="font-heading text-3xl leading-[1.1] sm:text-3xl md:text-6xl font-bold">
            Features
          </h2>
          <p className="max-w-[85%] leading-normal text-muted-foreground sm:text-lg sm:leading-7">
            This platform automatically fetches articles from RSS feeds, uses Gemini AI to summarize content, categorizes articles, and clusters similar stories.
          </p>
        </div>
        
        <div className="mx-auto grid justify-center gap-4 sm:grid-cols-2 md:max-w-[64rem] md:grid-cols-3">
          {/* Feature 1 */}
          <div className="relative overflow-hidden rounded-lg border bg-background p-2">
            <div className="flex h-[180px] flex-col justify-between rounded-md p-6">
              <div className="space-y-2">
                <h3 className="font-bold">Automated RSS</h3>
                <p className="text-sm text-muted-foreground">Fetch hundreds of articles seamlessly every hour.</p>
              </div>
            </div>
          </div>
          {/* Feature 2 */}
          <div className="relative overflow-hidden rounded-lg border bg-background p-2">
            <div className="flex h-[180px] flex-col justify-between rounded-md p-6">
              <div className="space-y-2">
                <h3 className="font-bold">Gemini AI</h3>
                <p className="text-sm text-muted-foreground">Deep analysis and synthesis of long-form content.</p>
              </div>
            </div>
          </div>
          {/* Feature 3 */}
          <div className="relative overflow-hidden rounded-lg border bg-background p-2">
            <div className="flex h-[180px] flex-col justify-between rounded-md p-6">
              <div className="space-y-2">
                <h3 className="font-bold">Clustering</h3>
                <p className="text-sm text-muted-foreground">Group related stories together so you never read the same news twice.</p>
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
