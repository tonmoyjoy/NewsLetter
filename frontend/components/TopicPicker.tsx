"use client";

import { TOPICS } from "@/lib/forms";

type Props = { value: string[]; onChange: (topics: string[]) => void; disabled?: boolean };

export function TopicPicker({ value, onChange, disabled }: Props) {
  const toggle = (key: string) =>
    onChange(value.includes(key) ? value.filter((t) => t !== key) : [...value, key]);

  return (
    <fieldset className="topics" disabled={disabled}>
      <legend className="sr-only">Topics</legend>
      {TOPICS.map((t) => (
        <label key={t.key} className={value.includes(t.key) ? "chip on" : "chip"}>
          <input type="checkbox" checked={value.includes(t.key)} onChange={() => toggle(t.key)} />
          {t.label}
        </label>
      ))}
    </fieldset>
  );
}
