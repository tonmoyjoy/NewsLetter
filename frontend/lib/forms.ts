import { z } from "zod";

export const TOPICS = [
  { key: "AI", label: "AI & tools" },
  { key: "GLOBAL", label: "World" },
  { key: "BD", label: "Bangladesh" },
  { key: "JOBS", label: "Jobs & careers" },
] as const;

const email = z.string().trim().toLowerCase().pipe(z.email("Enter a valid email address"));

export const subscribeSchema = z.object({
  email,
  full_name: z.string().trim().max(200).optional(),
  topics: z.array(z.string()).min(1, "Pick at least one topic"),
});

export const checkoutSchema = z.object({ email });

export const loginSchema = z.object({
  email,
  password: z.string().min(1, "Enter your password"),
});

export function firstError(result: { success: false; error: z.ZodError }): string {
  return result.error.issues[0]?.message ?? "Invalid input";
}
