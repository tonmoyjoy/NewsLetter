type Props = { kind: "ok" | "error" | "info"; children: React.ReactNode };

export function Notice({ kind, children }: Props) {
  return (
    <div className={`notice ${kind}`} role={kind === "error" ? "alert" : "status"}>
      {children}
    </div>
  );
}
