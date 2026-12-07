import { useEffect, useState, type FormEvent } from "react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import { api } from "@/lib/api"
import type { Entry } from "@/lib/types"

export function KnowledgeBasePage() {
  const [entries, setEntries] = useState<Entry[]>([])
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [title, setTitle] = useState("")
  const [content, setContent] = useState("")
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [error, setError] = useState("")

  useEffect(() => {
    api<Entry[]>("/knowledge-base")
      .then(setEntries)
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Failed to load knowledge base")
      })
  }, [])

  const sections = [...new Set(entries.map((entry) => entry.section))]

  function select(entry: Entry) {
    setSelectedId(entry.id)
    setTitle(entry.title)
    setContent(entry.content)
    setSaved(false)
    setError("")
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (selectedId === null) return
    setSaving(true)
    setError("")
    try {
      const updated = await api<Entry>(`/knowledge-base/${selectedId}`, {
        method: "PUT",
        body: JSON.stringify({ title, content }),
      })
      setEntries((prev) => prev.map((entry) => (entry.id === updated.id ? updated : entry)))
      setSaved(true)
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to save entry")
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[260px_1fr]">
      <nav aria-label="Knowledge base sections" className="flex flex-col gap-4">
        {sections.map((section) => (
          <div key={section}>
            <p className="mb-1 text-xs font-medium uppercase text-muted-foreground">{section}</p>
            {entries
              .filter((entry) => entry.section === section)
              .map((entry) => {
                const isSelected = entry.id === selectedId
                return (
                  <button
                    key={entry.id}
                    type="button"
                    aria-current={isSelected ? "true" : undefined}
                    onClick={() => select(entry)}
                    className={`block w-full rounded px-2 py-1 text-left text-sm hover:bg-muted ${
                      isSelected ? "bg-muted font-medium" : ""
                    }`}
                  >
                    {entry.title}
                  </button>
                )
              })}
          </div>
        ))}
      </nav>

      {selectedId === null ? (
        <p className="text-sm text-muted-foreground">Select an entry to edit it.</p>
      ) : (
        <form onSubmit={save} className="flex flex-col gap-3">
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="kb-title">Title</Label>
            <Input
              id="kb-title"
              name="title"
              required
              value={title}
              onChange={(e) => {
                setTitle(e.target.value)
                setSaved(false)
              }}
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="kb-content">Content</Label>
            <Textarea
              id="kb-content"
              name="content"
              required
              value={content}
              onChange={(e) => {
                setContent(e.target.value)
                setSaved(false)
              }}
              className="min-h-96 font-mono text-sm"
            />
          </div>
          {error && (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          )}
          <div className="flex items-center gap-3">
            <Button type="submit" disabled={saving}>
              {saving ? "Saving..." : "Save"}
            </Button>
            {saved && (
              <span role="status" aria-live="polite" className="text-sm text-muted-foreground">
                Saved
              </span>
            )}
          </div>
        </form>
      )}
    </div>
  )
}
